import io
from PIL import Image
from tests.conftest import signup_and_login


def _fake_note_image_bytes():
    img = Image.new("RGB", (200, 100), color=(120, 130, 140))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    buf.seek(0)
    return buf


def test_note_scan_returns_verdict(client):
    headers = signup_and_login(client, "+919777777777")
    img_buf = _fake_note_image_bytes()
    r = client.post(
        "/api/notescan/scan",
        headers=headers,
        files={"file": ("note.jpg", img_buf, "image/jpeg")},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["verdict"] in ("genuine", "suspected_fake")
    assert 0.0 <= body["authenticity_confidence"] <= 1.0


def test_graph_requires_police_role(client):
    headers = signup_and_login(client, "+919888888888", role="citizen")
    r = client.get("/api/graph", headers=headers)
    assert r.status_code == 403


def test_graph_accessible_to_police(client):
    headers = signup_and_login(client, "+919899999999", role="police")
    r = client.get("/api/graph", headers=headers)
    assert r.status_code == 200
    assert "nodes" in r.json()


def test_add_fraud_link_and_query(client):
    headers = signup_and_login(client, "+919899999998", role="police")
    payload = {
        "entity_a_type": "phone",
        "entity_a_value": "+911119990001",
        "entity_b_type": "upi_id",
        "entity_b_value": "test@upi",
        "relationship_type": "linked_transfer",
    }
    r = client.post("/api/graph/link", json=payload, headers=headers)
    assert r.status_code == 200

    r2 = client.get("/api/graph", headers=headers)
    assert r2.status_code == 200
    assert len(r2.json()["edges"]) >= 1
