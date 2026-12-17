# Polymarket Edge Scanner

A research and monitoring platform for comparing Polymarket prices with resolution rules, official evidence, clarifications, and public wallet activity.

## Run locally

With Docker Desktop or Docker Engine and Compose running, use:

```sh
cp -n .env.example .env
# Set POSTGRES_PASSWORD in .env to a unique local password before starting.
docker compose up --build -d
```

Open [the dashboard](http://localhost:3000). The Overview checks the API every 15 seconds. The backend also exposes [its health endpoint](http://localhost:8000/health). Set `WEB_PORT`, `API_PORT`, or `LOG_LEVEL` in `.env` to override the defaults. Run `docker compose down` to stop the services.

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

## Database

Compose runs PostgreSQL 16 on its internal network and stores data in the scanner_data volume. API startup applies Alembic revisions before serving requests. Check the deployment with `docker compose exec api alembic current` and `docker compose exec api alembic check`. For an external development database set `DATABASE_URL` to a SQLAlchemy `postgresql+psycopg://` URL, or configure the standard libpq PG environment variables.

To exercise migrations against an empty disposable database, set DATABASE_URL to that database and run the following from backend. The downgrade removes application tables from the selected database.

```sh
.venv/bin/alembic upgrade head
.venv/bin/alembic check
.venv/bin/alembic downgrade base
.venv/bin/alembic upgrade head
RUN_SCHEMA_TESTS=1 .venv/bin/python -m pytest -q
```

## Scanner

The scanner imports a page of active events every five minutes. Configure SCAN_INTERVAL_SECONDS and SCAN_BATCH_SIZE in .env. A manual import can run with `docker compose exec api python -m app.sync --offset 0 --limit 10`. Markets can be searched by question, filtered by status, and sorted by deadline or question. Each market detail fetches the selected outcome's order book and seven-day price history. Watchlists are stored in the current browser.

Market records and order books use the official [events](https://docs.polymarket.com/api-reference/events/list-events) and [order book](https://docs.polymarket.com/api-reference/market-data/get-order-book) endpoints. Historical prices use the [Data API v2 price-history endpoint](https://docs.polymarket.com/api-reference/markets/get-a-tokens-price-history).

## Research workspace

Overview ranks collected active markets by their latest recorded lifetime volume and lists the earliest upcoming UTC deadlines. Open a market to review its rules, order book, and seven-day history.

Rule Analyzer accepts manual scenario findings. To enable optional extraction, set LLM_BASE_URL to a trusted chat-completions API base, LLM_MODEL to its model name, and LLM_API_KEY if required. Extraction sends the selected original rules to that provider on request and caches the validated draft per rule version. Review uncertain clauses manually. Manual Discord clarification entry accepts message permalinks, publication timestamps, and collected market IDs. Each new market-message link creates an in-app alert.

## Wallet Tracker

Look up a public wallet address or an exact profile name on the Wallet Tracker page. Open and closed position tables use Polymarket's reported costs, entry fees and estimated P&L. The transaction view shows buys, sells, splits, merges and redemptions as reported by the activity feed. Page totals cover only the displayed positions. Event P&L sums distinct outcome positions across both open and closed views of the selected event. The report marks partial coverage if a pagination budget is reached or conflicting versions of a position appear. Historical transfers with unknown basis can affect the provider's P&L estimates.

Watch activity enables periodic checks from the enrollment time, using the scanner's configured interval. Detected activity appears on the Alerts page. Watch state is shared by this local deployment. The tracker uses public read-only data and requires no wallet connection.

## External evidence

Open Evidence to record a source URL and relevant excerpt against one or more collected market IDs. Each market association has its own review status. Edited excerpts create separate historical records. Publication time may be unknown. The tracker always records detection time.

For automated monitoring, set EVIDENCE_FEEDS_JSON in .env to a JSON array of RSS or Atom feeds. Each entry takes a url and keywords_by_market, for example `[{"url":"https://example.org/news.xml","keywords_by_market":{"123":["company name","ticker"]}}]`. Replace the example URL and market ID with an actual feed and collected market. The worker polls at SCAN_INTERVAL_SECONDS, uses feed validators when available and stores keyword matches as unreviewed evidence. Review classifications on the Evidence page. Manual source links are stored as citations. Only feeds explicitly configured by the operator are fetched.
