# iBank — Banking Management System

An **educational** full-stack banking system (customers, accounts, deposits, withdrawals, transfers,
statements, invoices, reports, roles, audit logs) built around a **double-entry ledger**.

> ⚠️ Learning/portfolio project. **Not** production-ready and **not** for real money without independent
> security, financial, compliance and operational audits. The 10,000-concurrent-user target is a *design goal*,
> not a measured result (see "Known limitations").

## Tech stack
- **Backend:** Python 3.12, FastAPI, PostgreSQL, SQLAlchemy 2.0, Alembic, Pydantic v2, JWT (PyJWT), bcrypt, Pytest, HTTPX, reportlab (PDF)
- **Frontend:** Next.js 14, React, TypeScript, Tailwind CSS
- **Infra:** Docker Compose, environment variables

## Architecture (Modular Monolith)
One FastAPI app + one PostgreSQL database. Code is split by responsibility:

```
Frontend page → Router (HTTP) → Schema (validate) → Service (business rules) → Model (table) → PostgreSQL
```

```
iBank/
├── backend/
│   ├── app/
│   │   ├── main.py              # starts the app, error handler, routers
│   │   ├── create_admin.py      # script: create first admin
│   │   ├── core/                # config, security (JWT/bcrypt), dependencies (roles), constants
│   │   ├── database/            # base.py (Base class), session.py (connection)
│   │   ├── models/              # tables: customer, account, transaction(ledger), user, employee, invoice, audit
│   │   ├── schemas/             # Pydantic request/response shapes
│   │   ├── routers/             # API endpoints
│   │   └── services/            # business logic (ledger, transaction, transfer, invoice, report, pdf ...)
│   ├── alembic/                 # database migrations
│   └── tests/                   # pytest tests (one file per module)
├── frontend/                    # Next.js app (app/, components/, lib/)
└── docker-compose.yml
```

## Features (the 7 modules)
1. **Customers** — create, view, update, search, filter, status (active/inactive/blocked)
2. **Accounts** — savings/current, unique 12-digit numbers, active/inactive/frozen/blocked
3. **Deposits** — validated, idempotent, receipts (PDF)
4. **Withdrawals** — balance check, per-transaction and daily limits
5. **Transfers** — atomic, locked in a safe order, idempotent
6. **Transactions / statements / invoices / reports** — history filters, PDF statements & receipts, service-fee invoices, daily/weekly/monthly summary, CSV export
7. **Security & admin** — JWT login, bcrypt, roles (customer/employee/admin), logout (token revocation), audit log (incl. login events), employee management, reconciliation check

## Financial rules implemented
- Money is `Decimal` in Python and `NUMERIC(18,2)` in PostgreSQL — **never float**
- Every money movement is one **journal entry** whose debits equal credits (checked in code **and** only created through one function: `services/ledger.py`)
  - Deposit: debit BANK_CASH, credit customer · Withdrawal: debit customer, credit BANK_CASH
  - Transfer: debit sender, credit receiver · Fee: debit customer, credit FEE_INCOME
- Balances are cached on `accounts.balance`; `GET /api/v1/admin/reconcile` proves they equal the ledger
- Rows are locked with `SELECT … FOR UPDATE` (accounts locked in ID order → no deadlocks)
- Database `CHECK (balance >= 0)` is a second safety net
- **Idempotency:** send header `Idempotency-Key: <uuid>`; a repeated request returns the first result and moves money once
- Journal, ledger and transaction rows are **immutable** (ORM blocks update/delete). Mistakes are fixed with **reversal entries** (admin only; a transaction can be reversed once; reversal is refused if it would make a balance negative)
- Important actions and logins are written to `audit_logs`
- Invoices are for **fees/service charges** only; deposits/withdrawals get receipts and statements

## Setup (without Docker)
**Requirements:** Python 3.10+, PostgreSQL, Node 18+.

```bash
# 1. Database
createdb ibank_db            # or: psql -U postgres -c "CREATE DATABASE ibank_db;"

# 2. Backend
cd backend
python -m venv venv && source venv/bin/activate     # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env         # edit DATABASE_URL and SECRET_KEY
alembic upgrade head         # create tables
python -m app.create_admin admin@ibank.com ChangeMe12345
uvicorn app.main:app --reload
# Swagger docs: http://localhost:8000/docs

# 3. Frontend (new terminal)
cd frontend
cp .env.example .env.local
npm install && npm run dev   # http://localhost:3000
```

## Setup with Docker
```bash
docker compose up --build
docker compose exec backend python -m app.create_admin admin@ibank.com ChangeMe12345
```
Open http://localhost:3000 (app) and http://localhost:8000/docs (API).

## Using it
- Register a customer on the login page, or log in as admin and create customers.
- Customers can open accounts, deposit/withdraw (simulated), transfer, view statements.
- Admin can also: manage employees, charge fees, reverse transactions, view audit logs, run reconciliation.

## Tests
```bash
cd backend
pytest                                   # fast: in-memory SQLite

# Full test run on real PostgreSQL (includes the concurrent-withdrawal test).
# Use a SEPARATE test database — tables are dropped!
createdb ibank_test
TEST_DATABASE_URL=postgresql+psycopg2://postgres:postgres@localhost:5432/ibank_test pytest
```
Covers: success paths, invalid input, missing records, duplicates, unauthorized access, insufficient balance,
inactive/frozen/blocked accounts, failed transactions & rollback, duplicate (idempotent) requests,
reversals, immutability, PDF output, and 20 simultaneous withdrawals on PostgreSQL.

## API overview (`/api/v1`)
| Area | Endpoints |
|---|---|
| Auth | `POST /auth/register`, `POST /auth/login`, `POST /auth/logout`, `GET /auth/me` |
| Customers | `POST/GET /customers`, `GET /customers/me`, `GET/PATCH /customers/{id}` |
| Accounts | `POST/GET /accounts`, `GET /accounts/{id}`, `PATCH /accounts/{id}/status`, `GET /accounts/{id}/statement?format=json\|pdf` |
| Money | `POST /deposits`, `POST /withdrawals`, `POST /transfers` |
| Transactions | `GET /transactions` (filters), `GET /transactions/{id}`, `GET /transactions/{id}/receipt`, `POST /transactions/{id}/reverse` |
| Invoices | `POST/GET /invoices`, `GET /invoices/{id}`, `GET /invoices/{id}/pdf` |
| Reports | `GET /reports/summary?period=daily\|weekly\|monthly`, `GET /reports/transactions.csv` |
| Admin | `/admin/stats`, `/admin/reconcile`, `/admin/employees`, `/admin/users`, `/admin/users/{id}/active`, `/admin/audit-logs` |

Errors always look like `{"detail": "message"}`. Lists return `{items, total, page, page_size}`.

## Development progress
- [x] Day 1: architecture, DB design, customers
- [x] Day 2: accounts
- [x] Day 3: deposits
- [x] Day 4: withdrawals
- [x] Day 5: transfers
- [x] Day 6: transactions, statements, invoices, reports
- [x] Day 7: auth, security, integration, tests

## Known limitations (be honest!)
- **Not production-ready.** No independent security/compliance audit, no real KYC, no rate limiting or account lockout after failed logins, no HTTPS setup, no email/2FA, JWT stored in browser `localStorage` (simple, but weaker than httpOnly cookies).
- **10,000 concurrent users is NOT verified.** No load test has been run. To claim a number you must load-test (e.g. Locust/k6), record hardware, workload, latency, error rate, and tune pool size / workers.
- Hot accounts serialize on row locks (correct, but a throughput limit for one account).
- Single currency, no interest, no overdraft, no scheduled/recurring payments.
- Deposits/withdrawals by customers are *simulated* (a real bank needs cash/card/payment rails).
- Statements use UTC dates.
- Tests were run on SQLite and PostgreSQL 16; the frontend was build-checked but not covered by automated UI tests.
- Change the default `SECRET_KEY` and database password before any shared deployment.
