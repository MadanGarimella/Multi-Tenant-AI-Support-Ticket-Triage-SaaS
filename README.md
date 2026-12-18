# TriageFlow — Multi-Tenant AI Support & Ticket Triage SaaS

TriageFlow is a production-ready, multi-tenant customer support and AI ticket triage platform built with **FastAPI**, **PostgreSQL**, **Redis**, **Google Gemini**, and **React 18 + Tailwind CSS**.

---

## Key Features

- **Strict Multi-Tenancy:** Every database query is scoped to the authenticated user's `tenant_id` via Clean Architecture repositories.
- **Role-Based Access Control (RBAC):**
  - **Customer:** Create tickets and view/comment on their own tickets.
  - **Support Agent:** View all tenant tickets, update status/priority, post internal notes, and trigger/use AI draft replies.
  - **Admin:** Full access plus Redis-cached tenant analytics dashboard and user/role management.
- **Async AI Triage (Gemini API):** Automatically classifies ticket `priority` (`LOW`, `MEDIUM`, `HIGH`, `URGENT`), `category` (`Billing`, `Technical`, `Account`, `Feature Request`), `ai_summary`, and `ai_suggested_reply` using structured JSON output, with a graceful heuristic fallback if `GEMINI_API_KEY` is not set.
- **On-Demand AI Drafts:** Agents and Admins can regenerate contextual replies from the full conversation thread (`POST /api/v1/tickets/{id}/ai-draft`).
- **Redis Caching & Rate Limiting:**
  - `GET /api/v1/analytics/summary` cached per tenant for 60 seconds (auto-invalidated on ticket create/update).
  - Sliding-window rate limiter on auth and AI endpoints.

---

## Tech Stack

- **Backend:** Python 3.12, FastAPI (Async), Pydantic V2, SQLAlchemy 2.0 (Async), Alembic, PostgreSQL 16, Redis 7, `google-genai`, JWT + bcrypt, `pytest` + `httpx`.
- **Frontend:** React 18 (Vite), Tailwind CSS, React Router, Axios, Lucide React.
- **DevOps:** Docker, Docker Compose, Nginx, GitHub Actions CI/CD, AWS EC2 deployment guide.

---

## Project Structure

```text
├── backend/
│   ├── alembic/              # Database migrations
│   ├── app/
│   │   ├── api/v1/           # FastAPI routers & RBAC dependencies
│   │   ├── core/             # Config, security, DB, Redis, rate limiter
│   │   ├── models/           # SQLAlchemy 2.0 ORM models
│   │   ├── repositories/     # Tenant-scoped data access layer
│   │   ├── schemas/          # Pydantic V2 schemas
│   │   ├── services/         # Auth, AI triage, ticket, analytics services
│   │   ├── main.py           # FastAPI entrypoint
│   │   └── seed.py           # Idempotent demo data seeder
│   ├── tests/                # Async pytest integration suite
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── api/              # Axios client with JWT refresh interceptor
│   │   ├── components/       # Layout, status/priority badges
│   │   ├── context/          # AuthContext
│   │   └── pages/            # Login, Signup, TicketBoard, TicketDetail, Analytics
│   ├── nginx.conf
│   └── Dockerfile
├── .github/workflows/ci-cd.yml
├── docker-compose.yml
└── DEPLOY_AWS.md
```

---

## Quick Start (Docker Compose)

```bash
cp backend/.env.example .env
# Edit .env and set SECRET_KEY and GEMINI_API_KEY
docker compose up -d --build
```

- **React UI:** http://localhost
- **Swagger API Docs:** http://localhost/docs

---

## Demo Credentials (`Acme Corp`)

| Role     | Email              | Password      |
| -------- | ------------------ | ------------- |
| Admin    | `admin@acme.io`    | `Admin123!`   |
| Agent    | `agent@acme.io`    | `Agent123!`   |
| Customer | `customer@acme.io` | `Customer123!`|

---

## Running Tests

```bash
cd backend
pytest -v
```

---

## AWS Deployment

See [DEPLOY_AWS.md](./DEPLOY_AWS.md) for step-by-step instructions to deploy on an AWS EC2 Ubuntu instance with Docker Compose and Nginx.
