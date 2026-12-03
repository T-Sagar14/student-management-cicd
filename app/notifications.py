import base64
import logging
import re
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from flask import current_app

from app.db import db_cursor, format_query

logger = logging.getLogger(__name__)
OVERRIDE_PHONE_KEY = "override_parent_phone"
PHONE_10_PATTERN = re.compile(r"^\d{10}$")


def get_override_parent_phone(config=None) -> str:
    """Return the configured override/demo parent alert number, or empty string."""
    sql = "SELECT setting_value FROM app_settings WHERE setting_key = %s"
    with db_cursor(config=config) as (cursor, engine):
        cursor.execute(format_query(sql, engine), (OVERRIDE_PHONE_KEY,))
        row = cursor.fetchone()
    return str(row["setting_value"]).strip() if row and row.get("setting_value") else ""


def set_override_parent_phone(raw_phone: Any, config=None) -> str:
    """Save or clear the override parent alert phone number (10 digits or empty)."""
    cleaned = re.sub(r"[\s\-()+]", "", str(raw_phone or "").strip())
    if cleaned and not PHONE_10_PATTERN.match(cleaned):
        raise ValueError("Parent alert phone number must be exactly 10 digits.")

    with db_cursor(config=config, commit=True) as (cursor, engine):
        sql = (
            """
            INSERT INTO app_settings (setting_key, setting_value)
            VALUES (%s, %s)
            ON CONFLICT(setting_key) DO UPDATE SET
                setting_value = excluded.setting_value,
                updated_at = CURRENT_TIMESTAMP
            """
            if engine == "sqlite"
            else """
            INSERT INTO app_settings (setting_key, setting_value)
            VALUES (%s, %s)
            ON DUPLICATE KEY UPDATE
                setting_value = VALUES(setting_value),
                updated_at = CURRENT_TIMESTAMP
            """
        )
        cursor.execute(format_query(sql, engine), (OVERRIDE_PHONE_KEY, cleaned))
    return cleaned


def is_twilio_configured(config=None) -> bool:
    """Return True when Twilio credentials and sender number are configured."""
    cfg = config or current_app.config
    return bool(
        cfg.get("TWILIO_ACCOUNT_SID")
        and cfg.get("TWILIO_AUTH_TOKEN")
        and cfg.get("TWILIO_FROM_NUMBER")
    )


def format_e164_phone(raw_phone: str, country_code: str = "+91") -> str:
    """Format a 10-digit local phone number into E.164 format for SMS gateways."""
    digits = "".join(ch for ch in str(raw_phone or "") if ch.isdigit())
    if len(digits) == 10:
        prefix = country_code if country_code.startswith("+") else f"+{country_code}"
        return f"{prefix}{digits}"
    if str(raw_phone).startswith("+"):
        return str(raw_phone)
    return f"+{digits}" if digits else ""


def dispatch_sms(guardian_phone: str, message: str, config=None) -> tuple[str, str, str | None]:
    """Send SMS via Twilio if configured, otherwise log via built-in simulated gateway."""
    cfg = config or current_app.config
    if not is_twilio_configured(cfg):
        logger.info("[SIMULATED SMS] To Guardian %s: %s", guardian_phone, message)
        return "simulated", "Sent", None

    sid = cfg["TWILIO_ACCOUNT_SID"]
    token = cfg["TWILIO_AUTH_TOKEN"]
    from_number = cfg["TWILIO_FROM_NUMBER"]
    country_code = cfg.get("SMS_DEFAULT_COUNTRY_CODE", "+91")
    to_e164 = format_e164_phone(guardian_phone, country_code)

    endpoint = f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json"
    body = urllib.parse.urlencode(
        {"To": to_e164, "From": from_number, "Body": message}
    ).encode("utf-8")

    creds = base64.b64encode(f"{sid}:{token}".encode("utf-8")).decode("ascii")
    req = urllib.request.Request(
        endpoint,
        data=body,
        headers={
            "Authorization": f"Basic {creds}",
            "Content-Type": "application/x-www-form-urlencoded",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=8) as resp:  # nosec B310
            if 200 <= resp.status < 300:
                return "twilio", "Sent", None
            return "twilio", "Failed", f"HTTP {resp.status}"
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:300]
        logger.error("Twilio SMS failed for %s: %s", to_e164, detail)
        return "twilio", "Failed", detail
    except Exception as exc:
        logger.error("SMS dispatch error for %s: %s", to_e164, exc)
        return "twilio", "Failed", str(exc)


def send_absent_alert(student: dict[str, Any], attendance_date: str, config=None) -> dict[str, Any]:
    """Send an absent SMS alert to the override or guardian phone and store a log record."""
    override_phone = get_override_parent_phone(config=config)
    target_phone = override_phone or str(student.get("guardian_phone") or student.get("phone") or "").strip()
    message = (
        f"Dear Parent, your son/daughter {student['full_name']} ({student['usn']}) "
        f"was absent on {attendance_date}. Please make sure they attend their next classes regularly. "
        f"- EduTrack SMS"
    )

    provider, status, error_detail = dispatch_sms(target_phone, message, config=config)

    sql = """
        INSERT INTO notification_logs
            (student_id, guardian_phone, attendance_date, message, provider, status, error_detail)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
    """
    with db_cursor(config=config, commit=True) as (cursor, engine):
        cursor.execute(
            format_query(sql, engine),
            (
                student["id"],
                target_phone,
                attendance_date,
                message,
                provider,
                status,
                error_detail,
            ),
        )
        new_id = cursor.lastrowid

    return {
        "id": int(new_id),
        "student_id": int(student["id"]),
        "student_name": student["full_name"],
        "usn": student["usn"],
        "guardian_phone": target_phone,
        "attendance_date": attendance_date,
        "message": message,
        "provider": provider,
        "status": status,
        "error_detail": error_detail,
    }


def list_notifications(limit: int = 50) -> list[dict[str, Any]]:
    """Fetch recent guardian absent SMS notification logs."""
    sql = """
        SELECT
            n.id, n.student_id, n.guardian_phone, n.attendance_date,
            n.message, n.provider, n.status, n.error_detail, n.created_at,
            s.full_name AS student_name, s.usn, s.department
        FROM notification_logs n
        INNER JOIN students s ON s.id = n.student_id
        ORDER BY n.id DESC
        LIMIT %s
    """
    with db_cursor() as (cursor, engine):
        cursor.execute(format_query(sql, engine), (limit,))
        rows = cursor.fetchall()

    results = []
    for row in rows:
        att_date = row.get("attendance_date")
        created_at = row.get("created_at")
        results.append(
            {
                "id": int(row["id"]),
                "student_id": int(row["student_id"]),
                "student_name": str(row["student_name"]),
                "usn": str(row["usn"]),
                "department": str(row["department"]),
                "guardian_phone": str(row["guardian_phone"]),
                "attendance_date": att_date.isoformat() if hasattr(att_date, "isoformat") else str(att_date),
                "message": str(row["message"]),
                "provider": str(row["provider"]),
                "status": str(row["status"]),
                "error_detail": row.get("error_detail"),
                "created_at": created_at.isoformat() if hasattr(created_at, "isoformat") else str(created_at or ""),
            }
        )
    return results
