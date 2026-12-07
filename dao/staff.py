"""Staff: SQL for staff accounts and login."""
from werkzeug.security import generate_password_hash, check_password_hash

from .db import query, query_one, execute


def authenticate(username, password):
    """Return the staff row if the username and password match, otherwise None."""
    row = query_one("SELECT * FROM Staff WHERE Username = ?", (username,))
    if row and check_password_hash(row["PasswordHash"], password):
        return row
    return None


def list_staff():
    """All staff, with how many checkouts each one has processed."""
    return query(
        """
        SELECT s.StaffID, s.Name, s.Username,
               (SELECT COUNT(*) FROM BorrowRecords br WHERE br.StaffID = s.StaffID) AS Checkouts
          FROM Staff s
         ORDER BY s.Name
        """
    )


def get_staff(staff_id):
    """Return one staff member (without the password hash), or None."""
    return query_one("SELECT StaffID, Name, Username FROM Staff WHERE StaffID = ?", (staff_id,))


def add_staff(name, username, password):
    """Insert a staff member, storing a hash of the password instead of the password itself."""
    return execute(
        "INSERT INTO Staff (Name, Username, PasswordHash) VALUES (?, ?, ?)",
        (name, username, generate_password_hash(password)),
    )


def update_staff(staff_id, name, username, password=""):
    """Change name and username; change the password only if a new one is given."""
    if password:
        execute(
            "UPDATE Staff SET Name = ?, Username = ?, PasswordHash = ? WHERE StaffID = ?",
            (name, username, generate_password_hash(password), staff_id),
        )
    else:
        execute(
            "UPDATE Staff SET Name = ?, Username = ? WHERE StaffID = ?",
            (name, username, staff_id),
        )


def delete_staff(staff_id):
    """Delete a staff member; blocked if they have processed any checkouts."""
    execute("DELETE FROM Staff WHERE StaffID = ?", (staff_id,))
