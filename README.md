# F5 Log Manager

A full-stack web application for querying, filtering, and exporting logs from the F5 Distributed Cloud API.

---

## Architecture Overview

```
f5-log-manager/
├── backend/                    # FastAPI application
│   ├── app/
│   │   ├── config/             # Settings, DB connection, logging
│   │   ├── models/             # SQLAlchemy ORM models
│   │   ├── schemas/            # Pydantic request/response schemas
│   │   ├── repositories/       # DB access layer (repository pattern)
│   │   ├── services/           # Business logic (F5 client, auth, logs)
│   │   ├── routers/            # FastAPI route handlers
│   │   └── utils/              # Auth helpers, dependency injection
│   ├── alembic/                # DB migration scripts
│   └── scripts/                # Seed, utilities
├── frontend/                   # React + TypeScript
│   └── src/
│       ├── components/         # UI components by feature
│       ├── services/           # Axios API clients
│       ├── store/              # Zustand global state
│       └── types/              # TypeScript type definitions
└── docker-compose.yml
```

---

## Stack

| Layer       | Technology                              |
|-------------|------------------------------------------|
| Backend     | Python 3.12, FastAPI, SQLAlchemy (async) |
| Database    | PostgreSQL 16                            |
| Migrations  | Alembic                                  |
| Frontend    | React 18, TypeScript, Ant Design 5       |
| State       | TanStack Query + Zustand                 |
| Auth        | JWT (HS256), ready for Azure AD          |
| Export      | pandas + openpyxl                        |
| Search      | Elasticsearch 8.x                        |

---

## Quick Start

### 1. Prerequisites

- Python 3.12+
- Node.js 20+
- PostgreSQL 16
- (Optional) Docker + Docker Compose

### 2. Backend Setup

```bash
cd backend

# Create virtualenv
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env .env.local
# Edit .env.local with your real values

# Run migrations
alembic upgrade head

# Seed admin user
python scripts/seed.py

# Start API server
uvicorn app.main:app --reload --port 8000
```

API docs: http://localhost:8000/api/docs

### 3. Frontend Setup

```bash
cd frontend
npm install
cp .env .env.local
# Set VITE_API_BASE_URL=http://localhost:8000/api/v1
npm run dev
```

App: http://localhost:3000

### 4. Docker (all services)

```bash
docker-compose up -d
# With Elasticsearch:
docker-compose --profile elastic up -d
```

---

## API Endpoints

### Authentication
| Method | Endpoint                  | Description          |
|--------|---------------------------|----------------------|
| POST   | /api/v1/auth/login        | Login → JWT tokens   |
| POST   | /api/v1/auth/register     | Register user        |
| GET    | /api/v1/auth/me           | Current user info    |
| POST   | /api/v1/auth/logout       | Logout               |

### Tenants
| Method | Endpoint                                              | Description              |
|--------|-------------------------------------------------------|--------------------------|
| GET    | /api/v1/tenants                                       | List tenants             |
| POST   | /api/v1/tenants                                       | Create tenant (admin)    |
| PATCH  | /api/v1/tenants/{id}                                  | Update tenant (admin)    |
| DELETE | /api/v1/tenants/{id}                                  | Delete tenant (admin)    |
| GET    | /api/v1/tenants/{id}/namespaces                       | F5 namespaces            |
| GET    | /api/v1/tenants/{id}/namespaces/{ns}/load-balancers   | F5 load balancers        |

### Logs
| Method | Endpoint                          | Description                    |
|--------|-----------------------------------|--------------------------------|
| POST   | /api/v1/logs/query                | Query logs with filters        |
| POST   | /api/v1/logs/export/excel         | Download logs as Excel         |
| POST   | /api/v1/logs/send/elasticsearch   | Bulk index logs to ES          |

---

## Database Schema

### users
| Column           | Type      | Notes                        |
|------------------|-----------|------------------------------|
| id               | UUID PK   |                              |
| username         | VARCHAR   | unique                       |
| email            | VARCHAR   | unique                       |
| hashed_password  | VARCHAR   |                              |
| full_name        | VARCHAR   | nullable                     |
| is_active        | BOOLEAN   | default true                 |
| is_superuser     | BOOLEAN   | default false                |
| azure_ad_oid     | VARCHAR   | for future Azure AD          |
| created_at       | DATETIME  |                              |
| updated_at       | DATETIME  |                              |

### tenants
| Column       | Type      | Notes                         |
|--------------|-----------|-------------------------------|
| id           | UUID PK   |                               |
| name         | VARCHAR   | unique                        |
| api_token    | TEXT      | never exposed in API response |
| description  | TEXT      | nullable                      |
| f5_base_url  | VARCHAR   | override global base URL      |
| status       | ENUM      | active / inactive / error     |
| created_at   | DATETIME  |                               |
| updated_at   | DATETIME  |                               |

### audit_logs
| Column     | Type     | Notes                 |
|------------|----------|-----------------------|
| id         | UUID PK  |                       |
| user_id    | UUID FK  | → users               |
| tenant_id  | UUID FK  | → tenants (nullable)  |
| action     | VARCHAR  | e.g. "LOG_QUERY"      |
| resource   | VARCHAR  |                       |
| details    | TEXT     | JSON string           |
| ip_address | VARCHAR  |                       |
| status     | VARCHAR  | success / error       |
| created_at | DATETIME |                       |

---

## Feature Notes

### F5 API Integration
- Connection is scoped per-tenant using `F5ApiClient`
- Supports access logs, audit logs, and security events
- Auto-retry with exponential backoff (3 attempts)
- Configurable per-tenant `f5_base_url`

### Excel Export
- Generates styled `.xlsx` with frozen header row
- Blue header, auto-sized columns
- Up to 5,000 rows per export

### Elasticsearch
- Bulk indexing using the official ES Python client
- Index naming: `{prefix}-{log_type}-{YYYY.MM.DD}`
- Strips null fields before indexing

### Future: Azure AD Integration
- `User.azure_ad_oid` field already in schema
- `.env` has `AZURE_AD_*` placeholders
- Swap `AuthService.login()` for MSAL token validation

---

## Alembic Commands

```bash
# Create new migration
alembic revision --autogenerate -m "your_description"

# Apply migrations
alembic upgrade head

# Rollback one step
alembic downgrade -1

# Show current state
alembic current
```

---

## Security Checklist (Before Production)

- [ ] Replace `JWT_SECRET_KEY` with a random 64-char string
- [ ] Replace `SECRET_KEY` with a random 64-char string
- [ ] Change default PostgreSQL password
- [ ] Change default admin password after first login
- [ ] Set `DEBUG=false`
- [ ] Set `F5_API_VERIFY_SSL=true`
- [ ] Set `ELASTICSEARCH_VERIFY_CERTS=true`
- [ ] Restrict `ALLOWED_ORIGINS` to your actual frontend domain
- [ ] Enable HTTPS with a reverse proxy (nginx/traefik)
- [ ] Protect `/api/v1/auth/register` or remove it after initial setup
