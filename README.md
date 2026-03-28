# Hostel Management System (HMS)

Flask + Bootstrap Hostel Management System with role-based dashboards for **Admin**, **Hostel Manager**, and **Student**.

## Setup (Windows / PowerShell)

```bash
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

## Run

```bash
$env:FLASK_APP="hms.wsgi"
flask db upgrade
flask seed
flask run --debug
```

Then open `http://127.0.0.1:5000`. If port 5000 is blocked/in use on Windows, run:

```bash
flask run --debug -p 5050
```

## Default accounts (created by `flask seed`)

- Admin: `admin@example.com` / `Admin@12345`
- Manager: `manager@example.com` / `Manager@12345`
- Student: `student@example.com` / `Student@12345`

## Notes

- Uses SQLite by default (`instance/hms.sqlite3`).
- Email notifications use `MAIL_BACKEND=console` by default (prints emails to the server console).
- Uploads are stored under `instance/uploads`.
