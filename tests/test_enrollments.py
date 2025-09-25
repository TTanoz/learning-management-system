from app.models.user import Roles

def _create_course(client, headers, title="C1"):
    r = client.post("/courses", headers=headers, json={"title":title,"description":"","capacity":1,"start_date":None,"end_date":None})
    assert r.status_code == 201, r.text
    return r.json()["id"]

def test_student_enroll_and_unenroll(client, auth_headers):
    t = auth_headers(role=Roles.teacher, email="t@ex.com", password="x")
    c_id = _create_course(client, t, title="CEnroll")

    s = auth_headers(role=Roles.student, email="s@ex.com", password="x")
    r = client.post("/enrollments", headers=s, json={"course_id": c_id})
    assert r.status_code == 201
    r2 = client.get("/enrollments/my", headers=s)
    assert r2.status_code == 200 and len(r2.json()) == 1

    r3 = client.delete(f"/enrollments/{c_id}", headers=s)
    assert r3.status_code == 204

def test_capacity_limit(client, auth_headers):
    t = auth_headers(role=Roles.teacher, email="tt@ex.com", password="x")
    c_id = _create_course(client, t, title="Limited")

    s1 = auth_headers(role=Roles.student, email="s1@ex.com", password="x")
    s2 = auth_headers(role=Roles.student, email="s2@ex.com", password="x")

    assert client.post("/enrollments", headers=s1, json={"course_id": c_id}).status_code == 201
    assert client.post("/enrollments", headers=s2, json={"course_id": c_id}).status_code == 409
