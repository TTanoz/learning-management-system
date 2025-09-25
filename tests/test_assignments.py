from app.models.user import Roles

def _make_course(client, t_headers):
    r = client.post("/courses", headers=t_headers, json={"title":"A","description":"","capacity":None,"start_date":None,"end_date":None})
    assert r.status_code == 201
    return r.json()["id"]

def test_teacher_crud_assignment(client, auth_headers):
    t = auth_headers(role=Roles.teacher, email="t@ex.com", password="x")
    course_id = _make_course(client, t)


    payload = {"course_id": course_id, "title": "HW1", "description": "intro", "due_at": None}
    r = client.post("/assignments", headers=t, json=payload)
    assert r.status_code == 201
    asg_id = r.json()["id"]


    r2 = client.get(f"/assignments/courses/{course_id}", headers=t)
    assert r2.status_code == 200 and len(r2.json()) == 1

    r3 = client.patch(f"/assignments/{asg_id}", headers=t, json={"title":"HW1-upd"})
    assert r3.status_code == 200 and r3.json()["title"] == "HW1-upd"
