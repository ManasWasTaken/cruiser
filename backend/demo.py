"""
Demo mode for `docker compose up` (see docker-compose.yml and README.md).

DEMO_MODE=true (the compose default):
  - on startup, scripts/docker_start.py calls seed(): one demo account (DEMO_USER_EMAIL / DEMO_USER_PASSWORD,
    default test@gmail.com / test123, bcrypt-hashed like any account, onboarding done) and three READY sample
    trips. The trips and their plans are MADE-UP sample data, written here by hand (no AI call, no key needed),
    and every title says "(sample)". Running seed() again changes nothing.
  - POST /api/auth/demo-login (main.py) opens a session for that account, so the app skips the login screen.
    The route is only registered when DEMO_MODE=true. The password never reaches the frontend bundle.
Guard: demo mode refuses to run unless DATABASE_URL points at the compose Postgres (or a local one), so a
public demo account can never be created in an external / production database.
DEMO_MODE unset or false: nothing here runs, and login and registration work as usual.
"""
from __future__ import annotations

import json
import os
import re
import uuid
from datetime import date, datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

# Hosts that count as "the compose / local database". Anything else is external.
LOCAL_DB_HOSTS = {"postgres", "db", "localhost", "127.0.0.1", "::1"}
SAMPLE_PROVIDER = "SAMPLE"


PLACEHOLDER = re.compile(r"^your_[a-z_]*here$")


def clear_placeholder_values() -> list:
    """`cp .env.example .env` without editing it leaves values like "your_key_here". Treat them as NOT SET (so the
    app says "key not set" instead of sending a fake key to OpenAI / Google). Returns the names cleared."""
    cleared = [name for name, value in os.environ.items() if PLACEHOLDER.match((value or "").strip())]
    for name in cleared:
        os.environ.pop(name, None)
    return sorted(cleared)


class DemoGuardError(RuntimeError):
    """DEMO_MODE=true while DATABASE_URL points at an external database."""


def _flag(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


def demo_mode() -> bool:
    return _flag("DEMO_MODE")


def demo_email() -> str:
    return (os.getenv("DEMO_USER_EMAIL") or "test@gmail.com").strip().lower()


def demo_password() -> str:
    return os.getenv("DEMO_USER_PASSWORD") or "test123"


def database_host(url: Optional[str]) -> str:
    try:
        return (urlparse(url or "").hostname or "").lower()
    except ValueError:
        return ""


def check_guard(database_url: Optional[str] = None) -> None:
    """Raises DemoGuardError when demo mode is on and the database is external. Never connects to anything."""
    if not demo_mode():
        return
    url = database_url if database_url is not None else (os.getenv("DATABASE_URL") or "")
    if url.startswith("sqlite"):
        return
    if not url:
        # database.py builds the URL from DB_HOST when DATABASE_URL is unset
        host = (os.getenv("DB_HOST") or "localhost").lower()
    else:
        host = database_host(url)
    if host in LOCAL_DB_HOSTS:
        return
    raise DemoGuardError(
        f"DEMO_MODE=true refused: the database host '{host or 'unknown'}' is not the compose/local Postgres. "
        "Demo mode only runs on the database that docker compose starts. Set DEMO_MODE=false to use this database.")


def demo_active() -> bool:
    """Demo mode is on AND allowed for this database."""
    if not demo_mode():
        return False
    try:
        check_guard()
    except DemoGuardError:
        return False
    return True


# ------------------------------------------------------------------ which keys are set (names only, never values)
# feature -> env variables; the feature works when ANY of them is set.
FEATURE_KEYS: Dict[str, tuple] = {
    "ai": ("OPENAI_API_KEY", "GROQ_API_KEY", "GEMINI_API_KEY"),   # new itineraries, chat
    "voice_stt": ("OPENAI_API_KEY",),                               # the mic: speech-to-text + the voice agent
    "voice_tts": ("SARVAM_API_KEY",),                               # the spoken reply
    "maps_server": ("GOOGLE_MAPS_SERVER_KEY", "GOOGLE_MAPS_API_KEY", "GOOGLE_MAP_DEMO_KEY"),  # search, routes
    "maps_browser": ("GOOGLE_MAPS_BROWSER_KEY",),                   # the map itself
    "email": ("SMTP_USER",),                                        # booking emails
}


def _any_set(names: tuple) -> bool:
    return any((os.getenv(n) or "").strip() for n in names)


def feature_status() -> Dict[str, bool]:
    status = {feature: _any_set(names) for feature, names in FEATURE_KEYS.items()}
    status["email"] = status["email"] and _flag("BOOKING_NOTIFY_ENABLED")
    return status


def ai_key_set() -> bool:
    return _any_set(FEATURE_KEYS["ai"])


def key_status_line() -> str:
    missing = [names[0] for names in FEATURE_KEYS.values() if not _any_set(names)]
    missing = sorted(set(missing))
    if not missing:
        return "[KEYS] all keys set"
    return "[KEYS] not set: " + ", ".join(missing) + " -> those features show 'key not set' (add them to .env)"


# ------------------------------------------------------------------ the sample trips (made-up)
def _act(time_slot: str, title: str, description: str, kind: str, place: str,
         lat: Optional[float], lng: Optional[float], cost: Optional[int]) -> Dict[str, Any]:
    return {"time": time_slot, "title": title, "description": description, "type": kind,
            "place": place, "lat": lat, "lng": lng, "cost": cost}


SAMPLE_TRIPS: List[Dict[str, Any]] = [
    {
        "key": "hackathon",
        "title": "Bengaluru hackathon (sample)",
        "starts_in_days": 6,
        "destination": {"name": "Bengaluru", "region": "Karnataka", "country": "India",
                        "latitude": 12.9716, "longitude": 77.5946},
        "purpose_type": "event",
        "purpose_text": "Hackathon",
        "base_area": {"id": None, "name": "Electronic City", "city": "Bengaluru", "region": "Karnataka",
                      "latitude": 12.8452, "longitude": 77.6602},
        "adults": 2, "budget": 24000, "styles": ["tech", "food"],
        "days": [
            ("Arrive and check in", "Reach Electronic City, settle in, short walk around.", [
                _act("11:00 AM", "Check in near Electronic City Phase 1", "Sample stay close to the venue.",
                     "TRANSIT", "Electronic City Phase 1", 12.8456, 77.6603, 3200),
                _act("01:30 PM", "Lunch: South Indian thali", "Sample meal stop near the tech park.",
                     "DINING", "Electronic City", 12.8440, 77.6630, 250),
                _act("05:00 PM", "Team kickoff and idea board", "Plan the build with your team.",
                     "SIGHTSEEING", "Electronic City Phase 1", 12.8460, 77.6610, 0),
            ]),
            ("Hack day", "The 24-hour build at the venue.", [
                _act("09:00 AM", "Hackathon opening and build sprint", "Sample event slot at the venue.",
                     "SIGHTSEEING", "Electronic City Phase 1", 12.8460, 77.6610, 0),
                _act("01:00 PM", "Lunch at the venue", "Sample break.", "DINING",
                     "Electronic City Phase 1", 12.8460, 77.6610, 0),
                _act("08:00 PM", "Dinner: dosa and filter coffee", "Sample late meal near the venue.",
                     "DINING", "Electronic City Phase 2", 12.8390, 77.6770, 200),
            ]),
            ("Demo day and a short city visit", "Present, then see a bit of Bengaluru.", [
                _act("10:00 AM", "Final demo to the judges", "Sample event slot.", "SIGHTSEEING",
                     "Electronic City Phase 1", 12.8460, 77.6610, 0),
                _act("03:00 PM", "Lalbagh Botanical Garden", "Sample sightseeing stop.", "SIGHTSEEING",
                     "Lalbagh Botanical Garden", 12.9507, 77.5848, 30),
                _act("06:30 PM", "Dinner at a Basavanagudi eatery", "Sample meal stop.", "DINING",
                     "Basavanagudi", 12.9416, 77.5736, 400),
            ]),
        ],
    },
    {
        "key": "pilgrimage",
        "title": "Vaishno Devi yatra (sample)",
        "starts_in_days": 20,
        "destination": {"name": "Katra", "region": "Jammu and Kashmir", "country": "India",
                        "latitude": 32.9916, "longitude": 74.9319},
        "purpose_type": "pilgrimage",
        "purpose_text": None,
        "base_area": None,
        "adults": 3, "budget": 36000, "styles": ["spiritual"],
        "days": [
            ("Reach Katra", "Arrive, collect the yatra slip, rest early.", [
                _act("12:00 PM", "Check in at Katra", "Sample stay near the main market.", "TRANSIT",
                     "Katra", 32.9916, 74.9319, 2500),
                _act("04:00 PM", "Yatra registration", "Sample step: register before the climb.",
                     "SIGHTSEEING", "Katra", 32.9895, 74.9330, 0),
                _act("07:30 PM", "Simple vegetarian dinner", "Sample meal stop.", "DINING",
                     "Katra", 32.9910, 74.9315, 300),
            ]),
            ("The climb to the Bhawan", "Start early; the trek takes most of the day.", [
                _act("05:00 AM", "Start the trek from Banganga", "Sample start point of the walk.",
                     "SIGHTSEEING", "Banganga", 33.0010, 74.9420, 0),
                _act("10:00 AM", "Rest stop at Ardhkuwari", "Sample halfway break.", "RELAXATION",
                     "Ardhkuwari", 33.0230, 74.9500, 100),
                _act("03:00 PM", "Darshan at the Bhawan", "Sample darshan slot.", "SIGHTSEEING",
                     "Vaishno Devi Bhawan", 33.0300, 74.9490, 0),
            ]),
            ("Bhairon temple and return", "Visit Bhairon temple, come down, rest.", [
                _act("07:00 AM", "Bhairon temple", "Sample visit above the Bhawan.", "SIGHTSEEING",
                     "Bhairon Temple", 33.0330, 74.9530, 0),
                _act("12:00 PM", "Walk back down to Katra", "Sample return walk.", "TRANSIT",
                     "Katra", 32.9916, 74.9319, 0),
                _act("07:00 PM", "Dinner and rest", "Sample meal stop.", "DINING", "Katra", 32.9910, 74.9315, 300),
            ]),
        ],
    },
    {
        "key": "leisure",
        "title": "Udaipur long weekend (sample)",
        "starts_in_days": 35,
        "destination": {"name": "Udaipur", "region": "Rajasthan", "country": "India",
                        "latitude": 24.5854, "longitude": 73.7125},
        "purpose_type": "leisure",
        "purpose_text": None,
        "base_area": None,
        "adults": 2, "budget": 40000, "styles": ["culture", "relaxed"],
        "days": [
            ("Lakes and the old city", "Settle in near Lake Pichola.", [
                _act("12:00 PM", "Check in near Lake Pichola", "Sample lakeside stay.", "TRANSIT",
                     "Lake Pichola", 24.5720, 73.6790, 4500),
                _act("04:00 PM", "City Palace", "Sample sightseeing stop.", "SIGHTSEEING",
                     "City Palace, Udaipur", 24.5764, 73.6835, 300),
                _act("06:30 PM", "Sunset boat ride on Lake Pichola", "Sample evening plan.", "RELAXATION",
                     "Lake Pichola", 24.5720, 73.6790, 900),
            ]),
            ("Gardens and a hilltop view", "A slower day.", [
                _act("10:00 AM", "Saheliyon ki Bari", "Sample garden visit.", "SIGHTSEEING",
                     "Saheliyon ki Bari", 24.6030, 73.6862, 50),
                _act("01:00 PM", "Rajasthani thali lunch", "Sample meal stop.", "DINING",
                     "Udaipur old city", 24.5790, 73.6860, 500),
                _act("05:00 PM", "Sajjangarh (Monsoon Palace) at sunset", "Sample viewpoint.", "SIGHTSEEING",
                     "Sajjangarh Palace", 24.5938, 73.6390, 150),
            ]),
        ],
    },
]


def _day_date(start: date, index: int) -> str:
    return (start + timedelta(days=index)).isoformat()


def _add_sample_trip(db, user_id: str, spec: Dict[str, Any], today: date) -> str:
    from models_itinerary import ItineraryActivityModel, ItineraryDayModel, ItineraryModel
    from models_trip import TripModel

    now = datetime.now(timezone.utc).isoformat()
    start = today + timedelta(days=spec["starts_in_days"])
    total_days = len(spec["days"])
    adults = spec["adults"]
    travelers = [{"id": f"tr_{i + 1}", "name": "Demo" if i == 0 else f"Adult {i + 1}", "type": "ADULT",
                  "avatarUrl": None} for i in range(adults)]
    trip_id = f"trip_sample_{spec['key']}_{uuid.uuid4().hex[:6]}"
    activity_count = sum(len(d[2]) for d in spec["days"])
    db.add(TripModel(
        id=trip_id, user_id=user_id, client_request_id=f"demo-seed-{spec['key']}",
        title=spec["title"], status="PLANNING", itinerary_status="READY",
        start_date=start.isoformat(), end_date=_day_date(start, total_days - 1), total_days=total_days,
        destination_json=json.dumps(spec["destination"]),
        cover_media_json=json.dumps({"url": "", "alt": spec["destination"]["name"], "provider": "none"}),
        travelers_json=json.dumps(travelers),
        preferences_snapshot_json=json.dumps({"snapshotVersion": 1, "travelStyles": spec["styles"],
                                              "budgetLevel": "MODERATE", "sample": True}),
        budget_json=json.dumps({"level": "MODERATE", "targetAmount": spec["budget"], "currency": "INR"}),
        progress_json=json.dumps({"totalDays": total_days, "currentDay": 1, "completedActivitiesCount": 0,
                                  "totalActivitiesCount": activity_count}),
        purpose_type=spec["purpose_type"], purpose_text=spec["purpose_text"],
        base_area_json=json.dumps(spec["base_area"]) if spec["base_area"] else None,
        created_at=now, updated_at=now,
    ))
    db.flush()
    itinerary_id = f"itin_{uuid.uuid4().hex[:12]}"
    db.add(ItineraryModel(id=itinerary_id, trip_id=trip_id, version=1, status="READY",
                          provider_name=SAMPLE_PROVIDER, created_at=now, updated_at=now))
    db.flush()
    for index, (title, summary, activities) in enumerate(spec["days"]):
        day_id = f"day_{uuid.uuid4().hex[:10]}"
        db.add(ItineraryDayModel(id=day_id, itinerary_id=itinerary_id, day_number=index + 1,
                                 date=_day_date(start, index), title=title, summary=summary))
        db.flush()
        for a in activities:
            db.add(ItineraryActivityModel(
                id=f"act_{uuid.uuid4().hex[:10]}", day_id=day_id, time_slot=a["time"], title=a["title"],
                description=a["description"], activity_type=a["type"], location_name=a["place"],
                latitude=a["lat"], longitude=a["lng"], estimated_cost_inr=a["cost"],
                booking_required=False, is_confirmed=False))
    return trip_id


def seed(db, today: Optional[date] = None) -> Dict[str, Any]:
    """Creates the demo account and any missing sample trip. Idempotent. Returns what it did."""
    import auth
    from models_db import AuthUserModel, UserPreferencesModel, UserProfileModel
    from models_trip import TripModel

    check_guard()
    today = today or date.today()
    email = demo_email()
    now = datetime.now(timezone.utc).isoformat()
    user = db.query(AuthUserModel).filter(AuthUserModel.email == email).first()
    created_user = user is None
    if user is None:
        user_id = f"usr_demo_{uuid.uuid4().hex[:8]}"
        user = AuthUserModel(id=user_id, provider="EMAIL", provider_user_id=email, email=email,
                             password_hash=auth.hash_password(demo_password()), phone=None,
                             email_verified=True, phone_verified=True, status="ACTIVE",
                             created_at=now, last_login_at=now)
        db.add(user)
        db.add(UserProfileModel(user_id=user_id, first_name="Demo", last_name="User", avatar_url=None,
                                preferred_language="en", preferred_currency="INR", timezone="Asia/Kolkata",
                                onboarding_status="COMPLETED", onboarding_step="DONE",
                                created_at=now, updated_at=now))
        db.add(UserPreferencesModel(user_id=user_id, travel_styles_json=json.dumps(["culture", "food"]),
                                    transport_preferences_json=json.dumps([]),
                                    dietary_preferences_json=json.dumps([]),
                                    food_interests_json=json.dumps([]), activity_interests_json=json.dumps([]),
                                    budget_level="MODERATE", created_at=now, updated_at=now))
        db.flush()

    added = []
    for spec in SAMPLE_TRIPS:
        marker = f"demo-seed-{spec['key']}"
        exists = db.query(TripModel).filter(TripModel.user_id == user.id,
                                            TripModel.client_request_id == marker).first()
        if exists is None:
            _add_sample_trip(db, user.id, spec, today)
            added.append(spec["key"])
    db.commit()
    return {"user": "created" if created_user else "exists", "trips_added": added, "email": email}


def demo_user_id(db) -> Optional[str]:
    from models_db import AuthUserModel
    user = db.query(AuthUserModel).filter(AuthUserModel.email == demo_email()).first()
    return user.id if user else None
