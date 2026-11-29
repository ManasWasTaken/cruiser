"""
Demo mode and "key not set" checks (docker compose setup) against a throwaway SQLite DB + local Redis. No real AI,
Google or email call is made: every API key is removed.
Run from backend/: python -m tests.test_demo_mode
"""
import os
import sys
import tempfile
from pathlib import Path

import dotenv

dotenv.load_dotenv = lambda *a, **k: None
os.environ["DATABASE_URL"] = "postgresql://x:y@127.0.0.1:1/none"
os.environ["DEMO_MODE"] = "true"
os.environ["BOOKING_NOTIFY_ENABLED"] = "false"
for k in ("OPENAI_API_KEY", "GEMINI_API_KEY", "GROQ_API_KEY", "GOOGLE_API_KEY", "SARVAM_API_KEY", "SMTP_USER",
          "GOOGLE_MAPS_SERVER_KEY", "GOOGLE_MAPS_API_KEY", "GOOGLE_MAP_DEMO_KEY", "GOOGLE_MAPS_BROWSER_KEY",
          "AI_PROVIDER"):
    os.environ.pop(k, None)
# a copied, unedited .env.example: placeholder values must count as not set
os.environ["SARVAM_API_KEY"] = "your_key_here"

BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))
os.chdir(BACKEND_DIR)
SCRATCH = tempfile.mkdtemp(prefix="cruiser_demo_test_")

from datetime import date  # noqa: E402

from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

import database  # noqa: E402

database.engine = create_engine(f"sqlite:///{os.path.join(SCRATCH, 'app.db')}",
                                connect_args={"check_same_thread": False})
database.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=database.engine)

import main  # noqa: E402  (clears placeholder values first)
from fastapi.testclient import TestClient  # noqa: E402
from redis_client import redis_conn  # noqa: E402

import demo  # noqa: E402
import booking_mail  # noqa: E402
import cost_guard  # noqa: E402
import places  # noqa: E402
import trip_lifecycle  # noqa: E402
from models_itinerary import ItineraryActivityModel, ItineraryDayModel, ItineraryModel  # noqa: E402
from models_trip import TripModel  # noqa: E402

main.SessionLocal = database.SessionLocal
database.Base.metadata.create_all(bind=database.engine)
for key in redis_conn.scan_iter("rl:*"):
    redis_conn.delete(key)

results = []


def check(name, cond, detail=""):
    results.append((name, bool(cond)))
    print(("PASS " if cond else "FAIL ") + name + (f"  [{detail}]" if not cond and detail else ""))


# ---------------------------------------------------------------- placeholders and the guard
check("an unedited .env.example value counts as not set", "SARVAM_API_KEY" not in os.environ)
check("guard: compose host 'postgres' is allowed", demo.check_guard("postgresql://u:p@postgres:5432/db") is None)
check("guard: localhost is allowed", demo.check_guard("postgresql://u:p@localhost:5432/db") is None)
try:
    demo.check_guard("postgresql://u:p@external-db.example.com/db")
    check("guard: an external host is refused", False)
except demo.DemoGuardError:
    check("guard: an external host is refused", True)
os.environ["DEMO_MODE"] = "false"
check("guard: off when DEMO_MODE=false", demo.check_guard("postgresql://u:p@external-db.example.com/db") is None)
os.environ["DEMO_MODE"] = "true"

# ---------------------------------------------------------------- the seed
with database.SessionLocal() as db:
    first = demo.seed(db, today=date(2026, 12, 1))
with database.SessionLocal() as db:
    second = demo.seed(db, today=date(2026, 12, 1))
    uid = demo.demo_user_id(db)
    trips = db.query(TripModel).filter(TripModel.user_id == uid).all()
    titles = sorted(t.title for t in trips)
    ready = all(t.itinerary_status == "READY" for t in trips)
    acts = (db.query(ItineraryActivityModel).join(ItineraryDayModel).join(ItineraryModel)
            .filter(ItineraryModel.trip_id.in_([t.id for t in trips])).count())
    hack = next(t for t in trips if "hackathon" in t.title.lower())
check("seed: the demo user is created once", first["user"] == "created" and second["user"] == "exists")
check("seed: three sample trips, added once", len(trips) == 3 and second["trips_added"] == [], titles)
check("seed: every sample trip says (sample) and is READY", ready and all("(sample)" in t for t in titles))
check("seed: the itineraries have activities", acts >= 20, acts)
check("seed: hackathon based in Electronic City", "Electronic City" in (hack.base_area_json or ""))

# ---------------------------------------------------------------- routes
with TestClient(main.app) as client:
    cfg = client.get("/api/public-config").json()
    check("public-config: demo on, no keys", cfg["demoMode"] is True and not any(cfg["features"].values()), cfg)
    check("public-config: never a server key value", set(cfg) == {"demoMode", "registrationEnabled",
                                                                  "mapsBrowserKey", "features"})
    check("health: ok", client.get("/api/health").json() == {"status": "ok"})
    r = client.post("/api/auth/demo-login")
    body = r.json()
    check("demo-login: a session for the demo account", r.status_code == 200 and body["authUser"]["id"] == uid,
          r.text[:200])
    check("demo-login: the password is not in the response", demo.demo_password() not in r.text)
    token = body.get("token")
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"}).json()
    check("demo-login: /api/auth/me knows the user", me.get("authenticated") and me["authUser"]["id"] == uid)
    r = client.post("/api/auth/login", json={"provider": "EMAIL", "email": demo.demo_email(),
                                             "password": demo.demo_password()})
    check("normal login still works for the demo account", r.status_code == 200, r.text[:200])
    r = client.post("/api/auth/login", json={"provider": "EMAIL", "email": demo.demo_email(), "password": "nope"})
    check("normal login still refuses a wrong password", r.status_code == 400)

# ---------------------------------------------------------------- "key not set"
with database.SessionLocal() as db:
    import auth
    user, profile, prefs = auth.get_session_user(db, token)
    try:
        trip_lifecycle.create_trip_for_user(db, user, profile, prefs, {
            "destination": {"name": "Jaipur", "country": "India", "latitude": 26.91, "longitude": 75.79},
            "startDate": "2027-01-10", "endDate": "2027-01-11", "adultsCount": 1})
        check("new trip without an AI key: 'OpenAI key not set'", False)
    except trip_lifecycle.TripValidationError as err:
        check("new trip without an AI key: 'OpenAI key not set'", str(err).startswith("OpenAI key not set"), err)
try:
    places.search_places("Jaipur")
    check("place search without a server key: 'Map key not set'", False)
except places.MapSearchUnavailable as err:
    check("place search without a server key: 'Map key not set'", err.message.startswith("Map key not set"))
allowed, gate, reply = cost_guard.evaluate_cost_guards("Jaipur mein kya dekhein?")
check("chat without a key: refused (fail closed) with 'OpenAI key not set'",
      allowed is False and gate == "KEY_NOT_SET" and reply.startswith("OpenAI key not set"))
from voice import messages as vm  # noqa: E402
check("voice: KEY_NOT_SET says 'OpenAI key not set'", vm.ERROR_MESSAGES[vm.ErrorCode.KEY_NOT_SET].startswith("OpenAI key not set"))

# ---------------------------------------------------------------- email safety in demo mode
os.environ.update({"SMTP_USER": "sender@example.com", "SMTP_PASSWORD": "x", "PARTNER_EMAIL": "partner@example.com"})
try:
    booking_mail._settings()
    check("demo mode: never emails the partner (no DEMO_NOTIFY_EMAIL -> no email)", False)
except booking_mail.MailConfigMissing:
    check("demo mode: never emails the partner (no DEMO_NOTIFY_EMAIL -> no email)", True)
os.environ["DEMO_NOTIFY_EMAIL"] = "demo-inbox@example.com"
check("demo mode: only DEMO_NOTIFY_EMAIL", booking_mail._settings()["to"] == "demo-inbox@example.com")
for k in ("SMTP_USER", "SMTP_PASSWORD", "PARTNER_EMAIL", "DEMO_NOTIFY_EMAIL"):
    os.environ.pop(k, None)

for key in redis_conn.scan_iter("rl:*"):
    redis_conn.delete(key)
passed = sum(1 for _, ok in results if ok)
print(f"\n{passed}/{len(results)} passed")
sys.exit(0 if passed == len(results) else 1)
