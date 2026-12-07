"""Loans: checkout, return and fines. Multi-step changes run in one transaction."""
from datetime import date

from .db import get_connection, query, query_one, execute

FINE_PER_DAY = 0.25
LOAN_DAYS = 14

LOAN_SELECT = """
    SELECT br.RecordID, br.BookID, br.MemberID, br.StaffID,
           br.CheckoutDate, br.DueDate,
           b.Title, m.Name AS MemberName, s.Name AS StaffName,
           r.ReturnDate, f.Amount AS FineAmount, f.Paid
      FROM BorrowRecords br
      JOIN Books b        ON b.BookID   = br.BookID
      JOIN Members m      ON m.MemberID = br.MemberID
      JOIN Staff s        ON s.StaffID  = br.StaffID
      LEFT JOIN Returns r ON r.RecordID = br.RecordID
      LEFT JOIN Fines f   ON f.RecordID = br.RecordID
"""


def list_loans(view="active", search=""):
    """view is 'active', 'overdue', 'returned' or 'all'."""
    like = f"%{search}%"
    where = ["(b.Title LIKE ? OR m.Name LIKE ?)"]
    params = [like, like]
    if view == "active":
        where.append("r.RecordID IS NULL")
    elif view == "overdue":
        where.append("r.RecordID IS NULL AND br.DueDate < ?")
        params.append(date.today().isoformat())
    elif view == "returned":
        where.append("r.RecordID IS NOT NULL")
    sql = LOAN_SELECT + " WHERE " + " AND ".join(where) + " ORDER BY br.CheckoutDate DESC"
    return query(sql, params)


def get_loan(record_id):
    """Return one borrow record with its book, member, staff, return and fine details."""
    return query_one(LOAN_SELECT + " WHERE br.RecordID = ?", (record_id,))


def checkout(book_id, member_id, staff_id, checkout_date, due_date):
    """Add a borrow record and mark the book checked out, all or nothing."""
    conn = get_connection()
    try:
        book = conn.execute("SELECT Status FROM Books WHERE BookID = ?", (book_id,)).fetchone()
        if book is None:
            raise ValueError("That book does not exist.")
        if book["Status"] != "Available":
            raise ValueError("That book is already checked out.")
        cur = conn.execute(
            """INSERT INTO BorrowRecords (BookID, MemberID, StaffID, CheckoutDate, DueDate)
               VALUES (?, ?, ?, ?, ?)""",
            (book_id, member_id, staff_id, checkout_date, due_date),
        )
        conn.execute("UPDATE Books SET Status = 'Checked Out' WHERE BookID = ?", (book_id,))
        conn.commit()
        return cur.lastrowid
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def calculate_fine(due_date, return_date):
    """$0.25 for each day after the due date; 0 if on time."""
    days_late = (date.fromisoformat(return_date) - date.fromisoformat(due_date)).days
    return round(max(days_late, 0) * FINE_PER_DAY, 2)


def return_book(record_id, return_date):
    """Record a return, add a fine if late, and mark the book available. Returns the fine."""
    conn = get_connection()
    try:
        loan = conn.execute(
            """SELECT br.BookID, br.CheckoutDate, br.DueDate, r.RecordID AS Returned
                 FROM BorrowRecords br LEFT JOIN Returns r ON r.RecordID = br.RecordID
                WHERE br.RecordID = ?""",
            (record_id,),
        ).fetchone()
        if loan is None:
            raise ValueError("That borrow record does not exist.")
        if loan["Returned"] is not None:
            raise ValueError("That book has already been returned.")
        if return_date < loan["CheckoutDate"]:
            raise ValueError("Return date cannot be before the checkout date.")

        conn.execute("INSERT INTO Returns (RecordID, ReturnDate) VALUES (?, ?)", (record_id, return_date))
        fine = calculate_fine(loan["DueDate"], return_date)
        if fine > 0:
            conn.execute("INSERT INTO Fines (RecordID, Amount, Paid) VALUES (?, ?, 0)", (record_id, fine))
        conn.execute("UPDATE Books SET Status = 'Available' WHERE BookID = ?", (loan["BookID"],))
        conn.commit()
        return fine
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def update_due_date(record_id, due_date):
    """Change the due date of a borrow record."""
    execute("UPDATE BorrowRecords SET DueDate = ? WHERE RecordID = ?", (due_date, record_id))


def delete_loan(record_id):
    """Delete a borrow record; its return and fine go with it. Frees the book if it was still out."""
    conn = get_connection()
    try:
        loan = conn.execute(
            """SELECT br.BookID, r.RecordID AS Returned
                 FROM BorrowRecords br LEFT JOIN Returns r ON r.RecordID = br.RecordID
                WHERE br.RecordID = ?""",
            (record_id,),
        ).fetchone()
        if loan is None:
            raise ValueError("That borrow record does not exist.")
        conn.execute("DELETE FROM BorrowRecords WHERE RecordID = ?", (record_id,))
        if loan["Returned"] is None:
            conn.execute("UPDATE Books SET Status = 'Available' WHERE BookID = ?", (loan["BookID"],))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def list_fines(view="unpaid"):
    """view is 'unpaid', 'paid' or 'all'."""
    sql = """
        SELECT f.RecordID, f.Amount, f.Paid, b.Title, m.MemberID, m.Name AS MemberName,
               br.DueDate, r.ReturnDate
          FROM Fines f
          JOIN Returns r        ON r.RecordID  = f.RecordID
          JOIN BorrowRecords br ON br.RecordID = f.RecordID
          JOIN Books b          ON b.BookID    = br.BookID
          JOIN Members m        ON m.MemberID  = br.MemberID
    """
    if view == "unpaid":
        sql += " WHERE f.Paid = 0"
    elif view == "paid":
        sql += " WHERE f.Paid = 1"
    return query(sql + " ORDER BY r.ReturnDate DESC")


def set_fine_paid(record_id, paid):
    """Mark a fine as paid (1) or unpaid (0)."""
    execute("UPDATE Fines SET Paid = ? WHERE RecordID = ?", (1 if paid else 0, record_id))


def delete_fine(record_id):
    """Waive a fine by deleting it."""
    execute("DELETE FROM Fines WHERE RecordID = ?", (record_id,))


def dashboard_stats():
    """The numbers on the dashboard cards."""
    today = date.today().isoformat()
    row = query_one(
        """
        SELECT (SELECT COUNT(*) FROM Books) AS Books,
               (SELECT COUNT(*) FROM Books WHERE Status = 'Checked Out') AS CheckedOut,
               (SELECT COUNT(*) FROM Members) AS Members,
               (SELECT COUNT(*) FROM BorrowRecords br
                 WHERE br.RecordID NOT IN (SELECT RecordID FROM Returns)
                   AND br.DueDate < ?) AS Overdue,
               (SELECT COALESCE(SUM(Amount), 0) FROM Fines WHERE Paid = 0) AS UnpaidFines
        """,
        (today,),
    )
    return dict(row)
