import os

import pytest

from app import create_app
from app.db import reset_memory_sqlite


@pytest.fixture
def app(tmp_path):
    """Create an isolated Flask test application backed by in-memory SQLite."""
    reset_memory_sqlite()
    flask_app = create_app(config_name="testing", initialize_db=True)
    upload_dir = tmp_path / "uploads"
    os.makedirs(upload_dir, exist_ok=True)
    flask_app.config["UPLOAD_FOLDER"] = str(upload_dir)
    yield flask_app
    reset_memory_sqlite()


@pytest.fixture
def anon_client(app):
    """Return an unauthenticated Flask test client."""
    return app.test_client()


@pytest.fixture
def client(app):
    """Return an authenticated Flask test client for dashboard and API testing."""
    test_client = app.test_client()
    with test_client.session_transaction() as sess:
        sess["user"] = app.config["ADMIN_USERNAME"]
        sess["display_name"] = app.config["ADMIN_DISPLAY_NAME"]
    return test_client


@pytest.fixture
def sample_student_payload():
    """Return a valid sample student payload."""
    return {
        "usn": "1MS22CS001",
        "full_name": "Aarav Sharma",
        "email": "aarav.sharma@college.edu",
        "phone": "9876543210",
        "guardian_phone": "9876500001",
        "department": "CSE",
        "semester": 6,
        "cgpa": 9.15,
    }
