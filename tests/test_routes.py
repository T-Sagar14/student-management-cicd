import io
import os


def test_dashboard_renders(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"Student Management Dashboard" in response.data


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    data = response.get_json()
    assert data["status"] == "healthy"
    assert data["database"] == "connected"


def test_create_and_list_students(client, sample_student_payload):
    create_res = client.post("/api/students", json=sample_student_payload)
    assert create_res.status_code == 201
    created = create_res.get_json()
    assert created["student"]["usn"] == "1MS22CS001"
    assert created["stats"]["total_students"] == 1
    assert created["stats"]["honors_students"] == 1

    list_res = client.get("/api/students")
    assert list_res.status_code == 200
    listed = list_res.get_json()
    assert listed["count"] == 1
    assert listed["students"][0]["full_name"] == "Aarav Sharma"


def test_duplicate_usn_and_email_rejected(client, sample_student_payload):
    first = client.post("/api/students", json=sample_student_payload)
    assert first.status_code == 201

    dup_usn = {**sample_student_payload, "email": "other@college.edu"}
    res_usn = client.post("/api/students", json=dup_usn)
    assert res_usn.status_code == 409
    assert "usn" in res_usn.get_json()["errors"]

    dup_email = {**sample_student_payload, "usn": "1MS22CS002"}
    res_email = client.post("/api/students", json=dup_email)
    assert res_email.status_code == 409
    assert "email" in res_email.get_json()["errors"]


def test_search_by_name_or_usn_and_department(client):
    students = [
        {
            "usn": "1MS22CS001",
            "full_name": "Aarav Sharma",
            "email": "aarav@college.edu",
            "phone": "9876543210",
            "department": "CSE",
            "semester": 6,
            "cgpa": 9.10,
        },
        {
            "usn": "1MS22EC027",
            "full_name": "Rohan Kulkarni",
            "email": "rohan@college.edu",
            "phone": "9900112233",
            "department": "ECE",
            "semester": 4,
            "cgpa": 8.10,
        },
    ]
    for item in students:
        assert client.post("/api/students", json=item).status_code == 201

    by_name = client.get("/api/students?q=aarav").get_json()
    assert by_name["count"] == 1
    assert by_name["students"][0]["usn"] == "1MS22CS001"

    by_usn = client.get("/api/students?q=ec027").get_json()
    assert by_usn["count"] == 1
    assert by_usn["students"][0]["full_name"] == "Rohan Kulkarni"

    by_dept = client.get("/api/students?department=ECE").get_json()
    assert by_dept["count"] == 1
    assert by_dept["students"][0]["department"] == "ECE"


def test_update_student(client, sample_student_payload):
    created = client.post("/api/students", json=sample_student_payload).get_json()["student"]
    student_id = created["id"]

    updated_payload = {
        **sample_student_payload,
        "full_name": "Aarav K Sharma",
        "semester": 7,
        "cgpa": 9.35,
    }
    res = client.put(f"/api/students/{student_id}", json=updated_payload)
    assert res.status_code == 200
    body = res.get_json()
    assert body["student"]["full_name"] == "Aarav K Sharma"
    assert body["student"]["semester"] == 7
    assert body["student"]["cgpa"] == 9.35


def test_delete_student_and_not_found(client, sample_student_payload):
    created = client.post("/api/students", json=sample_student_payload).get_json()["student"]
    student_id = created["id"]

    del_res = client.delete(f"/api/students/{student_id}")
    assert del_res.status_code == 200
    assert del_res.get_json()["stats"]["total_students"] == 0

    get_res = client.get(f"/api/students/{student_id}")
    assert get_res.status_code == 404

    del_again = client.delete(f"/api/students/{student_id}")
    assert del_again.status_code == 404


def test_invalid_json_returns_400(client):
    res = client.post("/api/students", data="not-json", content_type="application/json")
    assert res.status_code == 400
    assert "error" in res.get_json()


def test_semester_filter_sorting_stats_and_csv_export(client):
    students = [
        {
            "usn": "1MS22CS001",
            "full_name": "Zoya Khan",
            "email": "zoya@college.edu",
            "phone": "9876543210",
            "department": "CSE",
            "semester": 6,
            "cgpa": 9.40,
        },
        {
            "usn": "1MS22EC010",
            "full_name": "Arjun Mehta",
            "email": "arjun@college.edu",
            "phone": "9876543211",
            "department": "ECE",
            "semester": 4,
            "cgpa": 6.80,
        },
        {
            "usn": "1MS22IS020",
            "full_name": "Meera Nair",
            "email": "meera@college.edu",
            "phone": "9876543212",
            "department": "ISE",
            "semester": 6,
            "cgpa": 7.90,
        },
    ]
    for item in students:
        assert client.post("/api/students", json=item).status_code == 201

    sem_res = client.get("/api/students?semester=6&sort=name_asc").get_json()
    assert sem_res["count"] == 2
    assert [s["full_name"] for s in sem_res["students"]] == ["Meera Nair", "Zoya Khan"]

    cgpa_sorted = client.get("/api/students?sort=cgpa_desc").get_json()
    assert cgpa_sorted["students"][0]["usn"] == "1MS22CS001"
    assert cgpa_sorted["stats"]["top_student"]["full_name"] == "Zoya Khan"
    assert cgpa_sorted["stats"]["cgpa_distribution"] == {
        "distinction": 1,
        "first_class": 1,
        "second_class": 1,
    }

    export_res = client.get("/api/students/export?semester=6")
    assert export_res.status_code == 200
    assert export_res.mimetype == "text/csv"
    csv_text = export_res.data.decode("utf-8")
    assert "USN,Full Name,Email" in csv_text
    assert "1MS22CS001,Zoya Khan" in csv_text
    assert "1MS22EC010" not in csv_text


def test_attendance_update_filter_and_photo_upload(app, client):
    upload_data = {
        "usn": "1MS22CS088",
        "full_name": "Kavya Rao",
        "email": "kavya@college.edu",
        "phone": "9876543299",
        "department": "CSE",
        "semester": "5",
        "cgpa": "8.90",
        "attendance": "65.0",
        "photo": (io.BytesIO(b"\x89PNG\r\n\x1a\nfake-png-bytes"), "avatar.png"),
    }
    res = client.post("/api/students", data=upload_data, content_type="multipart/form-data")
    assert res.status_code == 201
    created = res.get_json()["student"]
    assert created["attendance"] == 65.0
    assert created["photo_filename"] is not None
    assert created["photo_url"].startswith("/static/uploads/")

    saved_path = os.path.join(app.config["UPLOAD_FOLDER"], created["photo_filename"])
    assert os.path.isfile(saved_path)

    low_res = client.get("/api/students?attendance=low").get_json()
    assert low_res["count"] == 1
    assert low_res["stats"]["low_attendance_count"] == 1

    patch_res = client.patch(
        f"/api/students/{created['id']}/attendance",
        json={"attendance": 88.5},
    )
    assert patch_res.status_code == 200
    assert patch_res.get_json()["student"]["attendance"] == 88.5
    assert patch_res.get_json()["stats"]["low_attendance_count"] == 0

    bad_file_res = client.put(
        f"/api/students/{created['id']}",
        data={
            **{k: v for k, v in upload_data.items() if k != "photo"},
            "photo": (io.BytesIO(b"bad"), "malware.exe"),
        },
        content_type="multipart/form-data",
    )
    assert bad_file_res.status_code == 400
    assert "photo" in bad_file_res.get_json()["errors"]

    del_res = client.delete(f"/api/students/{created['id']}")
    assert del_res.status_code == 200
    assert not os.path.exists(saved_path)


def test_authentication_flow_and_protection(app, anon_client):
    home_res = anon_client.get("/")
    assert home_res.status_code == 302
    assert "/login" in home_res.headers["Location"]

    api_res = anon_client.get("/api/students")
    assert api_res.status_code == 401

    health_res = anon_client.get("/health")
    assert health_res.status_code == 200

    bad_login = anon_client.post(
        "/login",
        json={"username": app.config["ADMIN_USERNAME"], "password": "wrong-password"},
    )
    assert bad_login.status_code == 401

    good_login = anon_client.post(
        "/login",
        json={
            "username": app.config["ADMIN_USERNAME"],
            "password": app.config["ADMIN_PASSWORD"],
        },
    )
    assert good_login.status_code == 200
    assert anon_client.get("/api/students").status_code == 200

    logout_res = anon_client.get("/logout")
    assert logout_res.status_code == 302
    assert anon_client.get("/api/students").status_code == 401


def test_daily_attendance_register_and_history(client, sample_student_payload):
    created = client.post("/api/students", json=sample_student_payload).get_json()["student"]
    student_id = created["id"]

    reg_day1 = client.post(
        "/api/attendance/bulk",
        json={
            "date": "2026-12-01",
            "records": [{"student_id": student_id, "status": "Present"}],
        },
    )
    assert reg_day1.status_code == 200

    reg_day2 = client.post(
        "/api/attendance/bulk",
        json={
            "date": "2026-12-02",
            "records": [{"student_id": student_id, "status": "Absent"}],
        },
    )
    assert reg_day2.status_code == 200

    updated_student = client.get(f"/api/students/{student_id}").get_json()["student"]
    assert updated_student["attendance"] == 50.0

    day1_view = client.get("/api/attendance?date=2026-12-01").get_json()
    assert day1_view["students"][0]["status"] == "Present"

    history = client.get(f"/api/students/{student_id}/attendance-history").get_json()["history"]
    assert len(history) == 2
    assert history[0]["date"] == "2026-12-02"
    assert history[0]["status"] == "Absent"

    # Day 2 Absent mark should have triggered 1 guardian SMS alert
    assert reg_day2.get_json()["notifications_count"] == 1
    assert reg_day2.get_json()["notifications"][0]["guardian_phone"] == "9876500001"

    # Re-saving Absent for the same date should not send a duplicate alert
    reg_day2_repeat = client.post(
        "/api/attendance/bulk",
        json={
            "date": "2026-12-02",
            "records": [{"student_id": student_id, "status": "Absent"}],
        },
    )
    assert reg_day2_repeat.status_code == 200
    assert reg_day2_repeat.get_json()["notifications_count"] == 0

    notif_res = client.get("/api/notifications")
    assert notif_res.status_code == 200
    notif_data = notif_res.get_json()
    assert notif_data["count"] == 1
    assert notif_data["provider"] == "simulated"
    msg = notif_data["notifications"][0]["message"]
    assert "Dear Parent, your son/daughter" in msg
    assert "absent on 2026-12-02" in msg
    assert "attend their next classes regularly" in msg

    # Configure one global/demo parent alert phone and verify new absent alert uses it
    set_phone = client.put("/api/settings/alert-phone", json={"override_phone": "9988776655"})
    assert set_phone.status_code == 200
    assert set_phone.get_json()["override_phone"] == "9988776655"

    reg_day3 = client.post(
        "/api/attendance/bulk",
        json={
            "date": "2026-12-03",
            "records": [{"student_id": student_id, "status": "Absent"}],
        },
    )
    assert reg_day3.status_code == 200
    assert reg_day3.get_json()["notifications"][0]["guardian_phone"] == "9988776655"

    clear_phone = client.put("/api/settings/alert-phone", json={"override_phone": ""})
    assert clear_phone.status_code == 200
    assert clear_phone.get_json()["override_phone"] == ""
