"""Presentation layer: Flask routes read form input, call dao/ layer, render HTML"""
import os
import sqlite3
from datetime import date, timedelta
from functools import wraps

from flask import Flask, flash, redirect, render_template, request, session, url_for

from dao import books, loans, members, staff

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-change-me")


# helper methods

def login_required(view):
    """Redirect to the login page unless a staff member is signed in."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        """Check the session before running the page; send signed-out visitors to login."""
        if "staff_id" not in session:
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


def form_fields(*names):
    """Read required form fields; return (values, error). No field may be blank (no NULLs)."""
    values = {n: request.form.get(n, "").strip() for n in names}
    missing = [n for n, v in values.items() if not v]
    if missing:
        return values, "Please fill in every field."
    return values, None


def valid_date(value):
    """Return True if the text is a valid YYYY-MM-DD date."""
    try:
        date.fromisoformat(value)
        return True
    except ValueError:
        return False


def friendly_db_error(err):
    """Turn a SQLite constraint error into a message staff can understand."""
    msg = str(err)
    if "UNIQUE" in msg:
        return "value already used by another record (must be unique)."
    if "FOREIGN KEY" in msg:
        return "record can't be deleted because borrow records refer to it."
    if "CHECK" in msg:
        return "one of the values isn't allowed (check dates and amounts)."
    return "database error: " + msg


@app.template_filter("days_late")
def days_late(due_date):
    """days between due date and today (0 if not late yet)."""
    return max((date.today() - date.fromisoformat(due_date)).days, 0)


@app.context_processor
def inject_globals():
    """Make today's date and the signed-in staff name available to every page."""
    return {"today": date.today().isoformat(), "current_staff": session.get("staff_name")}


# ---------- auth ----------

@app.route("/login", methods=["GET", "POST"])
def login():
    """Check username and password and start a session."""
    if request.method == "POST":
        user = staff.authenticate(request.form.get("username", "").strip(), request.form.get("password", ""))
        if user:
            session.clear()
            session["staff_id"] = user["StaffID"]
            session["staff_name"] = user["Name"]
            nxt = request.args.get("next", "")
            return redirect(nxt if nxt.startswith("/") and not nxt.startswith("//") else url_for("dashboard"))
        flash("wrong username or password.", "error")
    return render_template("login.html")


@app.route("/logout")
def logout():
    """End the session and return to the login page."""
    session.clear()
    return redirect(url_for("login"))


@app.route("/")
@login_required
def dashboard():
    """Show totals and the list of overdue loans."""
    return render_template(
        "dashboard.html",
        stats=loans.dashboard_stats(),
        overdue=loans.list_loans("overdue"),
    )


# ---------- books ----------

@app.route("/books")
@login_required
def book_list():
    """Search and list books, optionally filtered by status."""
    q, status = request.args.get("q", ""), request.args.get("status", "")
    return render_template("books.html", books=books.list_books(q, status), q=q, status=status)


@app.route("/books/new", methods=["GET", "POST"])
@app.route("/books/<int:book_id>/edit", methods=["GET", "POST"])
@login_required
def book_form(book_id=None):
    """Add a new book or edit an existing one."""
    book = books.get_book(book_id) if book_id else None
    if book_id and book is None:
        flash("book not found.", "error")
        return redirect(url_for("book_list"))
    if request.method == "POST":
        v, err = form_fields("Title", "Author", "Genre", "ISBN")
        if not err:
            try:
                if book_id:
                    books.update_book(book_id, v["Title"], v["Author"], v["Genre"], v["ISBN"])
                    flash(f"Updated “{v['Title']}”.", "ok")
                else:
                    books.add_book(v["Title"], v["Author"], v["Genre"], v["ISBN"])
                    flash(f"Added “{v['Title']}”.", "ok")
                return redirect(url_for("book_list"))
            except sqlite3.IntegrityError as e:
                err = friendly_db_error(e)
        flash(err, "error")
        book = v
    return render_template("book_form.html", book=book, book_id=book_id)


@app.post("/books/<int:book_id>/delete")
@login_required
def book_delete(book_id):
    """Delete a book unless it has borrow history."""
    try:
        books.delete_book(book_id)
        flash("book deleted.", "ok")
    except sqlite3.IntegrityError as e:
        flash(friendly_db_error(e), "error")
    return redirect(url_for("book_list"))


# ---------- members ----------

@app.route("/members")
@login_required
def member_list():
    """Search and list library members."""
    q = request.args.get("q", "")
    return render_template("members.html", members=members.list_members(q), q=q)


@app.route("/members/<int:member_id>")
@login_required
def member_detail(member_id):
    """Show a member's info plus their borrowing history."""
    member = members.get_member(member_id)
    if member is None:
        flash("member not found.", "error")
        return redirect(url_for("member_list"))
    return render_template("member_detail.html", member=member, history=members.member_history(member_id))


@app.route("/members/new", methods=["GET", "POST"])
@app.route("/members/<int:member_id>/edit", methods=["GET", "POST"])
@login_required
def member_form(member_id=None):
    """Add a new member or edit an existing one."""
    member = members.get_member(member_id) if member_id else None
    if member_id and member is None:
        flash("member not found.", "error")
        return redirect(url_for("member_list"))
    if request.method == "POST":
        v, err = form_fields("Name", "Email", "Phone", "JoinDate")
        if not err and not valid_date(v["JoinDate"]):
            err = "join date must be a valid date."
        if not err:
            try:
                if member_id:
                    members.update_member(member_id, v["Name"], v["Email"], v["Phone"], v["JoinDate"])
                    flash(f"Updated {v['Name']}.", "ok")
                    return redirect(url_for("member_detail", member_id=member_id))
                new_id = members.add_member(v["Name"], v["Email"], v["Phone"], v["JoinDate"])
                flash(f"Added {v['Name']}.", "ok")
                return redirect(url_for("member_detail", member_id=new_id))
            except sqlite3.IntegrityError as e:
                err = friendly_db_error(e)
        flash(err, "error")
        member = v
    return render_template("member_form.html", member=member, member_id=member_id)


@app.post("/members/<int:member_id>/delete")
@login_required
def member_delete(member_id):
    """Delete a member unless they have borrow records."""
    try:
        members.delete_member(member_id)
        flash("member deleted.", "ok")
    except sqlite3.IntegrityError as e:
        flash(friendly_db_error(e), "error")
        return redirect(url_for("member_detail", member_id=member_id))
    return redirect(url_for("member_list"))


# ---------- loans (borrow records) ----------

@app.route("/loans")
@login_required
def loan_list():
    """List loans by view (active, overdue, returned, all)."""
    view, q = request.args.get("view", "active"), request.args.get("q", "")
    return render_template("loans.html", loans=loans.list_loans(view, q), view=view, q=q)


@app.route("/loans/checkout", methods=["GET", "POST"])
@login_required
def checkout():
    """Check out a book to a member."""
    form = {
        "BookID": request.args.get("book_id", ""),
        "MemberID": request.args.get("member_id", ""),
        "CheckoutDate": date.today().isoformat(),
        "DueDate": (date.today() + timedelta(days=loans.LOAN_DAYS)).isoformat(),
    }
    if request.method == "POST":
        form, err = form_fields("BookID", "MemberID", "CheckoutDate", "DueDate")
        if not err and not (valid_date(form["CheckoutDate"]) and valid_date(form["DueDate"])):
            err = "please enter valid dates."
        if not err and form["DueDate"] < form["CheckoutDate"]:
            err = "due date can't be before checkout date."
        if not err:
            try:
                loans.checkout(int(form["BookID"]), int(form["MemberID"]), session["staff_id"],
                               form["CheckoutDate"], form["DueDate"])
                flash("book checked out.", "ok")
                return redirect(url_for("loan_list"))
            except (ValueError, sqlite3.IntegrityError) as e:
                err = str(e) if isinstance(e, ValueError) else friendly_db_error(e)
        flash(err, "error")
    return render_template("checkout.html", form=form,
                           books=books.available_books(), members=members.all_members())


@app.route("/loans/<int:record_id>", methods=["GET", "POST"])
@login_required
def loan_detail(record_id):
    """Show a loan and let staff change its due date."""
    loan = loans.get_loan(record_id)
    if loan is None:
        flash("borrow record not found.", "error")
        return redirect(url_for("loan_list"))
    if request.method == "POST":  # edit due date
        due = request.form.get("DueDate", "").strip()
        if not valid_date(due) or due < loan["CheckoutDate"]:
            flash("due date must be a valid date on or after the checkout date.", "error")
        else:
            loans.update_due_date(record_id, due)
            flash("due date updated.", "ok")
        return redirect(url_for("loan_detail", record_id=record_id))
    return render_template("loan_detail.html", loan=loan,
                           fine_preview=loans.calculate_fine(loan["DueDate"], date.today().isoformat()))


@app.post("/loans/<int:record_id>/return")
@login_required
def loan_return(record_id):
    """Return a book, adding a fine if it is late."""
    return_date = request.form.get("ReturnDate", "").strip() or date.today().isoformat()
    if not valid_date(return_date):
        flash("please enter a valid return date.", "error")
        return redirect(url_for("loan_detail", record_id=record_id))
    try:
        fine = loans.return_book(record_id, return_date)
        flash(f"book returned. late fine: ${fine:.2f}" if fine else "book returned on time.", "ok")
    except ValueError as e:
        flash(str(e), "error")
    return redirect(url_for("loan_detail", record_id=record_id))


@app.post("/loans/<int:record_id>/delete")
@login_required
def loan_delete(record_id):
    """Delete a borrow record."""
    try:
        loans.delete_loan(record_id)
        flash("borrow record deleted.", "ok")
    except ValueError as e:
        flash(str(e), "error")
    return redirect(url_for("loan_list", view="all"))


# ---------- fines ----------

@app.route("/fines")
@login_required
def fine_list():
    """List fines (unpaid by default)."""
    view = request.args.get("view", "unpaid")
    return render_template("fines.html", fines=loans.list_fines(view), view=view)


@app.post("/fines/<int:record_id>/paid")
@login_required
def fine_paid(record_id):
    """Mark a fine paid or unpaid."""
    paid = request.form.get("paid") == "1"
    loans.set_fine_paid(record_id, paid)
    flash("fine marked as paid." if paid else "fine marked as unpaid.", "ok")
    return redirect(request.referrer or url_for("fine_list"))


@app.post("/fines/<int:record_id>/delete")
@login_required
def fine_delete(record_id):
    """Waive (delete) a fine."""
    loans.delete_fine(record_id)
    flash("fine waived (deleted).", "ok")
    return redirect(request.referrer or url_for("fine_list"))


# ---------- staff ----------

@app.route("/staff")
@login_required
def staff_list():
    """List staff members."""
    return render_template("staff.html", staff=staff.list_staff())


@app.route("/staff/new", methods=["GET", "POST"])
@app.route("/staff/<int:staff_id>/edit", methods=["GET", "POST"])
@login_required
def staff_form(staff_id=None):
    """Add a new staff member or edit an existing one."""
    person = staff.get_staff(staff_id) if staff_id else None
    if staff_id and person is None:
        flash("staff member not found.", "error")
        return redirect(url_for("staff_list"))
    if request.method == "POST":
        v, err = form_fields("Name", "Username")
        password = request.form.get("Password", "")
        if not err and not staff_id and len(password) < 8:
            err = "password must be at least 8 characters."
        if not err and staff_id and password and len(password) < 8:
            err = "new password must be at least 8 characters."
        if not err:
            try:
                if staff_id:
                    staff.update_staff(staff_id, v["Name"], v["Username"], password)
                    if staff_id == session["staff_id"]:
                        session["staff_name"] = v["Name"]
                    flash(f"Updated {v['Name']}.", "ok")
                else:
                    staff.add_staff(v["Name"], v["Username"], password)
                    flash(f"Added {v['Name']}.", "ok")
                return redirect(url_for("staff_list"))
            except sqlite3.IntegrityError as e:
                err = friendly_db_error(e)
        flash(err, "error")
        person = v
    return render_template("staff_form.html", person=person, staff_id=staff_id)


@app.post("/staff/<int:staff_id>/delete")
@login_required
def staff_delete(staff_id):
    """Delete a staff member (not yourself, and not if they made loans)."""
    if staff_id == session["staff_id"]:
        flash("can't delete your own account while signed in.", "error")
        return redirect(url_for("staff_list"))
    try:
        staff.delete_staff(staff_id)
        flash("staff member deleted.", "ok")
    except sqlite3.IntegrityError as e:
        flash(friendly_db_error(e), "error")
    return redirect(url_for("staff_list"))


if __name__ == "__main__":
    # Port 5001 because macOS uses 5000 for AirPlay.
    app.run(debug=True, port=5001)
