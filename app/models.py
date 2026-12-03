import re
from datetime import date
from decimal import Decimal
from typing import Any

from app.db import DuplicateRecordError, db_cursor, format_query
from app.notifications import send_absent_alert

ALLOWED_DEPARTMENTS = ("CSE", "ISE", "ECE", "EEE", "ME", "CV", "AI&ML", "DS")

USN_PATTERN = re.compile(r"^[A-Z0-9]{5,20}$")
NAME_PATTERN = re.compile(r"^[A-Za-z][A-Za-z\s.'-]{1,99}$")
EMAIL_PATTERN = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")
PHONE_PATTERN = re.compile(r"^\d{10}$")


class ValidationError(Exception):
    """Raised when input payload fails field-level validation."""

    def __init__(self, errors: dict[str, str]):
        self.errors = errors
        message = "; ".join(f"{field}: {msg}" for field, msg in errors.items())
        super().__init__(message)


class NotFoundError(Exception):
    """Raised when a requested student record does not exist."""


def serialize_student(row: dict[str, Any]) -> dict[str, Any]:
    """Convert raw DB row types (Decimal, datetime) into JSON-safe primitives."""
    if not row:
        return {}

    cgpa = row.get("cgpa")
    if isinstance(cgpa, Decimal):
        cgpa = float(cgpa)
    elif cgpa is not None:
        cgpa = round(float(cgpa), 2)

    attendance = row.get("attendance")
    if isinstance(attendance, Decimal):
        attendance = float(attendance)
    elif attendance is not None:
        attendance = round(float(attendance), 2)
    else:
        attendance = 85.0

    photo_filename = row.get("photo_filename") or None
    photo_url = f"/static/uploads/{photo_filename}" if photo_filename else None

    created_at = row.get("created_at")
    updated_at = row.get("updated_at")
    return {
        "id": int(row["id"]),
        "usn": str(row["usn"]),
        "full_name": str(row["full_name"]),
        "email": str(row["email"]),
        "phone": str(row["phone"]),
        "guardian_phone": str(row.get("guardian_phone") or row["phone"]),
        "department": str(row["department"]),
        "semester": int(row["semester"]),
        "cgpa": cgpa,
        "attendance": attendance,
        "photo_filename": photo_filename,
        "photo_url": photo_url,
        "created_at": created_at.isoformat() if hasattr(created_at, "isoformat") else str(created_at or ""),
        "updated_at": updated_at.isoformat() if hasattr(updated_at, "isoformat") else str(updated_at or ""),
    }


def parse_attendance_value(raw_attendance: Any, required: bool = True) -> float:
    """Validate and round attendance percentage between 0.00 and 100.00."""
    if raw_attendance is None:
        if required:
            raise ValidationError({"attendance": "Attendance percentage is required."})
        return 85.0
    if raw_attendance == "":
        raise ValidationError({"attendance": "Attendance percentage is required."})

    try:
        attendance = round(float(raw_attendance), 2)
    except (ValueError, TypeError) as exc:
        raise ValidationError({"attendance": "Attendance must be a valid number between 0 and 100."}) from exc

    if not 0.0 <= attendance <= 100.0:
        raise ValidationError({"attendance": "Attendance must be between 0.00 and 100.00."})
    return attendance


def validate_student_payload(payload: Any) -> dict[str, Any]:
    """Validate and normalize incoming student form/JSON data."""
    if not isinstance(payload, dict):
        raise ValidationError({"payload": "Request body must be a valid JSON object."})

    errors: dict[str, str] = {}

    usn = str(payload.get("usn", "")).strip().upper()
    full_name = " ".join(str(payload.get("full_name", "")).strip().split())
    email = str(payload.get("email", "")).strip().lower()
    phone = re.sub(r"[\s\-()+]", "", str(payload.get("phone", "")).strip())
    raw_guardian = payload.get("guardian_phone")
    if raw_guardian is None:
        guardian_phone = phone
    else:
        guardian_phone = re.sub(r"[\s\-()+]", "", str(raw_guardian).strip())
    department = str(payload.get("department", "")).strip().upper()

    if not usn:
        errors["usn"] = "USN is required."
    elif not USN_PATTERN.match(usn):
        errors["usn"] = "USN must be 5 to 20 alphanumeric characters (e.g., 1MS22CS001)."

    if not full_name:
        errors["full_name"] = "Full name is required."
    elif not NAME_PATTERN.match(full_name):
        errors["full_name"] = "Full name must be 2-100 characters and start with a letter."

    if not email:
        errors["email"] = "Email address is required."
    elif len(email) > 120 or not EMAIL_PATTERN.match(email):
        errors["email"] = "Please enter a valid email address."

    if not phone:
        errors["phone"] = "Phone number is required."
    elif not PHONE_PATTERN.match(phone):
        errors["phone"] = "Phone number must be exactly 10 digits."

    if raw_guardian is not None:
        if not guardian_phone:
            errors["guardian_phone"] = "Guardian phone number is required."
        elif not PHONE_PATTERN.match(guardian_phone):
            errors["guardian_phone"] = "Guardian phone must be exactly 10 digits."

    if not department:
        errors["department"] = "Department is required."
    elif department not in ALLOWED_DEPARTMENTS:
        errors["department"] = f"Department must be one of: {', '.join(ALLOWED_DEPARTMENTS)}."

    raw_semester = payload.get("semester", "")
    semester = None
    if raw_semester in ("", None):
        errors["semester"] = "Semester is required."
    else:
        try:
            semester = int(raw_semester)
            if not 1 <= semester <= 8:
                errors["semester"] = "Semester must be between 1 and 8."
        except (ValueError, TypeError):
            errors["semester"] = "Semester must be a valid integer between 1 and 8."

    raw_cgpa = payload.get("cgpa", "")
    cgpa = None
    if raw_cgpa in ("", None):
        errors["cgpa"] = "CGPA is required."
    else:
        try:
            cgpa = round(float(raw_cgpa), 2)
            if not 0.0 <= cgpa <= 10.0:
                errors["cgpa"] = "CGPA must be between 0.00 and 10.00."
        except (ValueError, TypeError):
            errors["cgpa"] = "CGPA must be a valid number between 0.00 and 10.00."

    attendance = 85.0
    if "attendance" in payload and payload.get("attendance") is not None:
        try:
            attendance = parse_attendance_value(payload.get("attendance"), required=True)
        except ValidationError as exc:
            errors.update(exc.errors)

    if errors:
        raise ValidationError(errors)

    return {
        "usn": usn,
        "full_name": full_name,
        "email": email,
        "phone": phone,
        "guardian_phone": guardian_phone,
        "department": department,
        "semester": semester,
        "cgpa": cgpa,
        "attendance": attendance,
    }


SORT_CLAUSES = {
    "newest": "id DESC",
    "name_asc": "LOWER(full_name) ASC, id DESC",
    "name_desc": "LOWER(full_name) DESC, id DESC",
    "usn_asc": "usn ASC",
    "cgpa_desc": "cgpa DESC, full_name ASC",
    "cgpa_asc": "cgpa ASC, full_name ASC",
    "attendance_desc": "attendance DESC, full_name ASC",
    "attendance_asc": "attendance ASC, full_name ASC",
    "semester_desc": "semester DESC, cgpa DESC",
}


def list_students(
    search_query: str = "",
    department: str = "",
    semester: str = "",
    attendance_filter: str = "",
    sort_by: str = "newest",
) -> list[dict[str, Any]]:
    """Return students filtered by search, department, semester, and attendance."""
    conditions = []
    params: list[Any] = []

    cleaned_query = search_query.strip()
    if cleaned_query:
        like_term = f"%{cleaned_query}%"
        conditions.append("(LOWER(full_name) LIKE LOWER(%s) OR LOWER(usn) LIKE LOWER(%s))")
        params.extend([like_term, like_term])

    cleaned_dept = department.strip().upper()
    if cleaned_dept and cleaned_dept != "ALL":
        conditions.append("department = %s")
        params.append(cleaned_dept)

    cleaned_sem = str(semester).strip()
    if cleaned_sem and cleaned_sem.upper() != "ALL":
        try:
            sem_int = int(cleaned_sem)
            if 1 <= sem_int <= 8:
                conditions.append("semester = %s")
                params.append(sem_int)
        except ValueError:
            pass

    cleaned_att = attendance_filter.strip().lower()
    if cleaned_att == "good":
        conditions.append("attendance >= 75")
    elif cleaned_att == "low":
        conditions.append("attendance < 75")

    order_clause = SORT_CLAUSES.get(sort_by.strip().lower(), SORT_CLAUSES["newest"])
    where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    sql = f"""
        SELECT id, usn, full_name, email, phone, guardian_phone, department, semester,
               cgpa, attendance, photo_filename, created_at, updated_at
        FROM students
        {where_clause}
        ORDER BY {order_clause}
    """  # nosec B608

    with db_cursor() as (cursor, engine):
        cursor.execute(format_query(sql, engine), tuple(params))
        rows = cursor.fetchall()

    return [serialize_student(row) for row in rows]


def get_student_by_id(student_id: int) -> dict[str, Any]:
    """Fetch a single student record by primary key ID."""
    sql = """
        SELECT id, usn, full_name, email, phone, guardian_phone, department, semester,
               cgpa, attendance, photo_filename, created_at, updated_at
        FROM students
        WHERE id = %s
    """
    with db_cursor() as (cursor, engine):
        cursor.execute(format_query(sql, engine), (student_id,))
        row = cursor.fetchone()

    if not row:
        raise NotFoundError(f"Student with ID {student_id} was not found.")

    return serialize_student(row)


def create_student(payload: Any, photo_filename: str | None = None) -> dict[str, Any]:
    """Validate and insert a new student record with optional photo filename."""
    data = validate_student_payload(payload)
    sql = """
        INSERT INTO students
            (usn, full_name, email, phone, guardian_phone, department, semester, cgpa, attendance, photo_filename)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """
    try:
        with db_cursor(commit=True) as (cursor, engine):
            cursor.execute(
                format_query(sql, engine),
                (
                    data["usn"],
                    data["full_name"],
                    data["email"],
                    data["phone"],
                    data["guardian_phone"],
                    data["department"],
                    data["semester"],
                    data["cgpa"],
                    data["attendance"],
                    photo_filename,
                ),
            )
            new_id = cursor.lastrowid
    except DuplicateRecordError as exc:
        msg = str(exc).lower()
        if "email" in msg:
            raise ValidationError({"email": "A student with this email already exists."}) from exc
        raise ValidationError({"usn": "A student with this USN already exists."}) from exc

    return get_student_by_id(new_id)


def update_student(
    student_id: int,
    payload: Any,
    photo_filename: str | None = None,
    remove_photo: bool = False,
) -> dict[str, Any]:
    """Validate and update an existing student record and optional photo."""
    existing = get_student_by_id(student_id)
    data = validate_student_payload(payload)

    if remove_photo:
        final_photo = None
    elif photo_filename is not None:
        final_photo = photo_filename
    else:
        final_photo = existing.get("photo_filename")

    sql = """
        UPDATE students
        SET usn = %s,
            full_name = %s,
            email = %s,
            phone = %s,
            guardian_phone = %s,
            department = %s,
            semester = %s,
            cgpa = %s,
            attendance = %s,
            photo_filename = %s,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = %s
    """
    try:
        with db_cursor(commit=True) as (cursor, engine):
            cursor.execute(
                format_query(sql, engine),
                (
                    data["usn"],
                    data["full_name"],
                    data["email"],
                    data["phone"],
                    data["guardian_phone"],
                    data["department"],
                    data["semester"],
                    data["cgpa"],
                    data["attendance"],
                    final_photo,
                    student_id,
                ),
            )
    except DuplicateRecordError as exc:
        msg = str(exc).lower()
        if "email" in msg:
            raise ValidationError({"email": "A student with this email already exists."}) from exc
        raise ValidationError({"usn": "A student with this USN already exists."}) from exc

    return get_student_by_id(student_id)


def update_student_attendance(student_id: int, raw_attendance: Any) -> dict[str, Any]:
    """Update only the attendance percentage of an existing student."""
    get_student_by_id(student_id)
    attendance = parse_attendance_value(raw_attendance, required=True)
    sql = """
        UPDATE students
        SET attendance = %s,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = %s
    """
    with db_cursor(commit=True) as (cursor, engine):
        cursor.execute(format_query(sql, engine), (attendance, student_id))
    return get_student_by_id(student_id)


def delete_student(student_id: int) -> None:
    """Delete a student record by ID."""
    get_student_by_id(student_id)
    sql = "DELETE FROM students WHERE id = %s"
    with db_cursor(commit=True) as (cursor, engine):
        cursor.execute(format_query(sql, engine), (student_id,))


def get_dashboard_stats() -> dict[str, Any]:
    """Compute summary metrics, CGPA/attendance stats, and top performer."""
    summary_sql = """
        SELECT
            COUNT(*) AS total_students,
            COUNT(DISTINCT department) AS total_departments,
            COALESCE(AVG(cgpa), 0) AS average_cgpa,
            COALESCE(AVG(attendance), 0) AS average_attendance,
            SUM(CASE WHEN cgpa >= 8.5 THEN 1 ELSE 0 END) AS honors_students,
            SUM(CASE WHEN cgpa >= 7.0 AND cgpa < 8.5 THEN 1 ELSE 0 END) AS first_class_students,
            SUM(CASE WHEN cgpa < 7.0 THEN 1 ELSE 0 END) AS second_class_students,
            SUM(CASE WHEN attendance < 75 THEN 1 ELSE 0 END) AS low_attendance_count
        FROM students
    """
    dept_sql = """
        SELECT department, COUNT(*) AS count
        FROM students
        GROUP BY department
        ORDER BY count DESC, department ASC
    """
    top_sql = """
        SELECT usn, full_name, department, semester, cgpa, attendance, photo_filename
        FROM students
        ORDER BY cgpa DESC, attendance DESC, id ASC
        LIMIT 1
    """
    with db_cursor() as (cursor, engine):
        cursor.execute(format_query(summary_sql, engine))
        summary = cursor.fetchone() or {}
        cursor.execute(format_query(dept_sql, engine))
        dept_rows = cursor.fetchall()
        cursor.execute(format_query(top_sql, engine))
        top_row = cursor.fetchone()

    avg_cgpa = summary.get("average_cgpa") or 0
    if isinstance(avg_cgpa, Decimal):
        avg_cgpa = float(avg_cgpa)

    avg_attendance = summary.get("average_attendance") or 0
    if isinstance(avg_attendance, Decimal):
        avg_attendance = float(avg_attendance)

    top_student = None
    if top_row:
        top_photo = top_row.get("photo_filename") or None
        top_student = {
            "usn": str(top_row["usn"]),
            "full_name": str(top_row["full_name"]),
            "department": str(top_row["department"]),
            "semester": int(top_row["semester"]),
            "cgpa": round(float(top_row.get("cgpa")), 2),
            "attendance": round(float(top_row.get("attendance") or 0), 2),
            "photo_url": f"/static/uploads/{top_photo}" if top_photo else None,
        }

    return {
        "total_students": int(summary.get("total_students") or 0),
        "total_departments": int(summary.get("total_departments") or 0),
        "average_cgpa": round(float(avg_cgpa), 2),
        "average_attendance": round(float(avg_attendance), 1),
        "honors_students": int(summary.get("honors_students") or 0),
        "low_attendance_count": int(summary.get("low_attendance_count") or 0),
        "cgpa_distribution": {
            "distinction": int(summary.get("honors_students") or 0),
            "first_class": int(summary.get("first_class_students") or 0),
            "second_class": int(summary.get("second_class_students") or 0),
        },
        "top_student": top_student,
        "department_breakdown": [
            {"department": row["department"], "count": int(row["count"])} for row in dept_rows
        ],
    }


def validate_attendance_date(raw_date: Any) -> str:
    """Validate ISO YYYY-MM-DD attendance date string."""
    cleaned = str(raw_date or "").strip()
    if not cleaned:
        return date.today().isoformat()
    try:
        return date.fromisoformat(cleaned).isoformat()
    except ValueError as exc:
        raise ValidationError({"date": "Date must be in YYYY-MM-DD format."}) from exc


def get_daily_attendance(attendance_date: Any = None, department: str = "") -> dict[str, Any]:
    """Return all students paired with their attendance log status for a given date."""
    iso_date = validate_attendance_date(attendance_date)
    cleaned_dept = department.strip().upper()
    params: list[Any] = [iso_date]
    dept_clause = ""
    if cleaned_dept and cleaned_dept != "ALL":
        dept_clause = "WHERE s.department = %s"
        params.append(cleaned_dept)

    sql = f"""
        SELECT
            s.id, s.usn, s.full_name, s.department, s.semester, s.attendance, s.photo_filename,
            al.status AS daily_status
        FROM students s
        LEFT JOIN attendance_logs al
            ON al.student_id = s.id AND al.attendance_date = %s
        {dept_clause}
        ORDER BY s.usn ASC
    """  # nosec B608
    with db_cursor() as (cursor, engine):
        cursor.execute(format_query(sql, engine), tuple(params))
        rows = cursor.fetchall()

    students = []
    for row in rows:
        photo_name = row.get("photo_filename") or None
        students.append(
            {
                "id": int(row["id"]),
                "usn": str(row["usn"]),
                "full_name": str(row["full_name"]),
                "department": str(row["department"]),
                "semester": int(row["semester"]),
                "attendance": round(float(row.get("attendance") or 0), 2),
                "photo_url": f"/static/uploads/{photo_name}" if photo_name else None,
                "status": row.get("daily_status") or "Unmarked",
            }
        )
    return {"date": iso_date, "students": students}


def save_daily_attendance(attendance_date: Any, records: Any) -> dict[str, Any]:
    """Upsert daily Present/Absent logs and recalculate each student's attendance %."""
    iso_date = validate_attendance_date(attendance_date)
    if not isinstance(records, list) or not records:
        raise ValidationError({"records": "At least one student attendance record is required."})

    normalized: list[tuple[int, str]] = []
    for item in records:
        if not isinstance(item, dict):
            raise ValidationError({"records": "Each attendance entry must be an object."})
        try:
            student_id = int(item.get("student_id"))
        except (TypeError, ValueError) as exc:
            raise ValidationError({"records": "Invalid student_id in attendance records."}) from exc

        status = str(item.get("status", "")).strip().title()
        if status not in ("Present", "Absent"):
            raise ValidationError({"status": "Attendance status must be 'Present' or 'Absent'."})
        normalized.append((student_id, status))

    with db_cursor(commit=True) as (cursor, engine):
        upsert_sql = (
            """
            INSERT INTO attendance_logs (student_id, attendance_date, status)
            VALUES (%s, %s, %s)
            ON CONFLICT(student_id, attendance_date) DO UPDATE SET
                status = excluded.status,
                marked_at = CURRENT_TIMESTAMP
            """
            if engine == "sqlite"
            else """
            INSERT INTO attendance_logs (student_id, attendance_date, status)
            VALUES (%s, %s, %s)
            ON DUPLICATE KEY UPDATE
                status = VALUES(status),
                marked_at = CURRENT_TIMESTAMP
            """
        )
        recalc_sql = """
            SELECT
                COUNT(*) AS total_days,
                SUM(CASE WHEN status = 'Present' THEN 1 ELSE 0 END) AS present_days
            FROM attendance_logs
            WHERE student_id = %s
        """
        update_pct_sql = """
            UPDATE students
            SET attendance = %s,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = %s
        """

        updated_ids: list[int] = []
        absent_alert_ids: list[int] = []
        for student_id, status in normalized:
            cursor.execute(format_query("SELECT id FROM students WHERE id = %s", engine), (student_id,))
            if not cursor.fetchone():
                raise NotFoundError(f"Student with ID {student_id} was not found.")

            cursor.execute(
                format_query(
                    "SELECT status FROM attendance_logs WHERE student_id = %s AND attendance_date = %s",
                    engine,
                ),
                (student_id, iso_date),
            )
            prev_row = cursor.fetchone()
            previous_status = prev_row.get("status") if prev_row else None

            cursor.execute(format_query(upsert_sql, engine), (student_id, iso_date, status))
            cursor.execute(format_query(recalc_sql, engine), (student_id,))
            counts = cursor.fetchone() or {}
            total_days = int(counts.get("total_days") or 0)
            present_days = int(counts.get("present_days") or 0)
            pct = round((present_days / total_days) * 100, 2) if total_days > 0 else 85.0
            cursor.execute(format_query(update_pct_sql, engine), (pct, student_id))
            updated_ids.append(student_id)
            if status == "Absent" and previous_status != "Absent":
                absent_alert_ids.append(student_id)

    notifications = []
    for sid in absent_alert_ids:
        student = get_student_by_id(sid)
        notifications.append(send_absent_alert(student, iso_date))

    return {
        "date": iso_date,
        "updated_count": len(updated_ids),
        "notifications": notifications,
        "notifications_count": len(notifications),
    }


def get_student_attendance_history(student_id: int, limit: int = 10) -> list[dict[str, Any]]:
    """Fetch recent daily attendance logs for a specific student."""
    get_student_by_id(student_id)
    sql = """
        SELECT attendance_date, status
        FROM attendance_logs
        WHERE student_id = %s
        ORDER BY attendance_date DESC
        LIMIT %s
    """
    with db_cursor() as (cursor, engine):
        cursor.execute(format_query(sql, engine), (student_id, limit))
        rows = cursor.fetchall()

    return [
        {
            "date": row["attendance_date"].isoformat()
            if hasattr(row["attendance_date"], "isoformat")
            else str(row["attendance_date"]),
            "status": str(row["status"]),
        }
        for row in rows
    ]
