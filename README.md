# Fleet & Delivery Management Platform

A scalable backend platform built with **FastAPI**, **PostgreSQL**, **Redis**, **Celery**, and **WebSockets** for managing delivery operations, fleet, drivers, and real-time tracking.

---

## Table of Contents
- [Architecture Overview](#architecture-overview)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Quick Start (Docker)](#quick-start-docker)
- [Local Development (VS Code)](#local-development-vs-code)
- [API Documentation](#api-documentation)
- [WebSocket Usage](#websocket-usage)
- [Roles & Permissions](#roles--permissions)
- [Running Tests](#running-tests)
- [Database Migrations](#database-migrations)
- [Environment Variables](#environment-variables)

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                     CLIENT (HTTP / WS)                       │
└──────────────┬──────────────────────────────┬───────────────┘
               │ REST API                      │ WebSocket
               ▼                              ▼
┌─────────────────────────┐    ┌──────────────────────────────┐
│      FastAPI App         │    │  WebSocket /ws/tracking/{id} │
│  (uvicorn, async)        │    │  (real-time driver location) │
└────────┬────────────────┘    └──────────────────────────────┘
         │
   ┌─────┼──────────────────────────┐
   │     │                          │
   ▼     ▼                          ▼
┌──────┐ ┌──────────────┐  ┌──────────────────┐
│ JWT  │ │  PostgreSQL   │  │      Redis        │
│ Auth │ │  (SQLAlchemy) │  │ - Driver locations│
└──────┘ └──────────────┘  │ - Status cache    │
                            │ - Analytics cache │
                            └──────────────────┘
                                     │
                              ┌──────▼──────┐
                              │   Celery     │
                              │  Workers     │
                              │ - Notifications│
                              │ - Analytics  │
                              └─────────────┘
```

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Framework | FastAPI 0.111 |
| Language | Python 3.11 |
| Database | PostgreSQL 15 |
| ORM | SQLAlchemy 2.0 (async) |
| Migrations | Alembic |
| Cache | Redis 7 |
| Task Queue | Celery 5 |
| Auth | JWT (python-jose) + bcrypt |
| Real-Time | WebSockets |
| Containers | Docker + Docker Compose |
| Testing | Pytest + pytest-asyncio |
| Docs | Swagger / ReDoc (built-in) |

---

## Project Structure

```
fleet-platform/
├── app/
│   ├── api/
│   │   └── v1/
│   │       ├── endpoints/
│   │       │   ├── auth.py         # POST /auth/register, /login, /refresh
│   │       │   ├── drivers.py      # CRUD /drivers
│   │       │   ├── vehicles.py     # CRUD /vehicles
│   │       │   ├── deliveries.py   # CRUD /deliveries + assign/cancel
│   │       │   ├── tracking.py     # POST /tracking/location, WS /ws/tracking/{id}
│   │       │   └── analytics.py    # GET /analytics/dashboard|drivers|deliveries
│   │       └── router.py
│   ├── core/
│   │   ├── config.py               # Pydantic settings
│   │   └── security.py             # JWT, password hashing, role guards
│   ├── db/
│   │   ├── session.py              # Async SQLAlchemy engine + Base
│   │   └── redis.py                # Redis client + cache helpers
│   ├── models/                     # SQLAlchemy ORM models
│   │   ├── user.py
│   │   ├── vehicle.py
│   │   ├── driver.py
│   │   ├── delivery.py
│   │   └── tracking.py
│   ├── schemas/                    # Pydantic request/response schemas
│   ├── services/                   # Business logic layer
│   ├── tasks/                      # Celery tasks
│   │   ├── celery_app.py
│   │   ├── notification_tasks.py
│   │   └── analytics_tasks.py
│   ├── utils/
│   │   ├── geo.py                  # Haversine distance, geo-fencing
│   │   └── websocket_manager.py    # WS connection manager
│   └── main.py                     # FastAPI app entry point
├── alembic/                        # Database migrations
├── tests/
│   ├── conftest.py
│   ├── test_auth.py
│   ├── test_vehicles.py
│   └── test_deliveries.py
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
├── alembic.ini
├── pytest.ini
└── .env
```

---

## Quick Start (Docker)

### Prerequisites
- Docker Desktop installed and running
- Git

### Steps

```bash
# 1. Clone the repo
git clone <your-repo-url>
cd fleet-platform

# 2. Copy env file (already provided, edit if needed)
cp .env .env.local   # optional

# 3. Start all services
docker-compose up --build

# 4. API is live at:
#    http://localhost:8000
#    http://localhost:8000/docs   ← Swagger UI
#    http://localhost:8000/redoc  ← ReDoc
```

Docker starts: PostgreSQL, Redis, FastAPI API, Celery Worker, Celery Beat scheduler.

---

## Local Development (VS Code)

### Step 1 — Prerequisites

Install:
- Python 3.11 → https://www.python.org/downloads/
- PostgreSQL 15 → https://www.postgresql.org/download/
- Redis → https://redis.io/docs/install/ (or use Docker just for DB/Redis)

### Step 2 — Clone & Setup Virtual Environment

```bash
git clone <your-repo-url>
cd fleet-platform

# Create virtual environment
python -m venv venv

# Activate (Windows)
venv\Scripts\activate

# Activate (Mac/Linux)
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### Step 3 — Configure Environment

Edit `.env` file:

```env
DATABASE_URL=postgresql+asyncpg://fleetuser:fleetpass@localhost:5432/fleetdb
SYNC_DATABASE_URL=postgresql://fleetuser:fleetpass@localhost:5432/fleetdb
REDIS_URL=redis://localhost:6379/0
CELERY_BROKER_URL=redis://localhost:6379/1
CELERY_RESULT_BACKEND=redis://localhost:6379/2
SECRET_KEY=change-this-to-a-random-64-char-string
```

### Step 4 — Create PostgreSQL Database

```bash
# Connect to PostgreSQL
psql -U postgres

# Run these SQL commands:
CREATE USER fleetuser WITH PASSWORD 'fleetpass';
CREATE DATABASE fleetdb OWNER fleetuser;
GRANT ALL PRIVILEGES ON DATABASE fleetdb TO fleetuser;
\q
```

### Step 5 — Run the App

Option A — Let FastAPI auto-create tables on startup (simplest):
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Option B — Use Alembic migrations (recommended for production):
```bash
alembic revision --autogenerate -m "initial schema"
alembic upgrade head
uvicorn app.main:app --reload
```

### Step 6 — Run Celery Worker (separate terminal)

```bash
# Activate venv first
source venv/bin/activate   # or venv\Scripts\activate on Windows

celery -A app.tasks.celery_app worker --loglevel=info -Q default,notifications,analytics
```

### Step 7 — Run Celery Beat (separate terminal, optional)

```bash
celery -A app.tasks.celery_app beat --loglevel=info
```

### Step 8 — Open in Browser

- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc
- **Health check:** http://localhost:8000/health

---

## API Documentation

All endpoints are under `/api/v1/`.

### Authentication

| Method | Endpoint | Description | Auth |
|--------|----------|-------------|------|
| POST | `/auth/register` | Register user | Public |
| POST | `/auth/login` | Login, get tokens | Public |
| POST | `/auth/refresh` | Refresh access token | Public |
| GET | `/auth/me` | Get current user | Any role |

### Drivers

| Method | Endpoint | Description | Role |
|--------|----------|-------------|------|
| POST | `/drivers` | Create driver | Admin |
| GET | `/drivers` | List all drivers | Admin, Dispatcher |
| GET | `/drivers/{id}` | Get driver | Admin, Dispatcher |
| PUT | `/drivers/{id}` | Update driver | Admin |
| POST | `/drivers/{id}/suspend` | Suspend driver | Admin |
| DELETE | `/drivers/{id}` | Delete driver | Admin |

### Vehicles

| Method | Endpoint | Description | Role |
|--------|----------|-------------|------|
| POST | `/vehicles` | Add vehicle | Admin |
| GET | `/vehicles` | List vehicles | Admin, Dispatcher |
| GET | `/vehicles/{id}` | Get vehicle | Admin, Dispatcher |
| PUT | `/vehicles/{id}` | Update vehicle | Admin |
| DELETE | `/vehicles/{id}` | Remove vehicle | Admin |

### Deliveries

| Method | Endpoint | Description | Role |
|--------|----------|-------------|------|
| POST | `/deliveries` | Create delivery | Admin, Dispatcher |
| GET | `/deliveries` | List (filtered) | All roles |
| GET | `/deliveries/{id}` | Get delivery | All roles |
| PUT | `/deliveries/{id}` | Update delivery | All roles |
| POST | `/deliveries/{id}/assign` | Assign driver+vehicle | Admin, Dispatcher |
| POST | `/deliveries/{id}/cancel` | Cancel delivery | Admin, Dispatcher |
| DELETE | `/deliveries/{id}` | Delete record | Admin |

### Tracking

| Method | Endpoint | Description | Role |
|--------|----------|-------------|------|
| POST | `/tracking/location` | Driver posts location | Driver |
| GET | `/tracking/{delivery_id}` | Get tracking info | All roles |
| WS | `/tracking/ws/tracking/{id}?token=JWT` | Live WebSocket | All roles |

### Analytics

| Method | Endpoint | Description | Role |
|--------|----------|-------------|------|
| GET | `/analytics/dashboard` | Overall stats | Admin, Dispatcher |
| GET | `/analytics/drivers` | Driver performance | Admin, Dispatcher |
| GET | `/analytics/deliveries` | Delivery breakdown | Admin, Dispatcher |

---

## WebSocket Usage

### Connect

```javascript
const token = "your_jwt_access_token";
const deliveryId = 1;
const ws = new WebSocket(`ws://localhost:8000/api/v1/tracking/ws/tracking/${deliveryId}?token=${token}`);
```

### Driver sends location

```javascript
ws.send(JSON.stringify({
  latitude: 19.0760,
  longitude: 72.8777,
  speed: 45.5,
  heading: 180.0
}));
```

### Dispatcher receives updates

```json
{
  "type": "location_update",
  "delivery_id": 1,
  "driver_id": 2,
  "latitude": 19.0760,
  "longitude": 72.8777,
  "speed": 45.5,
  "heading": 180.0,
  "status": "in_transit",
  "geo_event": null,
  "timestamp": "2024-01-15T10:30:00Z"
}
```

### Geo-fencing events

When driver reaches pickup or destination within 100m, `geo_event` will be:
- `"at_pickup"` — driver is at pickup location
- `"at_destination"` — driver is at delivery destination

---

## Roles & Permissions

| Feature | Admin | Dispatcher | Driver |
|---------|-------|------------|--------|
| Manage Drivers | ✅ | ❌ | ❌ |
| Manage Vehicles | ✅ | ❌ | ❌ |
| Create Deliveries | ✅ | ✅ | ❌ |
| Assign Deliveries | ✅ | ✅ | ❌ |
| View All Deliveries | ✅ | ✅ | Own only |
| Update Delivery Status | ✅ | ✅ | ✅ |
| Share Live Location | ❌ | ❌ | ✅ |
| Track Deliveries | ✅ | ✅ | ✅ |
| View Analytics | ✅ | ✅ | ❌ |
| Suspend Drivers | ✅ | ❌ | ❌ |

---

## Running Tests

```bash
# Install test extras
pip install aiosqlite

# Run all tests
pytest

# Run with verbose output
pytest -v

# Run specific test file
pytest tests/test_auth.py -v
pytest tests/test_deliveries.py -v

# Run with coverage
pip install pytest-cov
pytest --cov=app --cov-report=html
```

Tests use an **in-memory SQLite** database — no PostgreSQL needed for testing.

---

## Database Migrations

```bash
# Generate migration from model changes
alembic revision --autogenerate -m "description of change"

# Apply migrations
alembic upgrade head

# Rollback one step
alembic downgrade -1

# View migration history
alembic history
```

---

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | Async PostgreSQL URL | `postgresql+asyncpg://...` |
| `SYNC_DATABASE_URL` | Sync URL for Alembic | `postgresql://...` |
| `REDIS_URL` | Redis connection | `redis://localhost:6379/0` |
| `CELERY_BROKER_URL` | Celery broker | `redis://localhost:6379/1` |
| `CELERY_RESULT_BACKEND` | Celery results | `redis://localhost:6379/2` |
| `SECRET_KEY` | JWT signing key | **Change this!** |
| `ALGORITHM` | JWT algorithm | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Access token TTL | `30` |
| `REFRESH_TOKEN_EXPIRE_DAYS` | Refresh token TTL | `7` |
| `DEBUG` | Enable SQL logging | `false` |

---

## Sample API Workflow

```bash
BASE=http://localhost:8000/api/v1

# 1. Register admin
curl -X POST $BASE/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@fleet.com","full_name":"Admin","password":"admin123","role":"admin"}'

# 2. Login
TOKEN=$(curl -s -X POST $BASE/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@fleet.com","password":"admin123"}' | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

# 3. Add vehicle
curl -X POST $BASE/vehicles \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"vehicle_number":"MH01AB1234","vehicle_type":"van","capacity":500,"fuel_type":"diesel"}'

# 4. Create driver
curl -X POST $BASE/drivers \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"driver_name":"Raj Kumar","license_number":"MH0120230001","phone_number":"+91-9876543210","email":"raj@fleet.com","password":"driver123","vehicle_id":1}'

# 5. Create delivery
curl -X POST $BASE/deliveries \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"customer_name":"Alice","pickup_address":"Warehouse A","delivery_address":"Customer B","package_weight":3.5}'

# 6. Assign delivery
curl -X POST $BASE/deliveries/1/assign \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"driver_id":1,"vehicle_id":1}'

# 7. View dashboard
curl $BASE/analytics/dashboard -H "Authorization: Bearer $TOKEN"
```

---

## VS Code Recommended Extensions

Install these for the best experience:
- **Python** (ms-python.python)
- **Pylance** (ms-python.vscode-pylance)
- **REST Client** (humao.rest-client) — test APIs from `.http` files
- **Thunder Client** — built-in Postman alternative
- **SQLTools** — view PostgreSQL tables directly

---

## License

MIT
