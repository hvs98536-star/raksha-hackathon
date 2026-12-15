import os
import sys
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ["DATABASE_URL"] = "sqlite:///./test_raksha.db"
os.environ["EVIDENCE_DIR"] = "./test_evidence_store"

from app.main import app  # noqa: E402
from app.database import Base, engine  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def setup_database():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)
    if os.path.exists("./test_raksha.db"):
        os.remove("./test_raksha.db")


@pytest.fixture
def client():
    return TestClient(app)


def signup_and_login(client, phone="+919000000001", role="citizen"):
    r = client.post("/api/auth/request-otp", json={"phone_number": phone, "role": role})
    otp = r.json()["demo_otp"]
    r2 = client.post("/api/auth/verify-otp", json={"phone_number": phone, "otp_code": otp})
    token = r2.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
