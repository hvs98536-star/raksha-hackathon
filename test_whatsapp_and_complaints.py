from tests.conftest import signup_and_login


def test_whatsapp_webhook_high_risk(client):
    payload = {
        "from_number": "+919000011111",
        "message_text": "This is Customs department, digital arrest warrant issued, transfer fee now, do not tell family",
        "language": "en",
    }
    r = client.post("/api/whatsapp/webhook", json=payload)
    assert r.status_code == 200
    body = r.json()
    assert body["risk_band"] in ("medium", "high")
    assert "reply_text" in body


def test_generate_complaint_pdf(client):
    headers = signup_and_login(client, "+919000022222")
    r = client.post(
        "/api/incidents/score",
        json={"channel": "app", "text": "This is CBI digital arrest, transfer money now, do not hang up"},
        headers=headers,
    )
    incident_id = r.json()["incident_id"]

    r2 = client.post(f"/api/complaints/{incident_id}/generate", headers=headers)
    assert r2.status_code == 200
    body = r2.json()
    assert body["reference_number"].startswith("NCRP-PILOT-")
    assert body["pdf_path"]
