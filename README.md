# DispatchOne

DispatchOne is an intelligent logistics dispatch platform for operations teams, finance teams, and drivers. It combines a FastAPI backend, a Vue 3 management console, and a Flutter driver application.

## Features

- Dispatch-pool management, task removal, rescheduling, and pickup-time ordering.
- Excel/CSV order import with validation and optional AMap geocoding.
- Customer, address, packaging-category, and per-ton commission rules.
- Driver pickup and delivery workflows, including partial pickup and proof-of-delivery records.
- Finance ledgers, monthly commission summaries, reports, audit logs, and RBAC endpoints.
- Vue workstation views for dispatch, management, finance, administration, and driver operations.

## Repository structure

```text
backend/       FastAPI API, SQLAlchemy models, services, and Docker setup
frontend/      Vue 3 + Vite + Pinia management console
driver_app/    Flutter driver application
assets/        Shared compiled web assets and logos
paidan/        Product prototypes and functional design references
scratch/       Verification and development scripts
```

## Local development

### 1. Start the backend

Python 3.11+ is recommended.

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --host 127.0.0.1 --port 8001 --reload
```

The backend attempts to use PostgreSQL when `DATABASE_URL` is configured. If PostgreSQL is unavailable, it falls back to a local SQLite database for development.

### 2. Start the Vue frontend

```powershell
cd frontend
npm install
npm run dev
```

Open [http://127.0.0.1:5173](http://127.0.0.1:5173). Vite proxies `/api` and `/assets` to the backend on port `8001`.

Port `8001` also serves the packaged frontend and API routes when the backend is run from this repository, so it can be used as a single-port preview endpoint.

### 3. Build the frontend

```powershell
cd frontend
npm run build
npm run preview
```

## API documentation

With the backend running:

- Swagger UI: [http://127.0.0.1:8001/docs](http://127.0.0.1:8001/docs)
- ReDoc: [http://127.0.0.1:8001/redoc](http://127.0.0.1:8001/redoc)
- Health check: [http://127.0.0.1:8001/api/v1/health](http://127.0.0.1:8001/api/v1/health)

Important API groups include:

- `/api/v1/auth` — authentication and user sessions
- `/api/v1/dispatch-pool` — dispatch queue operations
- `/api/v1/orders` — order capture, import, and templates
- `/api/v1/commission` — commission rules and settlement ledgers
- `/api/v1/driver` — driver pickup, delivery, and earnings workflows
- `/api/v1/reports` — operational and finance reports

## Configuration

Copy the example environment file and provide values for the integrations you use:

```powershell
Copy-Item .env.example .env
```

Available settings include:

- `DATABASE_URL` — PostgreSQL or SQLite connection string.
- `AMAP_KEY` — backend AMap key for geocoding and route planning.
- `VITE_AMAP_JS_KEY` — frontend AMap JavaScript/static-map key.
- `SHUNXIN_WEBHOOK_SECRET` — optional inbound webhook signing secret.

Do not commit real API keys, database passwords, webhook secrets, or uploaded files. Use strong, environment-specific credentials for production deployments.

## Docker

The backend includes a PostgreSQL + FastAPI compose setup:

```powershell
cd backend
docker compose up -d --build
```

Review and replace the example database credentials and API keys in `backend/docker-compose.yml` before using it outside local development.

## Flutter driver app

```powershell
cd driver_app
flutter pub get
flutter run
```

The driver app supports the configured Flutter targets under `android/`, `ios/`, `web/`, `linux/`, `macos/`, and `windows/`.

## Sharing a local preview

For a temporary public preview, expose the single backend port after starting the backend:

```powershell
ngrok http 8001
```

Treat the generated URL as public. Stop the tunnel when sharing is finished and use authentication before exposing non-demo data.

## License

This project is distributed under the Apache License 2.0. See [LICENSE](LICENSE).
