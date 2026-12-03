import csv
import io
import os
import uuid
from functools import wraps

from flask import (
    Blueprint,
    Response,
    current_app,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash
from werkzeug.utils import secure_filename

from app.db import DatabaseError, check_db_health
from app.models import (
    ALLOWED_DEPARTMENTS,
    NotFoundError,
    ValidationError,
    create_student,
    delete_student,
    get_daily_attendance,
    get_dashboard_stats,
    get_student_attendance_history,
    get_student_by_id,
    list_students,
    save_daily_attendance,
    update_student,
    update_student_attendance,
)
from app.notifications import (
    get_override_parent_phone,
    is_twilio_configured,
    list_notifications,
    set_override_parent_phone,
)

main_bp = Blueprint("main", __name__)


def login_required(view_func):
    """Protect dashboard and API endpoints unless the user has an active session."""

    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if session.get("user"):
            return view_func(*args, **kwargs)
        if request.path.startswith("/api/"):
            return jsonify({"error": "Authentication required."}), 401
        return redirect(url_for("main.login"))

    return wrapped


def _is_allowed_image(filename: str) -> bool:
    """Verify the uploaded filename has a permitted image extension."""
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in current_app.config.get("ALLOWED_IMAGE_EXTENSIONS", {"png", "jpg", "jpeg", "webp", "gif"})


def _save_uploaded_photo(file_storage) -> str | None:
    """Validate and persist an uploaded student photo, returning its unique filename."""
    if not file_storage or not file_storage.filename:
        return None

    cleaned_name = secure_filename(file_storage.filename)
    if not cleaned_name or not _is_allowed_image(cleaned_name):
        raise ValidationError({"photo": "Photo must be a PNG, JPG, JPEG, WEBP, or GIF image."})

    ext = cleaned_name.rsplit(".", 1)[1].lower()
    unique_name = f"{uuid.uuid4().hex}.{ext}"
    upload_dir = current_app.config["UPLOAD_FOLDER"]
    os.makedirs(upload_dir, exist_ok=True)
    file_storage.save(os.path.join(upload_dir, unique_name))
    return unique_name


def _remove_photo_file(filename: str | None) -> None:
    """Remove an obsolete student photo from disk without raising if missing."""
    if not filename:
        return
    upload_dir = current_app.config["UPLOAD_FOLDER"]
    file_path = os.path.join(upload_dir, os.path.basename(filename))
    if os.path.isfile(file_path):
        os.remove(file_path)


def _extract_student_request_data():
    """Parse either JSON or multipart/form-data student payloads."""
    if request.content_type and "multipart/form-data" in request.content_type.lower():
        payload = request.form.to_dict()
        remove_photo = str(payload.pop("remove_photo", "")).lower() in ("1", "true", "yes")
        photo_file = request.files.get("photo")
        return payload, photo_file, remove_photo

    payload = request.get_json(silent=True)
    if payload is None:
        return None, None, False
    remove_photo = bool(payload.get("remove_photo", False)) if isinstance(payload, dict) else False
    return payload, None, remove_photo


def _validation_error_response(exc: ValidationError):
    """Build a consistent 400/409 JSON response from a ValidationError."""
    status_code = 409 if any("already exists" in msg for msg in exc.errors.values()) else 400
    return jsonify({"error": "Validation failed.", "errors": exc.errors}), status_code


@main_bp.route("/login", methods=["GET", "POST"])
def login():
    """Render and process faculty/admin login."""
    if session.get("user") and request.method == "GET":
        return redirect(url_for("main.dashboard"))

    error_message = None
    if request.method == "POST":
        json_data = request.get_json(silent=True)
        data = json_data if isinstance(json_data, dict) else request.form
        username = str(data.get("username", "")).strip()
        password = str(data.get("password", ""))

        expected_user = current_app.config["ADMIN_USERNAME"]
        password_hash = current_app.config["ADMIN_PASSWORD_HASH"]

        if username == expected_user and check_password_hash(password_hash, password):
            session["user"] = username
            session["display_name"] = current_app.config["ADMIN_DISPLAY_NAME"]
            if json_data is not None:
                return jsonify({"message": "Login successful.", "user": username}), 200
            return redirect(url_for("main.dashboard"))

        error_message = "Invalid username or password."
        if json_data is not None:
            return jsonify({"error": error_message}), 401

    return render_template(
        "login.html",
        error=error_message,
        demo_username=current_app.config["ADMIN_USERNAME"],
    )


@main_bp.route("/logout", methods=["GET", "POST"])
def logout():
    """Clear the active user session and redirect to the login page."""
    session.clear()
    return redirect(url_for("main.login"))


@main_bp.route("/", methods=["GET"])
@login_required
def dashboard():
    """Render the main Student Management Dashboard."""
    return render_template(
        "index.html",
        departments=ALLOWED_DEPARTMENTS,
        admin_name=session.get("display_name", current_app.config["ADMIN_DISPLAY_NAME"]),
    )


@main_bp.route("/health", methods=["GET"])
def health_check():
    """Health check endpoint used by Docker and Jenkins deployment verification."""
    db_ok, db_status = check_db_health()
    status_code = 200 if db_ok else 503
    return (
        jsonify(
            {
                "status": "healthy" if db_ok else "unhealthy",
                "database": db_status,
            }
        ),
        status_code,
    )


@main_bp.route("/api/students", methods=["GET"])
@login_required
def api_list_students():
    """Return filtered student list along with dashboard summary metrics."""
    search_query = request.args.get("q", "")
    department = request.args.get("department", "")
    semester = request.args.get("semester", "")
    attendance_filter = request.args.get("attendance", "")
    sort_by = request.args.get("sort", "newest")
    try:
        students = list_students(
            search_query=search_query,
            department=department,
            semester=semester,
            attendance_filter=attendance_filter,
            sort_by=sort_by,
        )
        stats = get_dashboard_stats()
        return jsonify({"students": students, "stats": stats, "count": len(students)}), 200
    except DatabaseError as exc:
        return jsonify({"error": "Database error occurred.", "details": str(exc)}), 500


@main_bp.route("/api/students/export", methods=["GET"])
@login_required
def api_export_students():
    """Export filtered student records as a downloadable CSV file."""
    search_query = request.args.get("q", "")
    department = request.args.get("department", "")
    semester = request.args.get("semester", "")
    attendance_filter = request.args.get("attendance", "")
    sort_by = request.args.get("sort", "newest")
    try:
        students = list_students(
            search_query=search_query,
            department=department,
            semester=semester,
            attendance_filter=attendance_filter,
            sort_by=sort_by,
        )
    except DatabaseError as exc:
        return jsonify({"error": "Database error occurred.", "details": str(exc)}), 500

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "ID",
            "USN",
            "Full Name",
            "Email",
            "Phone",
            "Guardian Phone",
            "Department",
            "Semester",
            "CGPA",
            "Attendance (%)",
        ]
    )
    for student in students:
        writer.writerow(
            [
                student["id"],
                student["usn"],
                student["full_name"],
                student["email"],
                student["phone"],
                student["guardian_phone"],
                student["department"],
                student["semester"],
                f"{student['cgpa']:.2f}",
                f"{student['attendance']:.2f}",
            ]
        )

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=students_export.csv"},
    )


@main_bp.route("/api/students/<int:student_id>", methods=["GET"])
@login_required
def api_get_student(student_id: int):
    """Fetch details for a single student."""
    try:
        student = get_student_by_id(student_id)
        return jsonify({"student": student}), 200
    except NotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    except DatabaseError as exc:
        return jsonify({"error": "Database error occurred.", "details": str(exc)}), 500


@main_bp.route("/api/students/<int:student_id>/attendance-history", methods=["GET"])
@login_required
def api_student_attendance_history(student_id: int):
    """Return recent daily attendance log entries for a student."""
    try:
        history = get_student_attendance_history(student_id)
        return jsonify({"history": history}), 200
    except NotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    except DatabaseError as exc:
        return jsonify({"error": "Database error occurred.", "details": str(exc)}), 500


@main_bp.route("/api/students", methods=["POST"])
@login_required
def api_create_student():
    """Create a new student record from JSON or multipart form payload."""
    payload, photo_file, _ = _extract_student_request_data()
    if payload is None:
        return jsonify({"error": "Invalid or missing request payload."}), 400

    saved_photo = None
    try:
        saved_photo = _save_uploaded_photo(photo_file)
        student = create_student(payload, photo_filename=saved_photo)
        stats = get_dashboard_stats()
        return (
            jsonify(
                {
                    "message": "Student added successfully.",
                    "student": student,
                    "stats": stats,
                }
            ),
            201,
        )
    except ValidationError as exc:
        _remove_photo_file(saved_photo)
        return _validation_error_response(exc)
    except DatabaseError as exc:
        _remove_photo_file(saved_photo)
        return jsonify({"error": "Database error occurred.", "details": str(exc)}), 500


@main_bp.route("/api/students/<int:student_id>", methods=["PUT"])
@login_required
def api_update_student(student_id: int):
    """Update an existing student record and optional photo by ID."""
    payload, photo_file, remove_photo = _extract_student_request_data()
    if payload is None:
        return jsonify({"error": "Invalid or missing request payload."}), 400

    saved_photo = None
    try:
        existing = get_student_by_id(student_id)
        saved_photo = _save_uploaded_photo(photo_file)
        student = update_student(
            student_id,
            payload,
            photo_filename=saved_photo,
            remove_photo=remove_photo,
        )
        if saved_photo or remove_photo:
            _remove_photo_file(existing.get("photo_filename"))
        stats = get_dashboard_stats()
        return (
            jsonify(
                {
                    "message": "Student updated successfully.",
                    "student": student,
                    "stats": stats,
                }
            ),
            200,
        )
    except NotFoundError as exc:
        _remove_photo_file(saved_photo)
        return jsonify({"error": str(exc)}), 404
    except ValidationError as exc:
        _remove_photo_file(saved_photo)
        return _validation_error_response(exc)
    except DatabaseError as exc:
        _remove_photo_file(saved_photo)
        return jsonify({"error": "Database error occurred.", "details": str(exc)}), 500


@main_bp.route("/api/students/<int:student_id>/attendance", methods=["PATCH"])
@login_required
def api_update_attendance(student_id: int):
    """Quick-update attendance percentage for a student."""
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict) or "attendance" not in payload:
        return jsonify({"error": "JSON payload with 'attendance' is required."}), 400

    try:
        student = update_student_attendance(student_id, payload.get("attendance"))
        stats = get_dashboard_stats()
        return (
            jsonify(
                {
                    "message": "Attendance updated successfully.",
                    "student": student,
                    "stats": stats,
                }
            ),
            200,
        )
    except NotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    except ValidationError as exc:
        return _validation_error_response(exc)
    except DatabaseError as exc:
        return jsonify({"error": "Database error occurred.", "details": str(exc)}), 500


@main_bp.route("/api/attendance", methods=["GET"])
@login_required
def api_get_daily_attendance():
    """Return daily attendance register status for all students on a specific date."""
    attendance_date = request.args.get("date", "")
    department = request.args.get("department", "")
    try:
        register = get_daily_attendance(attendance_date=attendance_date, department=department)
        return jsonify(register), 200
    except ValidationError as exc:
        return _validation_error_response(exc)
    except DatabaseError as exc:
        return jsonify({"error": "Database error occurred.", "details": str(exc)}), 500


@main_bp.route("/api/attendance/bulk", methods=["POST"])
@login_required
def api_save_daily_attendance():
    """Save daily Present/Absent register and recalculate student attendance percentages."""
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "Invalid or missing JSON payload."}), 400

    try:
        result = save_daily_attendance(payload.get("date"), payload.get("records"))
        stats = get_dashboard_stats()
        sent_count = result.get("notifications_count", 0)
        msg = f"Saved daily attendance for {result['updated_count']} students."
        if sent_count > 0:
            msg += f" Sent {sent_count} absent alert(s) to guardian phone(s)."
        return (
            jsonify(
                {
                    "message": msg,
                    **result,
                    "stats": stats,
                }
            ),
            200,
        )
    except NotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    except ValidationError as exc:
        return _validation_error_response(exc)
    except DatabaseError as exc:
        return jsonify({"error": "Database error occurred.", "details": str(exc)}), 500


@main_bp.route("/api/notifications", methods=["GET"])
@login_required
def api_list_notifications():
    """Return recent guardian absent SMS notification logs."""
    try:
        logs = list_notifications(limit=50)
        provider_mode = "twilio" if is_twilio_configured() else "simulated"
        override_phone = get_override_parent_phone()
        return (
            jsonify(
                {
                    "notifications": logs,
                    "count": len(logs),
                    "provider": provider_mode,
                    "override_phone": override_phone,
                }
            ),
            200,
        )
    except DatabaseError as exc:
        return jsonify({"error": "Database error occurred.", "details": str(exc)}), 500


@main_bp.route("/api/settings/alert-phone", methods=["GET", "PUT"])
@login_required
def api_alert_phone_setting():
    """Get or update the optional single parent/demo phone number for absent alerts."""
    try:
        if request.method == "GET":
            return jsonify({"override_phone": get_override_parent_phone()}), 200

        payload = request.get_json(silent=True)
        if not isinstance(payload, dict) or "override_phone" not in payload:
            return jsonify({"error": "JSON payload with 'override_phone' is required."}), 400

        saved_phone = set_override_parent_phone(payload.get("override_phone"))
        msg = (
            f"Absent alerts will now be sent to {saved_phone}."
            if saved_phone
            else "Override number cleared. Alerts will use each student's guardian phone."
        )
        return jsonify({"message": msg, "override_phone": saved_phone}), 200
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except DatabaseError as exc:
        return jsonify({"error": "Database error occurred.", "details": str(exc)}), 500


@main_bp.route("/api/students/<int:student_id>", methods=["DELETE"])
@login_required
def api_delete_student(student_id: int):
    """Delete an existing student record and its uploaded photo by ID."""
    try:
        existing = get_student_by_id(student_id)
        delete_student(student_id)
        _remove_photo_file(existing.get("photo_filename"))
        stats = get_dashboard_stats()
        return (
            jsonify(
                {
                    "message": "Student deleted successfully.",
                    "stats": stats,
                }
            ),
            200,
        )
    except NotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    except DatabaseError as exc:
        return jsonify({"error": "Database error occurred.", "details": str(exc)}), 500
