# Polymarket Edge Scanner

A research and monitoring platform for comparing Polymarket prices with resolution rules, official evidence, clarifications, and public wallet activity.

## Run locally

With Docker Desktop or Docker Engine and Compose running, use:

```sh
cp .env.example .env
docker compose up --build -d
```

Open [the dashboard](http://localhost:3000). The Overview checks the API every 15 seconds. The backend also exposes [its health endpoint](http://localhost:8000/health). Set `WEB_PORT`, `API_PORT`, or `LOG_LEVEL` in `.env` to override the defaults. Run `docker compose down` to stop both services.

## Development

For the API, create an environment in `backend` and run:

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest -q
.venv/bin/uvicorn app.main:app --reload --no-access-log
```

For the dashboard, use Node.js 22 or later in `frontend`:

```sh
npm ci
npm run dev
```

The Next.js server connects to `http://127.0.0.1:8000` by default. Set `API_BASE_URL` in the frontend process environment for a different API address. Run `npm run lint`, `npm run typecheck`, and `npm run build` to verify the frontend.

The foundation includes navigation and service health. Market ingestion begins in Phase 3. See [project status](PROJECT_STATUS.md) for milestones.
