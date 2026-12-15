from tests.conftest import signup_and_login


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_otp_login_flow(client):
    r = client.post("/api/auth/request-otp", json={"phone_number": "+919876543210", "role": "citizen"})
    assert r.status_code == 200
    otp = r.json()["demo_otp"]

    r2 = client.post("/api/auth/verify-otp", json={"phone_number": "+919876543210", "otp_code": otp})
    assert r2.status_code == 200
    body = r2.json()
    assert body["role"] == "citizen"
    assert "access_token" in body


def test_invalid_otp_rejected(client):
    client.post("/api/auth/request-otp", json={"phone_number": "+919876500000", "role": "citizen"})
    r = client.post("/api/auth/verify-otp", json={"phone_number": "+919876500000", "otp_code": "000000"})
    assert r.status_code == 400


def test_me_requires_auth(client):
    r = client.get("/api/auth/me")
    assert r.status_code == 401


def test_me_returns_profile(client):
    headers = signup_and_login(client, "+919111111111")
    r = client.get("/api/auth/me", headers=headers)
    assert r.status_code == 200
    assert r.json()["role"] == "citizen"
