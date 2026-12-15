# Raksha Shield — Working MVP

Real-Time Digital Arrest & Fraud Prevention Companion, built from
`ET_Hackathon_Digital_Public_Safety_Blueprint.md`. This is a runnable
implementation of the blueprint's **Core** and **Differentiator** pillars
(Section 6), plus the **stretch** fraud-graph dashboard and note scanner.

## What's implemented

| Blueprint piece | Status | Where |
|---|---|---|
| Citizen Fraud Shield — live risk scoring for calls | ✅ working | `backend/app/routers/incidents.py`, `frontend/src/pages/citizen/LiveCallMonitor.jsx` |
| Scam-script NLP classifier | ✅ working (simulated, explainable) | `backend/app/ai/scam_classifier.py` |
| Risk scoring ensemble (NLP + caller reputation) | ✅ working | `backend/app/ai/risk_engine.py` |
| Regional-language advisory (12 languages) | ✅ working (EN/HI/TA seeded, easy to extend) | `backend/app/ai/risk_engine.py` |
| One-tap NCRP-style complaint + PDF | ✅ working | `backend/app/routers/complaints.py` |
| WhatsApp Bot Flow | ✅ working (mock Meta Cloud API) | `backend/app/routers/whatsapp.py` |
| Fraud Network Graph + ring detection | ✅ working (networkx + Louvain, in-process) | `backend/app/ai/graph_engine.py` |
| Counterfeit Note Scanner | ✅ working (simulated CV, real image-stat driven) | `backend/app/ai/note_cv.py` |
| Police Dashboard (charts, hotspots, cases) | ✅ working | `frontend/src/pages/police/*` |
| Family Shield settings | ✅ working (consent-gated, hashed contact) | `frontend/src/pages/citizen/FamilyShield.jsx` |
| Auth (phone OTP + JWT + RBAC) | ✅ working | `backend/app/auth.py`, `backend/app/routers/auth.py` |
| Evidence upload + tamper-evident hashing | ✅ working | `backend/app/routers/evidence.py` |
| Docker Compose | ✅ working | `docker-compose.yml` |
| Tests (pytest) | ✅ working | `backend/tests/` |

## Engineering decisions & substitutions (read this first)

The blueprint calls for infrastructure (real Flutter mobile build tooling,
a live Neo4j server, real WhatsApp Business/Twilio credentials, GPU-hosted
Whisper/LLM models) that isn't reachable in a clean-room build environment.
Per the blueprint's **own** guidance (Sections 8, 9, 15, 18) these are
explicitly meant to be mocked/simulated for a hackathon, so:

- **Flutter → responsive React web app.** The citizen app is built as a
  mobile-first responsive web app instead of a Flutter binary, so it can be
  demoed instantly in any browser (including on a phone) without an Android
  Studio / Xcode / Flutter SDK toolchain. All 8 wireframe screens from
  Section 12 are implemented 1:1.
- **Neo4j + GraphSAGE → networkx + Louvain**, run in-process by the backend.
  Section 8 explicitly names this "a credible, fast-to-build alternative."
  The API shape (`GET /api/graph`) is what a Neo4j-backed service would
  expose, so swapping in a real Neo4j driver later is a backend-only change.
- **WhatsApp Business API / Twilio / NCRP portal → mock endpoints**,
  exactly as Section 9 instructs ("simulate... clearly labeled as a pilot
  integration point for judges"). `POST /api/whatsapp/webhook` and the
  complaint generator return `mock_*_pilot_integration` status flags.
- **Whisper/DistilBERT/XGBoost/CNN models → lightweight simulated inference**
  with the *exact same API contract* a trained model would expose (explicit
  instruction in the task: "if models are unavailable, simulate realistic
  inference while keeping the API identical"). Every AI module in
  `backend/app/ai/` documents which real model it stands in for and how to
  swap it in later.
- **Postgres/Redis** are wired into `docker-compose.yml` under the
  `pilot-scale` profile (Section 15's own staging between "hackathon demo"
  and "pilot-scale"), but the backend defaults to zero-config SQLite so
  `docker compose up` (or running the backend directly) works with no extra
  setup.

None of this changes the architecture in Section 7 — every box in that
diagram has a corresponding, working service in this repo.

## Project structure

```
raksha-shield/
├── backend/                 FastAPI service
│   ├── app/
│   │   ├── main.py          App entrypoint, router registration
│   │   ├── config.py        Env-driven settings
│   │   ├── database.py      SQLAlchemy engine/session
│   │   ├── models.py        ORM models (matches Section 11 ER diagram)
│   │   ├── schemas.py       Pydantic request/response models
│   │   ├── auth.py          Phone-OTP + JWT + RBAC
│   │   ├── seed.py          Demo seed data
│   │   ├── ai/
│   │   │   ├── scam_classifier.py   NLP scam-script scoring
│   │   │   ├── risk_engine.py       Risk ensemble + advisories
│   │   │   ├── note_cv.py           Counterfeit note CV
│   │   │   └── graph_engine.py      Fraud graph + ring detection
│   │   └── routers/
│   │       ├── auth.py, incidents.py, evidence.py, notescan.py,
│   │       │   complaints.py, graph.py, dashboard.py, whatsapp.py
│   ├── tests/                pytest suite
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/                 React (Vite + Tailwind) web app
│   └── src/
│       ├── pages/citizen/    Home, LiveCallMonitor, RiskAlert,
│       │                     ReportGenerator, NoteScanner,
│       │                     FamilyShield, WhatsAppBot
│       ├── pages/police/     PoliceOverview, FraudGraph, CaseList
│       ├── components/       Navbar, RiskBadge, ProtectedRoute
│       ├── context/          AuthContext
│       └── api/client.js     Axios wrapper (JWT injection)
├── docker-compose.yml
└── README.md (this file)
```

## Running it

### Option A — Docker Compose (recommended)

```bash
git clone <this repo>
cd raksha-shield
docker compose up --build
```

- Backend: http://localhost:8000 (interactive docs at `/docs`)
- Frontend: http://localhost:5173

Then seed demo data (police account, citizen accounts, a fraud ring, sample
incidents) once the backend container is up:

```bash
docker compose exec backend python -m app.seed
```

To also run Postgres + Redis for a closer-to-pilot-scale setup:
```bash
docker compose --profile pilot-scale up --build
```
(then set `DATABASE_URL=postgresql://raksha:raksha@postgres:5432/raksha_shield`
in the backend service environment).

### Option B — Run locally without Docker

**Backend**
```bash
cd backend
python3 -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
python -m app.seed          # optional but recommended for a populated demo
uvicorn app.main:app --reload --port 8000
```

**Frontend** (separate terminal)
```bash
cd frontend
npm install
cp .env.example .env
npm run dev
```
Visit http://localhost:5173.

### Demo login

No real SMS gateway is wired up — `POST /api/auth/request-otp` returns the
OTP directly in the response (`demo_otp` field) and the login screen displays
it inline, so you can sign in with any phone number.

After seeding, these accounts already have data attached:
- Citizen: `+919000000001` (Hindi-preferred, has sample incidents)
- Police: `+919000000099` (role = police, sees the dashboard/graph)

## Running tests

```bash
cd backend
pip install -r requirements.txt
pytest -v
```

Covers: OTP/JWT auth flow, role-based access control, live risk scoring
(high/medium/low band correctness), incident authorization boundaries, note
scanner output contract, fraud graph read/write + role gating, WhatsApp bot
webhook, and end-to-end complaint PDF generation.

## Key API endpoints

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/auth/request-otp` | Send (demo) OTP |
| POST | `/api/auth/verify-otp` | Verify OTP → JWT |
| POST | `/api/incidents/score` | Score a transcript chunk (core live-call flow) |
| GET | `/api/incidents` | List my incidents |
| POST | `/api/evidence/upload` | Attach evidence (hash-signed) |
| POST | `/api/notescan/scan` | Counterfeit note check |
| POST | `/api/complaints/{incident_id}/generate` | One-tap NCRP-style complaint + PDF |
| GET | `/api/graph` | Fraud graph (police-only) |
| POST | `/api/graph/link` | Add manual entity link (police-only) |
| GET | `/api/dashboard/stats` | Dashboard charts data (police-only) |
| POST | `/api/whatsapp/webhook` | Mock WhatsApp bot conversation |

Full interactive spec: http://localhost:8000/docs once the backend is running.

## Security & privacy notes (Section 17 compliance)

- Phone numbers, UPI IDs, and device IDs are SHA-256 hashed before storage —
  raw identifiers are never persisted (`app/auth.py::hash_identifier`).
- Evidence files are hashed at capture time for tamper-evident chain of
  custody (`app/routers/evidence.py`).
- The fraud graph is only reachable by `police`/`admin` roles
  (`require_role` dependency).
- Family Shield listening requires an explicit consent checkbox before the
  contact is saved (`FamilyShield.jsx`).

## Known limitations of this build

- The classifiers are transparent rule/heuristic engines standing in for
  trained models (documented in each `app/ai/*.py` file) — accuracy numbers
  quoted in a real pitch deck should come from actually training on the
  datasets listed in Section 9, not this demo.
- Live on-device audio capture isn't implemented (no native mobile shell);
  the Live Call Monitor screen accepts typed/pasted transcript chunks that
  hit the identical scoring endpoint a real streaming-ASR pipeline would.
- WhatsApp/NCRP integrations are mocked per the blueprint's own instructions.
