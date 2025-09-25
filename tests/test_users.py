from app.models.user import Roles

def test_me_endpoint(client, auth_headers):
    headers = auth_headers(role=Roles.student, email="s1@example.com", password="secret")
    r = client.get("/users/me", headers=headers)
    assert r.status_code == 200
    body = r.json()
    assert body["email"] == "s1@example.com"

def test_change_password(client, auth_headers):
    headers = auth_headers(role=Roles.student, email="s2@example.com", password="old")
    r = client.post("/users/me/change-password", headers=headers, json={"old_password": "old", "new_password": "new"})
    assert r.status_code == 204
    r2 = client.post("/auth/login", json={"email": "s2@example.com", "password": "new"})
    assert r2.status_code == 200

def test_list_users_teacher_only(client, auth_headers):
    s_headers = auth_headers(role=Roles.student, email="s3@example.com", password="x")
    r = client.get("/users", headers=s_headers)
    assert r.status_code == 403

    t_headers = auth_headers(role=Roles.teacher, email="t3@example.com", password="x")
    r2 = client.get("/users", headers=t_headers)
    assert r2.status_code == 200
