"""Books: SQL for searching, adding, editing and deleting books."""
from .db import query, query_one, execute


def list_books(search="", status=""):
    """Books whose title, author, genre or ISBN contains the search text."""
    like = f"%{search}%"
    sql = """SELECT * FROM Books
             WHERE (Title LIKE ? OR Author LIKE ? OR Genre LIKE ? OR ISBN LIKE ?)"""
    params = [like, like, like, like]
    if status:
        sql += " AND Status = ?"
        params.append(status)
    return query(sql + " ORDER BY Title", params)


def get_book(book_id):
    return query_one("SELECT * FROM Books WHERE BookID = ?", (book_id,))


def available_books():
    """Books that can be checked out right now (used by the checkout form)."""
    return query("SELECT BookID, Title, Author FROM Books WHERE Status = 'Available' ORDER BY Title")


def add_book(title, author, genre, isbn):
    return execute(
        "INSERT INTO Books (Title, Author, Genre, ISBN, Status) VALUES (?, ?, ?, ?, 'Available')",
        (title, author, genre, isbn),
    )


def update_book(book_id, title, author, genre, isbn):
    # Status isn't edited here; it only changes on checkout and return.
    execute(
        "UPDATE Books SET Title = ?, Author = ?, Genre = ?, ISBN = ? WHERE BookID = ?",
        (title, author, genre, isbn, book_id),
    )


def delete_book(book_id):
    # Fails if the book has borrow history, because of ON DELETE RESTRICT in the schema.
    execute("DELETE FROM Books WHERE BookID = ?", (book_id,))
