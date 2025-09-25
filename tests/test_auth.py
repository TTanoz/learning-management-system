from app.models.user import Roles

def test_register_and_login_flow(client):
    payload = {
        "email": "t1@example.com",
        "full_name": "Teacher One",
        "role": "teacher",
        "password": "passw0rd",
    }
    r = client.post("/auth/register", json=payload)
    assert r.status_code == 201, r.text
    user = r.json()
    assert user["email"] == payload["email"]

    r2 = client.post("/auth/login", json={"email": payload["email"], "password": payload["password"]})
    assert r2.status_code == 200, r2.text
    token = r2.json()["access_token"]
    assert token

def test_login_invalid_password(client, make_user):
    make_user(email="x@example.com", password="right", role=Roles.teacher)
    r = client.post("/auth/login", json={"email": "x@example.com", "password": "wrong"})
    assert r.status_code == 401
