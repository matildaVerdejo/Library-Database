"""Members: SQL for searching, adding, editing and deleting library members."""
from .db import query, query_one, execute


def list_members(search=""):
    """Members whose name, email or phone contains the search text,
    with how many books each one has checked out right now."""
    like = f"%{search}%"
    return query(
        """
        SELECT m.*,
               (SELECT COUNT(*) FROM BorrowRecords br
                 WHERE br.MemberID = m.MemberID
                   AND br.RecordID NOT IN (SELECT RecordID FROM Returns)) AS ActiveLoans
          FROM Members m
         WHERE m.Name LIKE ? OR m.Email LIKE ? OR m.Phone LIKE ?
         ORDER BY m.Name
        """,
        (like, like, like),
    )


def get_member(member_id):
    return query_one("SELECT * FROM Members WHERE MemberID = ?", (member_id,))


def all_members():
    """Every member's ID and name, for the dropdown on the checkout form."""
    return query("SELECT MemberID, Name FROM Members ORDER BY Name")


def add_member(name, email, phone, join_date):
    return execute(
        "INSERT INTO Members (Name, Email, Phone, JoinDate) VALUES (?, ?, ?, ?)",
        (name, email, phone, join_date),
    )


def update_member(member_id, name, email, phone, join_date):
    execute(
        "UPDATE Members SET Name = ?, Email = ?, Phone = ?, JoinDate = ? WHERE MemberID = ?",
        (name, email, phone, join_date, member_id),
    )


def delete_member(member_id):
    # Fails if the member has borrow history (ON DELETE RESTRICT in the schema).
    execute("DELETE FROM Members WHERE MemberID = ?", (member_id,))


def member_history(member_id):
    """Every loan for one member, with its return date and fine if there is one."""
    return query(
        """
        SELECT br.RecordID, b.Title, br.CheckoutDate, br.DueDate,
               r.ReturnDate, f.Amount, f.Paid
          FROM BorrowRecords br
          JOIN Books b        ON b.BookID   = br.BookID
          LEFT JOIN Returns r ON r.RecordID = br.RecordID
          LEFT JOIN Fines f   ON f.RecordID = br.RecordID
         WHERE br.MemberID = ?
         ORDER BY br.CheckoutDate DESC
        """,
        (member_id,),
    )
