# Cruiser

Cruiser is a voice-first AI travel companion for India. Tap the mic and say where you want to go; it asks what it
needs (dates, travellers, budget, why you are going), plans a day-by-day itinerary, and helps along the way with
places, routes and booking requests. Everything you can say, you can also tap.

## Quick start

You need Docker (Docker Desktop on Windows/macOS, or Docker Engine with the compose plugin on Linux).

```sh
git clone https://github.com/ManasWasTaken/cruiser.git
cd cruiser
docker compose up
```

Open **http://localhost:8080**. The app opens straight into a demo account (no login screen) with three sample
trips. The first start builds the images and takes a few minutes.

No `.env` file and no API keys are needed to start. Stop with `Ctrl+C`, or `docker compose down`.

## What works without keys

| Feature | Without keys | Key that turns it on |
|---|---|---|
| App, demo login, trip list | Works | none |
| Sample trips (Bengaluru hackathon near Electronic City, Vaishno Devi yatra, Udaipur weekend) and their day-by-day itineraries | Works | none |
| Mark activities done, budget and expenses, saved places | Works | none |
| Booking request (train/flight/hotel): fill in names and phone, saved in the database | Works; says "email abhi configure nahi hai" | `SMTP_*` + `BOOKING_NOTIFY_ENABLED=true` |
| Sign up a new account | Works (per-IP limits) | none |
| Mic (voice input and the voice assistant) | "OpenAI key not set" | `OPENAI_API_KEY` |
| Spoken voice reply | Reply shown as text, "Sarvam key not set" | `SARVAM_API_KEY` |
| Planning a new trip | "OpenAI key not set" | `OPENAI_API_KEY` (Groq / Gemini as backup) |
| Travel chat | Not available | `OPENAI_API_KEY` (Gemini as backup) |
| The map | "Map key not set" | `GOOGLE_MAPS_BROWSER_KEY` |
| Place search, place details, routes | "Map key not set" | `GOOGLE_MAPS_SERVER_KEY` |
| Weather | Works (Open-Meteo, no key) | none |

## Adding keys

```sh
cp .env.example .env        # Windows: copy .env.example .env
# edit .env and fill in the keys you have
docker compose up -d        # restarts the backend and worker with the new keys
```

Only `.env` holds keys. It is gitignored; never commit it and never put keys in `docker-compose.yml`.
Values left as `your_key_here` count as "not set".
The Google Maps browser key is sent to the browser at runtime; restrict it by HTTP referrer in Google Cloud.

## How it runs

`docker compose up` starts six services on a private network. Only the proxy is published on the host.

| Service | What it does | Port |
|---|---|---|
| `proxy` | nginx: `/` to the frontend, `/api` and `/ws` (WebSockets, voice) to the backend | **8080** on the host (`PUBLIC_PORT`) |
| `frontend` | the production build of the React app, served by nginx | inside only |
| `backend` | FastAPI, one instance; creates the tables and seeds the demo on start | **8000**, inside only |
| `worker` | background itinerary generation (same image as the backend) | none |
| `postgres` | a fresh database | inside only |
| `redis` | queue, pub/sub, cache, rate limits | inside only |

Settings with defaults (port, demo mode, limits) are listed in `.env.example`. Useful ones:

- `DEMO_MODE=false` shows the normal login and sign-up screens. Demo mode only runs on the compose database.
- `PUBLIC_PORT=9090` if port 8080 is taken.
- `BOOKING_NOTIFY_ENABLED` is `false` by default; in demo mode a booking email never goes to the real partner.

## Voice needs https or localhost

Browsers only give a web page the microphone on `https://` or on `http://localhost`. Open the app as
`http://localhost:8080` on the same machine. From another device, put it behind https (for example a tunnel or a
TLS proxy) and add that address to `ALLOWED_ORIGINS` (and set `TRUSTED_PROXY_HOPS=2`).

## Third-party services

- **OpenAI**: speech-to-text, the voice assistant, itineraries, the travel chat.
- **Sarvam**: text-to-speech for the spoken reply.
- **Google Places / Maps**: the map, place search, place details, routes.
- **Groq**: backup for itinerary generation.
- **Gemini**: backup for the travel chat and the cost guard.
- **Open-Meteo**: weather forecasts (no key).
- **PostgreSQL**: the database (runs in Docker).
- **Redis**: queue, cache and rate limits (runs in Docker).

## Local development (without Docker)

The backend always runs on port 8000.

```sh
# backend (needs Postgres and Redis running; copy backend/.env.example to backend/.env)
cd backend
python -m venv .venv
.venv/Scripts/activate            # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --host 0.0.0.0 --port 8000
python worker.py                  # second terminal: itinerary generation

# frontend (second terminal)
cd frontend
npm install
npm run dev                       # http://localhost:5173, calls the backend on :8000
```

Checks: `npm run build` and `npm test` in `frontend/`; backend tests are plain scripts in `backend/tests/`
(for example `python -m tests.test_step0` from `backend/`).
