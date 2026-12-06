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

(Matilda)

## Setup and Run

(Matilda)

## Database Connection

`dao/db.py` opens `library.db` in the project folder with Python's `sqlite3` module. Every connection turns on `PRAGMA foreign_keys = ON` so foreign key rules are enforced. All queries use `?` placeholders to prevent SQL injection. Checkout, return and loan deletion each run as a single transaction that is rolled back on error.

Run `init_db.py` to create the database, and again at any time to reset it to the sample data.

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

(Matilda)

## Troubleshooting

| Problem | Fix |
|---|---|
| `Database not found` | Run `init_db.py` first. `library.db` is not stored in Git. |