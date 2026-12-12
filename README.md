# Stagedoor: Event Ticket Booking System

A full-stack, test-driven ticket booking app. People sign up, browse and
search upcoming concerts, conferences, sport and theatre, book tickets and
cancel them. Admins create, edit, delete and restock events.

| | |
|---|---|
| **Backend** | Python 3.10+, FastAPI, SQLAlchemy 2, SQLite (file-based), JWT (python-jose), bcrypt (passlib) |
| **Frontend** | React 19, Vite, Tailwind CSS v4, React Router, Axios, Framer Motion |
| **Tests** | pytest + coverage (166 tests, 97%), Vitest + React Testing Library (69 tests) |

---

## Contents

1. [What it does](#what-it-does)
2. [Local setup](#local-setup)
3. [Running the tests](#running-the-tests)
4. [Test coverage report](#test-coverage-report)
5. [Proving it can't oversell](#proving-it-cant-oversell)
6. [Deployment](#deployment)
7. [API reference](#api-reference)
8. [Design decisions](#design-decisions)
9. [Project structure](#project-structure)
10. [Screenshots](#screenshots)
11. [How it was built: TDD in the commit history](#how-it-was-built-tdd-in-the-commit-history)
12. [My AI Usage](#my-ai-usage)

---

## What it does

**For everyone (signed in)**

- Register and log in (JWT bearer tokens, passwords hashed with bcrypt).
- Browse upcoming events, soonest first.
- Search and filter by name, venue, category, date range and price range.
  Every filter is optional and they combine.
- Book tickets through a quantity picker. Book is disabled when an event is
  sold out or has already started.
- See every booking under **My Bookings**, and cancel the ones that are still
  cancellable.

**For admins**

- Create, edit and delete events, and add seats to an event.

**Business rules enforced by the API**

- Event codes are globally unique (case-insensitive). A duplicate on create or
  update returns **409**.
- Ticket counts must be a whole JSON integer, at least 1 and no more than the
  seats available. An invalid request changes nothing.
- Events that have started can't be booked.
- Each booking stores the user, event, tickets, `total_price` (the price *at
  booking time* × tickets), `booked_at` and its status (`confirmed` /
  `cancelled`).
- Only the booking's owner can cancel it, only before the event starts, and
  only once. Cancelling returns the tickets to the event.
- An event with confirmed bookings can't be deleted (**409**), so a paid
  booking record is never lost.

---

## Local setup

### Prerequisites

- Python **3.10+** (developed on 3.13; CI runs 3.10 and 3.13)
- Node.js **22.22+** and npm (React Router and jsdom require it; check with `node -v`)

### 1. Backend (http://localhost:8000)

```bash
cd backend
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt

cp .env.example .env
# Edit .env: set JWT_SECRET_KEY to a long random string, e.g.
#   python -c "import secrets; print(secrets.token_urlsafe(48))"

uvicorn app.main:create_app --factory --reload --port 8000
```

On first start the app creates `backend/ticket_booking.db` (SQLite) and seeds
the admin account from `.env`. Interactive API docs are served at
http://localhost:8000/docs.

### 2. Frontend (http://localhost:5173)

```bash
cd frontend
npm install
cp .env.example .env                 # VITE_API_URL=http://localhost:8000
npm run dev
```

Open http://localhost:5173, register an account, or sign in as the admin.

### Admin account

The spec has no admin sign-up, so the backend seeds **one admin at startup**
from these `.env` values, and only if no admin exists yet:

| Variable | Value in `.env.example` |
|---|---|
| `ADMIN_NAME` | `Admin` |
| `ADMIN_EMAIL` | `admin@example.com` |
| `ADMIN_PASSWORD` | `ChangeMe123!` |

With the example `.env`, sign in as **admin@example.com / ChangeMe123!**.
Change both values before running anywhere other than your own machine.

How the seeder behaves:

- It validates the credentials with the same rules as public sign-up. An
  `ADMIN_PASSWORD` shorter than 8 characters **stops startup** with an error
  naming the variable.
- It never creates a second admin and never duplicates one on restart.
- If `ADMIN_EMAIL` already belongs to a regular user, it **refuses to promote
  that user** and logs a warning. Otherwise whoever registered that email
  first would become admin with a password they chose.
- `python -m app.seed` runs the seeder without starting the server.

### Environment variables (backend)

| Variable | Purpose | Default |
|---|---|---|
| `DATABASE_URL` | SQLAlchemy URL | `sqlite:///./ticket_booking.db` |
| `JWT_SECRET_KEY` | HS256 signing key. **Required**, with no default on purpose | none |
| `JWT_ALGORITHM` | JWT algorithm | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Token lifetime | `60` |
| `BCRYPT_ROUNDS` | bcrypt cost, 4–16 | `12` |
| `ADMIN_NAME` / `ADMIN_EMAIL` / `ADMIN_PASSWORD` | Admin seed | unset (no seed) |
| `CORS_ORIGINS` | Comma-separated allowed origins | `http://localhost:5173` |

`.env` files are gitignored. Only the `.env.example` files are committed.

---

## Running the tests

```bash
# Backend: 166 tests, about 15 s
cd backend && pytest --cov

# Frontend: 69 tests, about 4 s
cd frontend && npm test            # or: npm run coverage
```

Every backend test gets its own temporary **file-based** SQLite database, so
tests are isolated and run against the same kind of engine as development.
Tests use bcrypt cost 4 (production uses 12). That one setting took the suite
from about 30 s to about 4 s.

The hosted demo runs on Postgres, so CI also runs the whole backend suite
against a Postgres 16 service. To do the same locally, point the suite at an
empty throwaway database (each test drops its tables afterwards):

```bash
pip install -r requirements-deploy.txt
TEST_DATABASE_URL=postgresql://user:pass@localhost:5432/tickets_test pytest
```

---

## Test coverage report

The full output is in **[docs/test-report.md](docs/test-report.md)**.

**Backend: 166 passed, 97% line + branch coverage**

| Area | Coverage |
|---|---|
| Routers, models, schemas, security, seeder | 97–100% |
| `booking_service.py` | 99% |
| `event_service.py` | 95% (uncovered: two IntegrityError race fallbacks) |
| **Total** | **97%** |

**Frontend: 69 passed**

| Area | Lines |
|---|---|
| `src/lib`: API client, booking rules, search, event-form mapping, formatting | 100% |
| `src/components`: EventCard, BookingDialog, dialogs, UI kit | 87% |
| `src/pages`: dashboard, My Bookings, admin | 67% |
| **Total** | **78%** |

The frontend tests target behaviour: how errors map, when Book is disabled,
the limits of the quantity picker, and when Cancel shows. They don't snapshot
pages. They find elements by role and accessible name (`dialog`, `alert`,
"Increase quantity"), so they check accessibility as well.

---

## Proving it can't oversell

Single-threaded tests can't show that two people buying the last seat at the
same moment won't both succeed. So the seat logic is written to be race-proof,
and a dedicated test proves it.

**How it's built** (`backend/app/services/booking_service.py`)

- **Booking** reserves seats with one conditional statement:
  `UPDATE events SET seats_available = seats_available - :n WHERE id = :id AND seats_available >= :n AND date_time > now`.
  If another request took the seats first, zero rows match. The transaction
  rolls back and the user gets the event's *real* state ("Only 2 seats
  available", "Event is sold out"), never an oversold booking.
- **Cancelling** flips the status with `... WHERE status = 'confirmed'`, so of
  two simultaneous cancels exactly one succeeds and the seats are released
  once.
- **Add seats** increments in SQL (`seats_available + :n`) instead of
  read-modify-write, so it can't overwrite a booking that commits at the same
  time.

**How it's proven** (`backend/tests/test_concurrency.py`)

- **12 workers**, each with its **own database session** (as separate HTTP
  requests would have), wait at a `threading.Barrier` and then all try to book
  an event with **5 seats**. Exactly 5 succeed, the other 7 are refused, seats
  end at 0, and exactly 5 bookings exist.
- **12 workers** cancel the **same booking** at once. Exactly 1 succeeds, the
  other 11 get "Booking is already cancelled", and the seats come back once.
- The file was run **30 times in a row: 30/30 passed**, with no flakiness.

```bash
cd backend
for i in $(seq 1 30); do pytest -q tests/test_concurrency.py | tail -1; done
```

These tests were written *after* the atomic UPDATEs. In the history they are
labelled as a regression test, not a RED step, because that is what they are.

---

## Deployment

<!-- TODO(Sai): replace with the real URLs once deployed. -->
Live demo: **frontend** https://YOUR-APP.vercel.app, **API docs**
https://YOUR-API.onrender.com/docs

| Part | Host (free tier) | Config in this repo |
|---|---|---|
| API | Render web service | [`render.yaml`](render.yaml), [`backend/requirements-deploy.txt`](backend/requirements-deploy.txt) |
| Database | Neon serverless Postgres | `DATABASE_URL` set in Render |
| Frontend | Vercel (root directory `frontend`) | [`frontend/vercel.json`](frontend/vercel.json), `VITE_API_URL` set in Vercel |

Only the deployment uses Postgres. Local setup and grading stay on SQLite with
no extra installs: the Postgres driver lives in `requirements-deploy.txt`, and
the app reads the database from `DATABASE_URL`. Tables are created and the admin
is seeded on startup, exactly as they are locally.

Free tiers sleep. The Render service spins down after about 15 minutes idle,
so the first request after a quiet spell can take up to a minute. Neon also
suspends its compute after 5 minutes idle and wakes it on the next query.

---

## API reference

All error responses have the shape `{"error": "message"}`. Status codes:
**400** invalid input or a business-rule violation, **401** missing, invalid
or expired token, **403** not allowed (non-admin, or not the booking's owner),
**404** unknown id, **409** conflict (duplicate code, already cancelled, event
has bookings). All timestamps are UTC ISO 8601.

| Method & path | Auth | Purpose |
|---|---|---|
| `POST /api/auth/register` | none | `{name, email, password}` → 201 public profile |
| `POST /api/auth/login` | none | `{email, password}` → `{access_token, token_type, user}` |
| `GET /api/events` | user | Upcoming events, soonest first |
| `GET /api/events/search` | user | `name, venue, category, startDate, endDate, minPrice, maxPrice` (all optional, combined with AND) |
| `POST /api/events` | admin | Create an event |
| `PUT /api/events/{id}` | admin | Partial update (any field except seats) |
| `DELETE /api/events/{id}` | admin | 204, or 409 while confirmed bookings exist |
| `POST /api/events/{id}/add-seats` | admin | `{seats: n}`, n ≥ 1 |
| `POST /api/events/{id}/book` | user | `{tickets: n}` → 201 booking with the event embedded |
| `GET /api/bookings/me` | user | The caller's bookings, newest first |
| `POST /api/bookings/{id}/cancel` | owner | Cancel and return the seats |

---

## Design decisions

Where the spec left room for interpretation, these are the choices made and
the reasons for them.

| Decision | Why |
|---|---|
| **Role read from the database on every request**, not trusted from the JWT | A demoted admin loses access immediately. A test forges a valid "admin" token for a normal user and expects 403. |
| **Ticket and seat counts are `StrictInt`** (`"2"`, `2.5` and `true` are rejected) | Money is involved, so the client's intent is never guessed at. |
| **PUT is a partial update and refuses `seats_available`** | Seats only move through bookings and add-seats, so an edit form opened earlier can't overwrite seats sold since. |
| **Events can't be created in the past.** Category is a fixed set (concert, conference, sports, theatre, other). Codes are 3–20 letters, digits or hyphens, stored uppercase. | Keeps the data clean, and the uniqueness check case-insensitive. |
| **Started or sold-out booking → 400**, someone else's booking → **403** (not 404) | 400 matches every other invalid booking request. 403 matches the spec's "only the user who made it" and the rest of the API's authorization. |
| **Deleting an event with confirmed bookings → 409.** Its cancelled bookings are removed with it. | A paid booking record is never destroyed. |
| **Passwords: at least 8 characters, at most 72 UTF-8 bytes** | bcrypt silently truncates after 72 bytes, so two passwords with the same first 72 bytes would both work. |
| **A login with an unknown email still runs bcrypt** against a dummy hash | Response time doesn't reveal which emails are registered. |
| **Timestamps are stored as naive UTC and returned timezone-aware** (custom `UTCDateTime` type) | SQLite drops time zones. Naive input to the API is rejected instead of guessed. |
| **Search covers upcoming events only.** `endDate` includes the whole day. `%` and `_` in text filters are matched literally. | Consistent with the dashboard, and avoids filters that match everything by accident. |
| **Service layer raises framework-free `AppError`s**, and one handler maps them to status codes | Business logic doesn't depend on FastAPI (dependency inversion). Validation errors return 400 instead of FastAPI's default 422, as the spec asks. |

**Frontend design direction.** It follows Apple's style: lots of white
space, Apple blue `#0071e3` used only on primary actions, pill buttons and
filter chips, hairline borders instead of heavy shadows, and a frosted sticky
nav. Text is set in Inter, with Fraunces italic used sparingly on the
wordmark and one headline word. Cards lift gently on hover (translateY plus a
soft shadow, 250 ms ease), and buttons scale down slightly on press. The
reference mockup's loud gradient card headers became quiet category tints
with a large date block, which fits the restrained direction better. The
layout works down to 390 px, where the nav becomes a menu.

---

## Project structure

```
backend/
  app/
    main.py            application factory (create_app)
    config.py          settings from env / .env
    database.py        engine, Base, per-request session
    db_types.py        UTCDateTime column type
    security.py        PasswordHasher (bcrypt), JWT creation
    auth.py            get_current_user / require_admin dependencies
    errors.py          AppError hierarchy and the {"error": ...} handlers
    seed.py            admin seeding
    models/            User, Event, Booking
    schemas/           request/response models and validation
    services/          business logic (user, event, booking)
    routers/           thin HTTP layer
  tests/               one file per feature, plus factories and concurrency
frontend/
  src/
    lib/               api client, booking rules, search, event form, format
    auth/              session storage, AuthProvider, route guards
    components/        EventCard, BookingDialog, Modal, dialogs, UI kit
    pages/             Events, My Bookings, Admin, Auth
    test/              setup and the renderWithApp helper
docs/
  test-report.md       full test and coverage output
  screenshots/         application screenshots
prompts/               AI chat history (see prompts/README.md)
```

---

## Screenshots

<!-- SCREENSHOTS: capture these at 1280×800 in Chrome unless noted, save them
     under docs/screenshots/ with exactly these names, then delete this comment. -->

| # | File | What to capture |
|---|---|---|
| 1 | `01-login.png` | The **Sign in** page, empty form. |
| 2 | `02-dashboard.png` | **Events dashboard** as a normal user, with at least one *Sold out* card visible. |
| 3 | `03-filters.png` | Dashboard with the **Filters** panel open, a category chip selected and a price range filled in, showing the filtered results. |
| 4 | `04-booking-dialog.png` | The **booking dialog** with 2+ tickets selected and the total showing. |
| 5 | `05-booking-validation.png` | The booking dialog after typing more tickets than are available, showing the red "Only N seats left" message and Confirm disabled. |
| 6 | `06-my-bookings.png` | **My Bookings** with one *Confirmed* booking (Cancel visible) and one *Cancelled* booking. |
| 7 | `07-admin-list.png` | **Manage events** signed in as admin. |
| 8 | `08-admin-form-duplicate.png` | **New event** form showing the "Event code '…' already exists" error under the code field. |
| 9 | `09-admin-delete-blocked.png` | Admin list after trying to delete an event that has a confirmed booking, with the 409 banner visible. |
| 10 | `10-mobile.png` | Dashboard at **390 px wide** (DevTools device toolbar), ideally with the menu open. |

![Sign in](docs/screenshots/01-login.png)
![Events dashboard](docs/screenshots/02-dashboard.png)
![Search and filters](docs/screenshots/03-filters.png)
![Booking dialog](docs/screenshots/04-booking-dialog.png)
![Booking validation](docs/screenshots/05-booking-validation.png)
![My bookings](docs/screenshots/06-my-bookings.png)
![Admin event list](docs/screenshots/07-admin-list.png)
![Duplicate event code](docs/screenshots/08-admin-form-duplicate.png)
![Delete blocked by bookings](docs/screenshots/09-admin-delete-blocked.png)
![Mobile](docs/screenshots/10-mobile.png)

---

## How it was built: TDD in the commit history

Every backend feature, and the frontend logic, went through
**RED → GREEN (→ REFACTOR)**, and each step is its own commit:

```
test(auth): add failing tests for user registration (RED)
feat(auth): implement user registration (GREEN)
test(auth): add failing tests for login (RED)
feat(auth): implement login with JWT access tokens (GREEN)
...
refactor: inject a configurable PasswordHasher; reuse test factory
...
test(bookings): add failing tests for booking tickets (RED)
feat(bookings): book tickets with an atomic seat reservation (GREEN)
```

Run `git log --oneline --reverse` to read the whole sequence. Commits that are
*not* RED/GREEN say so: the scaffolds (`chore`), the concurrency regression
test, the page integration tests (written after the pages), and the
page-composition commit.

---

## My AI Usage

> **Note to self before submitting:** the facts below are accurate. Rewrite
> the reflection paragraphs in your own words.

### Tools used

- **Claude (Anthropic), model Claude Opus 5.5**, used through Claude Code in a
  claude.ai project. It was the only AI tool used on this assessment.
- **CodeRabbit** for automated pull-request review. <!-- TODO: confirm once the repo is on GitHub and CodeRabbit has reviewed a PR; delete this line otherwise. -->

The complete, unedited chat history is in [`prompts/`](prompts/).

### How I used it

- **Specification to plan.** I gave Claude the assessment PDF plus my own
  fixed decisions (stack, error shape, design direction, process rules) and
  had it work feature by feature.
- **Writing the failing tests first.** For every feature Claude wrote the RED
  tests. Before each commit I reviewed the diff and the commit message.
  Several tests were tightened during review because they passed vacuously
  (for example, asserting on a 404 body).
- **Implementation.** Claude wrote the GREEN code to make those tests pass.
  I approved or redirected judgment calls as they came up: partial PUT, 403
  vs 404 on someone else's booking, blocking deletion while confirmed
  bookings exist, failing fast on a weak admin password, never promoting an
  existing user to admin.
- **Process control.** For the first ~35 commits I reviewed every diff before
  it was committed. After that I let Claude commit routine RED/GREEN cycles
  itself and stop only for judgment calls, with a running summary.
- **Frontend.** Claude built the React app from my design brief and a
  reference mockup, test-drove the logic (API error mapping, booking rules,
  quantity picker, form mapping), and checked the real flows in a headless
  browser against the running API.
- **Every AI-assisted commit** carries the trailer
  `Co-authored-by: Claude <AI@users.noreply.github.com>`.

### Reflection on the workflow

What worked well: having the AI write the failing tests first made the spec
concrete before any implementation existed. Reviewing small RED and GREEN
diffs was far easier than reviewing one large change. Several of the most
valuable decisions came out of that review loop:

- the bcrypt 72-byte truncation limit;
- reading the role from the database instead of the token;
- the atomic seat UPDATE and the 12-worker concurrency test that proves it;
- a leaked SQLite connection, found through a resource warning in a test.

What needed care: the AI proposed things the spec didn't ask for (a
10-ticket cap per booking). It also wrote a few tests that would have passed
before the feature existed. And it had to be held to labelling tests written
after the code honestly, instead of presenting them as RED. Reviewing every
diff early on is what caught these. Once the pattern was established and
trusted, delegating routine cycles saved a lot of time without lowering the
bar.

Net effect: much faster than writing it alone, and with more edge cases
covered than I would have listed myself. The engineering judgment calls, and
the responsibility for them, stayed with me.
