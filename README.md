# PolyGlot Connect

Community-based language exchange platform — BBF 302E Database Systems, Fall 2026 (ITU).
Flask + PostgreSQL, raw SQL only (no ORM).

## Team and table ownership

| Member | Tables | Complex query |
|---|---|---|
| Oğuzhan Vural (team leader) | Availabilities, Partner_Matches | CQ-03 Partner discovery |
| Ahmet Bozbuğa | Users, Roles, Sessions | CQ-01 Admin reporting statistics |
| Cumali Sarı | Languages, User_Languages | CQ-02 Users by multiple languages |
| Tahir Bora Ayhan | Messages, Session_Notes | CQ-04 Chat history and inbox |
| Ali Alp Gözüküçük | Reviews, Reports | CQ-05 Average rating, CQ-06 Booking-conflict check |

## Project structure

```
app.py                 Flask application and routes
db.py                  Database connection helpers (psycopg 3, raw SQL)
templates/             Jinja templates
scripts/init_db.py     Creates all tables and loads seed data
sql/schema/            CREATE TABLE files, run in file-name (foreign-key) order
sql/seed/              Sample data, run in file-name order
sql/crud/              CRUD statements of each member
sql/queries/           Complex queries (CQ-01 ... CQ-06)
```

## Setup

1. Install PostgreSQL and create a database:
   ```
   createdb polyglot_connect
   ```
2. Create a virtual environment and install the packages:
   ```
   python -m venv .venv
   source .venv/bin/activate        # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. Copy `.env.example` to `.env` and set `DATABASE_URL` to your own database.
4. Create the tables and load the sample data:
   ```
   python scripts/init_db.py
   ```
5. Start the application:
   ```
   flask --app app run --debug
   ```
   Open http://127.0.0.1:5000, log in as admin@mail.polyglot.example (password demo1234) and check /db-check.

Demo accounts use the password `demo1234` (only its hash is stored).
