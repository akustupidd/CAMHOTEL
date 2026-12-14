# CAMHOTEL

A hotel/guesthouse management web app for a Cambodian property, built with Django 5,
PostgreSQL, Bootstrap 5, and Bakong KHQR payments.

## Apps

- **accounts** — custom `User` model with roles (Admin, Manager, Receptionist), Group/permission sync for finer-grained access (e.g. `payments.issue_refund`) independent of role
- **rooms** — `RoomType` and `Room`, pricing in USD & KHR, room status, `RatePlan` seasonal/weekend pricing overrides
- **guests** — guest profiles, staff-facing search/history, and `GuestAccount` self-service login (separate auth system, see below)
- **bookings** — `Reservation` (one or more rooms booked together) wrapping per-room `Booking` rows; no-double-booking enforced at both the app and DB level
- **payments** — invoices, payments, refunds, Bakong KHQR integration
- **dashboard** — occupancy, today's arrivals/departures, revenue charts
- **reports** — date-range bookings/revenue reports, PDF & Excel export
- **housekeeping** — cleaning tasks (auto-created on checkout) and maintenance tickets; the only path back to `Room.status = AVAILABLE`

All of `Booking`, `Invoice`, `Payment`, `Room`, `RoomType`, `RatePlan`, `Guest`, `Reservation`,
`HousekeepingTask`, and `MaintenanceTicket` keep a full change history (`django-simple-history`),
browsable per-object in `/admin/`.

## Setup

### 1. Prerequisites

- Python 3.12+
- PostgreSQL 14+ running locally

### 2. Virtual environment & dependencies

```bash
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS/Linux
pip install -r requirements.txt
```

### 3. Database

Create the role and database (adjust the password to your own):

```sql
CREATE ROLE camhotel LOGIN PASSWORD 'camhotel';
CREATE DATABASE camhotel OWNER camhotel;
```

### 4. Environment variables

```bash
cp .env.example .env
```

Edit `.env` and set at least `SECRET_KEY` and `DATABASE_URL`. Generate a secret key with:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Bakong KHQR variables (`BAKONG_TOKEN`, `BAKONG_ACCOUNT_ID`) can stay blank for local
development — the payment screen will show a "Bakong not configured" notice instead of a
QR code until you add a developer token from https://api-bakong.nbc.gov.kh/register.

### 5. Migrate & create an admin user

```bash
python manage.py migrate
python manage.py createsuperuser
```

Or skip `createsuperuser` and load demo data instead (see below), which creates staff
accounts for you.

### 6. Seed demo data (optional but recommended)

```bash
python manage.py seed_demo
```

Creates 4 room types, 9 rooms, 7 guests, and a spread of reservations (including one
multi-room reservation) in various stages (pending/confirmed/checked-in/checked-out,
some paid) plus three staff accounts. It also runs `sync_role_groups` for you.

| Username        | Role         | Password      |
|-----------------|--------------|---------------|
| `admin`         | Admin        | `camhotel123` |
| `manager`       | Manager      | `camhotel123` |
| `receptionist`  | Receptionist | `camhotel123` |

If you add or change any model's `Meta.permissions` later, re-run:

```bash
python manage.py sync_role_groups
```

This creates/updates the Admin/Manager/Receptionist `Group`s with their default
permissions and backfills group membership for existing users.

### 7. Run

```bash
python manage.py runserver
```

- Public site: http://127.0.0.1:8000/
- Guest self-service portal: http://127.0.0.1:8000/guest/register/ (or `/guest/login/`)
- Staff login: http://127.0.0.1:8000/accounts/login/
- Housekeeping board: http://127.0.0.1:8000/housekeeping/
- Django admin: http://127.0.0.1:8000/admin/

### 8. Tests

```bash
python manage.py test
```

43 tests covering: booking overlap validation (app-level `clean()` and the Postgres
exclusion constraint), multi-room reservations, rate-plan-aware invoice calculation,
payment status transitions and refunds, role/permission sync, the guest self-service
auth flow, and the housekeeping/maintenance room-status lifecycle.

## Roles & permissions

- **Receptionist** — day-to-day work: create bookings, check guests in/out, take payments, housekeeping/maintenance.
- **Manager** — everything a Receptionist can do, plus revenue charts, the Reports app, and refunds.
- **Admin** — everything a Manager can do, plus Django admin access.

Each role maps to a Django `Group` (see `apps/accounts/permissions.py`) carrying that
role's default permissions. Beyond the three roles, individual users can be granted a
specific permission directly (e.g. give one Receptionist `payments.issue_refund` in
`/admin/` without promoting them to Manager) — `apps/accounts/decorators.py`'s
`permission_required_role` gates views on the permission itself, independent of role.

### Guest self-service accounts

Guests can register/log in at `/guest/register/` and `/guest/login/` to book without
re-entering their details, view booking history, and cancel reservations. This is a
**separate, session-based auth system** from staff login (`GuestAccount` +
`apps/guests/{auth,middleware,decorators}.py`), not `django.contrib.auth` — sharing
`request.user` between staff and guests would make it ambiguous which one is logged in.
`request.guest` is the guest-portal equivalent of `request.user`, populated by
`GuestAuthMiddleware`.

## Bakong KHQR payments

`apps/payments/services.py` wraps the `bakong-khqr` package: `create_qr` generates the QR
string, `generate_md5` produces the tracking reference, and the guest-facing payment
screen polls `check_payment` client-side (every 4s, 10-minute hard timeout) via
`payments:payment_status_api` rather than blocking the server in a loop.

**Production note:** Bakong's transaction-check endpoint can only be called from a server
physically located in Cambodia in production. Deploying outside Cambodia requires a
Cambodia-based VPS or a token-relay service in front of it.

## ER diagram

```mermaid
erDiagram
    USER {
        int id PK
        string username
        string role
        string phone
    }
    ROOM_TYPE {
        int id PK
        string code
        string name
        decimal price_per_night_usd
        decimal price_per_night_khr
        int max_occupancy
    }
    RATE_PLAN {
        int id PK
        date start_date
        date end_date
        decimal price_usd
        decimal price_khr
        int priority
    }
    ROOM {
        int id PK
        string number
        string status
        int floor
    }
    GUEST {
        int id PK
        string first_name
        string last_name
        string phone
        string id_number
        string nationality
    }
    GUEST_ACCOUNT {
        int id PK
        string email
        string password_hash
    }
    RESERVATION {
        int id PK
        string source
        string special_requests
    }
    BOOKING {
        int id PK
        date check_in
        date check_out
        string status
        int num_guests
    }
    INVOICE {
        int id PK
        string invoice_number
        string currency
        decimal total_amount
        string status
    }
    PAYMENT {
        int id PK
        string method
        decimal amount
        string status
        string khqr_md5
    }
    HOUSEKEEPING_TASK {
        int id PK
        string task_type
        string status
    }
    MAINTENANCE_TICKET {
        int id PK
        string priority
        string status
        string description
    }

    ROOM_TYPE ||--o{ ROOM : "has"
    ROOM_TYPE ||--o{ RATE_PLAN : "seasonal pricing for"
    GUEST ||--o| GUEST_ACCOUNT : "may have"
    GUEST ||--o{ RESERVATION : "makes"
    USER ||--o{ RESERVATION : "creates (staff)"
    RESERVATION ||--o{ BOOKING : "groups"
    ROOM ||--o{ BOOKING : "is booked in"
    RESERVATION ||--|| INVOICE : "has"
    INVOICE ||--o{ PAYMENT : "receives"
    ROOM ||--o{ HOUSEKEEPING_TASK : "needs"
    ROOM ||--o{ MAINTENANCE_TICKET : "reported on"
```

Dashboard and Reports have no models of their own — they read from Rooms, Bookings, and
Payments. A `Booking` has no direct `guest`/`source`/`special_requests` fields; it reads
them from its parent `Reservation` (`Booking.guest` etc. are read-through properties) —
this keeps the one hard-won piece of the schema, the Postgres exclusion constraint that
prevents double-booking a room, unchanged even though a reservation can now span
multiple rooms.
