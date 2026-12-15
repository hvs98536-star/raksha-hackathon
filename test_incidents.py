from tests.conftest import signup_and_login


def test_high_risk_transcript_flagged(client):
    headers = signup_and_login(client, "+919222222222")
    payload = {
        "channel": "app",
        "text": "This is CBI, you are under digital arrest, do not hang up or tell your family, "
                "transfer the fee immediately via UPI or a non-bailable warrant will be issued.",
        "caller_number": "+911230000001",
    }
    r = client.post("/api/incidents/score", json=payload, headers=headers)
    assert r.status_code == 200
    body = r.json()
    assert body["risk"]["risk_band"] == "high"
    assert body["risk"]["final_risk_score"] > 0.5
    assert len(body["risk"]["matched_signals"]) >= 3


def test_low_risk_transcript_not_flagged(client):
    headers = signup_and_login(client, "+919333333333")
    payload = {"channel": "app", "text": "Hi, confirming our lunch plan for tomorrow at noon."}
    r = client.post("/api/incidents/score", json=payload, headers=headers)
    assert r.status_code == 200
    assert r.json()["risk"]["risk_band"] == "low"


def test_list_incidents(client):
    headers = signup_and_login(client, "+919444444444")
    client.post("/api/incidents/score", json={"channel": "app", "text": "hello there"}, headers=headers)
    r = client.get("/api/incidents", headers=headers)
    assert r.status_code == 200
    assert len(r.json()) >= 1


def test_cannot_view_others_incident(client):
    headers_a = signup_and_login(client, "+919555555555")
    headers_b = signup_and_login(client, "+919666666666")
    r = client.post("/api/incidents/score", json={"channel": "app", "text": "test"}, headers=headers_a)
    incident_id = r.json()["incident_id"]

    r2 = client.get(f"/api/incidents/{incident_id}", headers=headers_b)
    assert r2.status_code == 403
