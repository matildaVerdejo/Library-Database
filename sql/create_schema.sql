-- Library Management System - schema (SQLite)
-- Relations in BCNF: in each table, the only non-trivial functional
--                    dependencies have a candidate key on the left side.
-- No column allows NULL.

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS Fines;
DROP TABLE IF EXISTS Returns;
DROP TABLE IF EXISTS BorrowRecords;
DROP TABLE IF EXISTS Staff;
DROP TABLE IF EXISTS Members;
DROP TABLE IF EXISTS Books;

-- one row per book, unique ISBN, BookID, ISBN both candidate keys
CREATE TABLE Books (
    BookID   INTEGER PRIMARY KEY AUTOINCREMENT,
    Title    TEXT    NOT NULL,
    Author   TEXT    NOT NULL,
    Genre    TEXT    NOT NULL,
    ISBN     TEXT    NOT NULL UNIQUE,
    Status   TEXT    NOT NULL DEFAULT 'Available'
             CHECK (Status IN ('Available', 'Checked Out'))
);

CREATE TABLE Members (
    MemberID INTEGER PRIMARY KEY AUTOINCREMENT,
    Name     TEXT    NOT NULL,
    Email    TEXT    NOT NULL UNIQUE,
    Phone    TEXT    NOT NULL,
    JoinDate TEXT    NOT NULL CHECK (date(JoinDate) IS NOT NULL)
);

CREATE TABLE Staff (
    StaffID      INTEGER PRIMARY KEY AUTOINCREMENT,
    Name         TEXT    NOT NULL,
    Username     TEXT    NOT NULL UNIQUE,
    PasswordHash TEXT    NOT NULL
);

-- one row per checkout
-- book, member or staff member appearing in aborrow record cannot be deleted 
-- (ON DELETE RESTRICT keeps history intact)
CREATE TABLE BorrowRecords (
    RecordID     INTEGER PRIMARY KEY AUTOINCREMENT,
    BookID       INTEGER NOT NULL REFERENCES Books(BookID)     ON DELETE RESTRICT,
    MemberID     INTEGER NOT NULL REFERENCES Members(MemberID) ON DELETE RESTRICT,
    StaffID      INTEGER NOT NULL REFERENCES Staff(StaffID)    ON DELETE RESTRICT,
    CheckoutDate TEXT    NOT NULL CHECK (date(CheckoutDate) IS NOT NULL),
    DueDate      TEXT    NOT NULL CHECK (date(DueDate) IS NOT NULL),
    CHECK (DueDate >= CheckoutDate)
);

-- row exists only once book is back, so ReturnDate never NULL
CREATE TABLE Returns (
    RecordID   INTEGER PRIMARY KEY
               REFERENCES BorrowRecords(RecordID) ON DELETE CASCADE,
    ReturnDate TEXT    NOT NULL CHECK (date(ReturnDate) IS NOT NULL)
);

-- row exists only when book was returned late, so Amount never NULL
CREATE TABLE Fines (
    RecordID INTEGER PRIMARY KEY
             REFERENCES Returns(RecordID) ON DELETE CASCADE,
    Amount   REAL    NOT NULL CHECK (Amount > 0),
    Paid     INTEGER NOT NULL DEFAULT 0 CHECK (Paid IN (0, 1))
);

CREATE INDEX idx_borrow_book   ON BorrowRecords(BookID);
CREATE INDEX idx_borrow_member ON BorrowRecords(MemberID);
