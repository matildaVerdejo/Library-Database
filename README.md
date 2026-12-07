# Library Management System (CS157A)

A three-tier web application that library staff use to manage books, members, checkouts, returns and fines.

**Team:** Elsa Li, Matilda Verdejo

## Architecture

| Tier | Technology | Files |
|---|---|---|
| Presentation | Flask routes, HTML templates, CSS | `app.py`, `templates/`, `static/` |
| Application (data access) | Python functions running raw SQL through the built-in `sqlite3` DB-API driver (no ORM) | `dao/` |
| Data | SQLite relational database | `sql/create_schema.sql`, `sql/initialize_data.sql` → `library.db` |

## Project Structure

```
Library-Database/
├── app.py                  Flask routes (presentation tier)
├── init_db.py              Creates or resets library.db
├── requirements.txt
├── dao/                    Data access layer (SQL lives here)
│   ├── db.py               Connection helpers (foreign keys on, row access by name)
│   ├── books.py
│   ├── members.py
│   ├── staff.py
│   └── loans.py            Checkouts, returns, fines, dashboard totals
├── sql/
│   ├── create_schema.sql   CREATE TABLE statements
│   └── initialize_data.sql Sample data
├── templates/              HTML pages
├── static/style.css
└── docs/er-diagram.pdf
```

## Requirements

- Python 3.10 or newer
- Flask (installed from `requirements.txt`)
- SQLite ships with Python, so there is no separate database server to install

## Setup and Run

**macOS / Linux**
```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python init_db.py
.venv/bin/python app.py
```

**Windows**
```
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
.venv\Scripts\python init_db.py
.venv\Scripts\python app.py
```

Open http://localhost:5001 and sign in with username `gmorales` and password `library123`. Every sample staff account uses the password `library123`.

Run `init_db.py` again at any time to reset the database to the sample data.

## Configuration

- **Database location:** `library.db` in the project folder. `dao/db.py` and `init_db.py` find it relative to their own location, so no absolute path needs to be set, and the project runs from any folder on any computer.
- **Permissions:** no special permissions are needed. The project folder only needs to be writable so `init_db.py` can create `library.db`. Scripts are run with `python`, so no file needs execute permission.
- **Port:** the app runs on port 5001, set in `app.py` (macOS uses port 5000 for AirPlay).
- **Secret key:** Flask's session key comes from the `SECRET_KEY` environment variable, with a development default if it isn't set.
- **No database server or login needed:** SQLite is a single file, accessed through Python's built-in `sqlite3` module.

## Database Connection

`dao/db.py` opens `library.db` in the project folder with Python's `sqlite3` module. Every connection turns on `PRAGMA foreign_keys = ON` so foreign key rules are enforced. All queries use `?` placeholders to prevent SQL injection. Checkout, return and loan deletion each run as a single transaction that is rolled back on error.

## Schema

All tables are in BCNF and no column allows NULL.

- **Books**(BookID, Title, Author, Genre, ISBN *unique*, Status)
- **Members**(MemberID, Name, Email *unique*, Phone, JoinDate)
- **Staff**(StaffID, Name, Username *unique*, PasswordHash)
- **BorrowRecords**(RecordID, BookID → Books, MemberID → Members, StaffID → Staff, CheckoutDate, DueDate)
- **Returns**(RecordID → BorrowRecords, ReturnDate)
- **Fines**(RecordID → Returns, Amount, Paid)

Returns and Fines are separate tables so no column is ever NULL: a Returns row exists only once a book is returned, and a Fines row only when it was returned late ($0.25 per day). Deleting a book or member that has borrowing history is blocked by a foreign key constraint. See `docs/er-diagram.pdf`.

## Features

| Feature | SQL operations |
|---|---|
| Staff sign-in (hashed passwords) | SELECT |
| Dashboard totals and overdue loans | SELECT with aggregates |
| Search, add, edit, delete books | SELECT, INSERT, UPDATE, DELETE |
| Search, add, edit, delete members; view a member's borrowing history | SELECT with JOINs, INSERT, UPDATE, DELETE |
| Check out a book | INSERT + UPDATE in one transaction |
| Return a book (adds a fine if late) | INSERT + INSERT + UPDATE in one transaction |
| Change a due date, delete a loan | UPDATE, DELETE (cascades to return and fine) |
| Mark fines paid or waive them | UPDATE, DELETE |
| Manage staff accounts | SELECT, INSERT, UPDATE, DELETE |

## Troubleshooting

| Problem | Fix |
|---|---|
| `Database not found` | Run `init_db.py` first. `library.db` is not stored in Git. |
| `Address already in use` / port 5001 busy | Another copy of the app is running. Stop it with Ctrl+C. |
| `ModuleNotFoundError: flask` | Use the `.venv` Python shown above, or rerun the pip install step. |