from app.models.user import Roles

def test_teacher_creates_course(client, auth_headers):
    headers = auth_headers(role=Roles.teacher, email="t1@ex.com", password="x")
    payload = {"title": "FastAPI 101", "description": "intro", "capacity": 2, "start_date": None, "end_date": None}
    r = client.post("/courses", headers=headers, json=payload)
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["title"] == "FastAPI 101"

def test_student_cannot_create_course(client, auth_headers):
    headers = auth_headers(role=Roles.student, email="s1@ex.com", password="x")
    payload = {"title": "Hack", "description": "", "capacity": None, "start_date": None, "end_date": None}
    r = client.post("/courses", headers=headers, json=payload)
    assert r.status_code == 403

def test_update_course_only_owner_teacher(client, auth_headers):
    t_headers = auth_headers(role=Roles.teacher, email="t2@ex.com", password="x")
    r = client.post("/courses", headers=t_headers, json={"title":"A","description":"","capacity":None,"start_date":None,"end_date":None})
    course_id = r.json()["id"]

    t2_headers = auth_headers(role=Roles.teacher, email="t3@ex.com", password="x")
    r2 = client.patch(f"/courses/{course_id}", headers=t2_headers, json={"title":"B"})
    assert r2.status_code == 403

    r3 = client.patch(f"/courses/{course_id}", headers=t_headers, json={"title":"B"})
    assert r3.status_code == 200
    assert r3.json()["title"] == "B"
