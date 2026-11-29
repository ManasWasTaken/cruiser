"""
Startup step of the backend container (docker-compose.yml), run once before uvicorn:
  1. demo guard: DEMO_MODE=true with an external database -> exit 1 and touch nothing
  2. database.init_db(): creates the tables (idempotent; the repo has no migrations)
  3. DEMO_MODE=true: seeds the demo account and the sample trips (idempotent)
  4. prints which API keys are not set (names only, never a value)
Usage (from backend/): python -m scripts.docker_start
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import demo  # noqa: E402


def _wait_for_database(attempts: int = 30) -> None:
    from sqlalchemy import text
    import database
    for i in range(attempts):
        try:
            with database.engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            return
        except Exception as err:  # noqa: BLE001
            print(f"[START] waiting for the database ({type(err).__name__}), try {i + 1}/{attempts}", flush=True)
            time.sleep(2)
    raise SystemExit("[START] the database never answered")


def main() -> int:
    cleared = demo.clear_placeholder_values()
    if cleared:
        print(f"[KEYS] placeholder values ignored (not set): {', '.join(cleared)}", flush=True)
    try:
        demo.check_guard()
    except demo.DemoGuardError as err:
        print(f"[DEMO] {err}", flush=True)
        return 1
    _wait_for_database()
    import database
    database.init_db()
    if demo.demo_mode():
        with database.SessionLocal() as db:
            result = demo.seed(db)
        print(f"[DEMO] demo account {result['user']} ({result['email']}); sample trips added: "
              f"{', '.join(result['trips_added']) or 'none (already there)'}", flush=True)
    else:
        print("[DEMO] DEMO_MODE is off: normal login screen", flush=True)
    print(demo.key_status_line(), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
