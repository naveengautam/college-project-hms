# HMS Project Guide for Developers

This document explains the **folder structure** of the Hostel Management System (HMS) and **what each part of the code does**, so a new developer can navigate the codebase quickly.

---

## High-level architecture

- **Framework**: Flask (Python), server-rendered HTML with **Jinja2** templates and **Bootstrap 5**.
- **Database**: SQLite via **SQLAlchemy** (ORM) and **Flask-Migrate** (Alembic) for schema changes.
- **Auth**: **Flask-Login** (sessions), password hashing with **Werkzeug**, **Flask-WTF** for forms and CSRF.
- **Pattern**: **Application factory** (`create_app()`), **blueprints** per area (auth, admin, manager, student, common), thin routes + shared services for email and file uploads.

```mermaid
flowchart LR
  Browser --> FlaskApp
  subgraph FlaskApp [Flask app]
    Blueprints[Blueprints]
    Models[SQLAlchemy models]
    Services[Services]
  end
  Blueprints --> Models
  Blueprints --> Services
  Models --> SQLite[(SQLite)]
```

---

## Repository layout (root)

| Path | Purpose |
|------|---------|
| [`README.md`](../README.md) | Setup, run commands, demo accounts. |
| [`requirements.txt`](../requirements.txt) | Python dependencies (pin ranges). |
| [`.env.example`](../.env.example) | Template for environment variables (copy to `.env`). |
| [`.env`](../.env) | Local secrets and config (not committed; create from example). |
| [`instance/`](../instance/) | Runtime data: SQLite DB (`hms.sqlite3`), uploaded files under `uploads/`. Created at runtime. |
| [`migrations/`](../migrations/) | Alembic migration scripts and config (`env.py`, `alembic.ini`, `versions/*.py`). |
| [`docs/`](../docs/) | Project documentation (this file). |
| [`hms/`](../hms/) | **Main Python package** — all application code lives here. |

---

## The `hms/` package (core application)

### Entry points

| File | Role |
|------|------|
| [`hms/wsgi.py`](../hms/wsgi.py) | Loads `.env`, exposes `app` for `flask run` / WSGI servers. **Set `FLASK_APP=hms.wsgi`.** |
| [`hms/__init__.py`](../hms/__init__.py) | **`create_app()`** — builds the Flask app, loads config, registers extensions, blueprints, CLI, and a **context processor** (e.g. pending outing count in the sidebar). |

### Configuration

| File | Role |
|------|------|
| [`hms/config.py`](../hms/config.py) | Reads environment into a `Settings` object (`SECRET_KEY`, `DATABASE_URL`, uploads, mail). |
| [`hms/extensions.py`](../hms/extensions.py) | Shared extension instances: `db`, `migrate`, `login_manager`, `csrf`, `mail` (initialized in `create_app`). |

### Data model

| File | Role |
|------|------|
| [`hms/models.py`](../hms/models.py) | **All SQLAlchemy models**: `User`, `Profile`, `Hostel`, `HostelManager`, `RoomCategory`, `Room`, `StudentRoomAllocation`, `OutingRequest`, `NightOutPolicy`, enums for roles/statuses. Also **`@login_manager.user_loader`**. |

### Security and access control

| File | Role |
|------|------|
| [`hms/rbac.py`](../hms/rbac.py) | **`roles_required(...)`** decorator — combines `@login_required` with role checks (`admin`, `manager`, `student`). |

### Cross-cutting services

| Path | Role |
|------|------|
| [`hms/services/email_service.py`](../hms/services/email_service.py) | **`send_email()`** — `MAIL_BACKEND=console` prints to terminal; otherwise uses Flask-Mail (SMTP). |
| [`hms/services/uploads.py`](../hms/services/uploads.py) | **`save_upload()`** — stores files under `UPLOAD_FOLDER` with safe filenames. |

### CLI

| File | Role |
|------|------|
| [`hms/cli.py`](../hms/cli.py) | **`flask seed`** — creates demo admin/manager/student, hostel, category, sample room, manager assignment. |

---

## Blueprints (`hms/blueprints/`)

Each blueprint groups **routes** (URL handlers), often with **WTForms** in a sibling `forms.py`.

| Blueprint | Prefix (typical) | Main files | What it does |
|-----------|------------------|------------|--------------|
| **auth** | `/` | [`auth/routes.py`](../hms/blueprints/auth/routes.py), [`auth/forms.py`](../hms/blueprints/auth/forms.py) | Login, logout; redirects by role after login. |
| **common** | `/` | [`common/routes.py`](../hms/blueprints/common/routes.py) | Home redirect, error pages (401/403/404), **`/search`**, **`/uploads/<path>`** (served files with access rules). |
| **admin** | `/admin` | [`admin/routes.py`](../hms/blueprints/admin/routes.py), [`admin/forms.py`](../hms/blueprints/admin/forms.py) | Admin dashboard; CRUD **hostels**, **room categories**, **managers** (with soft deactivate), **manager–hostel assignments**. |
| **manager** | `/manager` | [`manager/routes.py`](../hms/blueprints/manager/routes.py), [`manager/forms.py`](../hms/blueprints/manager/forms.py), plus `decision_forms.py`, `policy_forms.py` | Manager (and admin-operational) flows: dashboard, **rooms**, **students** (+ CSV bulk), **allocations**, **outing pending list**, **decide** (approve/reject with comment), **night-out policy**. |
| **student** | `/student` | [`student/routes.py`](../hms/blueprints/student/routes.py), [`student/forms.py`](../hms/blueprints/student/forms.py) | Student dashboard, **profile** (+ uploads), **outings** list and **apply** (outing/night-out, from/to, limits). |

**Tip:** To find which URL maps to which function, run:

```bash
flask routes
```

---

## Templates (`hms/templates/`)

Jinja2 HTML; most authenticated pages **extend** [`base.html`](../hms/templates/base.html) (sidebar, top bar, search, user menu).

| Folder / file | Purpose |
|---------------|---------|
| `base.html` | App shell: sidebar by role, flash messages, content block. |
| `auth/` | Login uses [`base_auth.html`](../hms/templates/auth/base_auth.html) (standalone layout, no sidebar). |
| `admin/` | Hostels, categories, managers, manager assignments, dashboard. |
| `manager/` | Rooms, students, allocations, outings list, outing **decide**, night-out policy. |
| `student/` | Dashboard, profile, outings, apply form. |
| `common/search.html` | Search results page. |
| `errors/` | 401, 403, 404 pages. |
| `partials/` | Reusable fragments (e.g. dashboard stat cards). |

---

## Static assets (`hms/static/`)

| File | Purpose |
|------|---------|
| [`app.css`](../hms/static/app.css) | Layout: sidebar, top bar, nav links, badges. |
| [`auth.css`](../hms/static/auth.css) | Login / auth-only page styling. |

---

## Database migrations (`migrations/`)

| Item | Purpose |
|------|---------|
| `env.py` | Alembic environment; ties migrations to Flask app and metadata. |
| `versions/*.py` | One file per revision (add columns, tables, etc.). Some revisions are **SQLite-safe** (manual `ALTER` / `IF NOT EXISTS`) because SQLite has limits on `ALTER TABLE`. |
| `alembic.ini` | Alembic defaults (often adjusted via Flask-Migrate). |

**Workflow:** after model changes:

```bash
flask db migrate -m "describe change"
flask db upgrade
```

---

## Typical request flow (for debugging)

1. Browser hits a URL (e.g. `/manager/outings`).
2. Flask matches route in **`manager` blueprint** → view in `manager/routes.py`.
3. View may use **`roles_required`** → 403 if wrong role.
4. View queries **`db`** / models from `models.py`, renders a template under `templates/manager/`.
5. POST forms include **CSRF** token; `extensions.csrf` validates.

---

## Environment variables (quick reference)

Defined in [`.env.example`](../.env.example) — common keys:

- `SECRET_KEY`, `DATABASE_URL`, `UPLOAD_FOLDER`, `MAX_CONTENT_LENGTH_MB`
- `MAIL_BACKEND` (`console` vs SMTP), `MAIL_*` for real email

---

## Where to change common things

| Goal | Where to look |
|------|----------------|
| Add a new DB table/column | `hms/models.py` → migration → `flask db upgrade` |
| New admin-only page | `hms/blueprints/admin/routes.py` + `templates/admin/` |
| New API URL for managers | `hms/blueprints/manager/routes.py` |
| Sidebar / global nav | `hms/templates/base.html` + optional context in `hms/__init__.py` |
| Email content | Call sites in blueprints + `hms/services/email_service.py` |
| Login / branding | `hms/templates/auth/login.html`, `auth/base_auth.html`, `static/auth.css` |

---

## Suggested reading order for a new developer

1. [`hms/__init__.py`](../hms/__init__.py) — how the app is assembled  
2. [`hms/models.py`](../hms/models.py) — data model  
3. [`hms/rbac.py`](../hms/rbac.py) — permissions  
4. One blueprint end-to-end, e.g. [`hms/blueprints/student/routes.py`](../hms/blueprints/student/routes.py) + matching templates  
5. [`hms/blueprints/manager/routes.py`](../hms/blueprints/manager/routes.py) — operational flows  

This should be enough to onboard and start making safe, localized changes.
