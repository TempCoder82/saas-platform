# SaaS Platform

A multi-tenant SaaS backend written in Python. This repository is structured to demonstrate real-world patterns used in production services, and is used as a test fixture for AI code review tooling.

---

## Architecture

```
saas-platform/
├── config/          # Settings loaded strictly from environment variables
├── utils/           # Shared utilities: logging, security, validation
├── db/
│   ├── connection.py      # Thread-local SQLite connection + transaction context manager
│   ├── models/            # Dataclass models with from_row() / to_safe_dict()
│   └── queries/           # Parameterised SQL query functions
├── api/
│   ├── auth/
│   │   ├── middleware.py  # require_auth() + require_role() — called by every route
│   │   ├── login.py
│   │   └── register.py
│   ├── users/             # User management routes
│   └── billing/           # Subscription + Stripe webhook routes
├── services/              # Business logic layer
├── jobs/                  # Background job runners (safe — each item wrapped in try/except)
├── tests/
└── main.py                # Route dispatch table
```

---

## Security invariants (main branch)

| Rule | Location |
|------|----------|
| All secrets from env vars | `config/settings.py` |
| All SQL uses `?` placeholders | `db/queries/` |
| Every protected route calls `require_auth(headers)` first | `api/*/routes.py` |
| Background jobs isolate per-item errors | `jobs/` |
| Only admins can invite users | `services/permission_service.py` → `can_invite_users()` |

---

## Setup

```bash
# Install dependencies
pip install -e ".[dev]"

# Set required environment variables
export DATABASE_URL=./dev.db
export JWT_SECRET=change-me-in-production
export SMTP_HOST=localhost
export SMTP_USER=dev
export SMTP_PASSWORD=dev
export STRIPE_SECRET_KEY=sk_test_...
export STRIPE_WEBHOOK_SECRET=whsec_...

# Run tests
pytest

# Lint
ruff check .
```

---

## Environment variables

| Variable | Required | Default | Description |
|----------|----------|---------|-------------|
| `DATABASE_URL` | yes | — | SQLite file path or connection string |
| `JWT_SECRET` | yes | — | Secret key for signing JWTs |
| `JWT_ALGORITHM` | no | `HS256` | JWT algorithm |
| `JWT_EXPIRY_HOURS` | no | `24` | Token lifetime in hours |
| `SMTP_HOST` | yes | — | SMTP server hostname |
| `SMTP_PORT` | no | `587` | SMTP server port |
| `SMTP_USER` | yes | — | SMTP authentication username |
| `SMTP_PASSWORD` | yes | — | SMTP authentication password |
| `EMAIL_FROM` | no | `noreply@example.com` | Sender address |
| `STRIPE_SECRET_KEY` | yes | — | Stripe secret API key |
| `STRIPE_WEBHOOK_SECRET` | yes | — | Stripe webhook signing secret |
| `INVITATION_EXPIRY_HOURS` | no | `72` | Invite link lifetime in hours |

---

## Branches

| Branch | Description |
|--------|-------------|
| `main` | Clean, production-quality code |
| `feature/user-invitations` | Adds invitation feature — **contains deliberate bugs for review testing** |
