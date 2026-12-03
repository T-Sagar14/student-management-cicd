import pytest

from app.models import ValidationError, validate_student_payload


def test_validate_student_payload_normalizes_valid_input():
    payload = {
        "usn": "  1ms22cs001 ",
        "full_name": "  Aarav   Sharma ",
        "email": " AARAV.SHARMA@COLLEGE.EDU ",
        "phone": "98765-43210",
        "department": "cse",
        "semester": "6",
        "cgpa": "9.126",
    }

    cleaned = validate_student_payload(payload)

    assert cleaned["usn"] == "1MS22CS001"
    assert cleaned["full_name"] == "Aarav Sharma"
    assert cleaned["email"] == "aarav.sharma@college.edu"
    assert cleaned["phone"] == "9876543210"
    assert cleaned["department"] == "CSE"
    assert cleaned["semester"] == 6
    assert cleaned["cgpa"] == 9.13


def test_validate_student_payload_rejects_non_dict():
    with pytest.raises(ValidationError) as exc_info:
        validate_student_payload(["not", "a", "dict"])

    assert "payload" in exc_info.value.errors


@pytest.mark.parametrize(
    "field,invalid_value",
    [
        ("usn", "12"),
        ("usn", "1MS-22CS!"),
        ("full_name", "12345"),
        ("full_name", "A"),
        ("email", "invalid-email"),
        ("phone", "12345"),
        ("phone", "abcdefghij"),
        ("guardian_phone", "12345"),
        ("guardian_phone", ""),
        ("department", "INVALID_DEPT"),
        ("semester", 0),
        ("semester", 9),
        ("semester", "abc"),
        ("cgpa", -0.5),
        ("cgpa", 10.5),
        ("cgpa", "not-a-number"),
        ("attendance", -1),
        ("attendance", 101),
        ("attendance", "abc"),
        ("attendance", ""),
    ],
)
def test_validate_student_payload_rejects_invalid_fields(field, invalid_value):
    payload = {
        "usn": "1MS22CS001",
        "full_name": "Aarav Sharma",
        "email": "aarav@college.edu",
        "phone": "9876543210",
        "department": "CSE",
        "semester": 6,
        "cgpa": 8.75,
        "attendance": 90.0,
    }
    payload[field] = invalid_value

    with pytest.raises(ValidationError) as exc_info:
        validate_student_payload(payload)

    assert field in exc_info.value.errors
