from app.models.user import Roles

def _setup_course_assignment(client, auth_headers):
    t = auth_headers(role=Roles.teacher, email="t@ex.com", password="x")
    rc = client.post("/courses", headers=t, json={"title":"C1","description":"","capacity":None,"start_date":None,"end_date":None})
    course_id = rc.json()["id"]
    ra = client.post("/assignments", headers=t, json={"course_id":course_id,"title":"HW","description":"","due_at":None})
    asg_id = ra.json()["id"]
    return t, course_id, asg_id

def test_submission_and_grading_flow(client, auth_headers):
    t, course_id, asg_id = _setup_course_assignment(client, auth_headers)

    s = auth_headers(role=Roles.student, email="s@ex.com", password="x")
    assert client.post("/enrollments", headers=s, json={"course_id": course_id}).status_code == 201

    r = client.post("/submissions", headers=s, json={"assignment_id": asg_id, "content": "my answer"})
    assert r.status_code == 201
    sub_id = r.json()["id"]

    r2 = client.get(f"/submissions/assignments/{asg_id}", headers=t)
    assert r2.status_code == 200 and len(r2.json()) == 1

    r3 = client.post(f"/submissions/{sub_id}/grade", headers=t, json={"grade": 95})
    assert r3.status_code == 200 and r3.json()["grade"] == 95
