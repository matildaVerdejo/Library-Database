# Data Layer Test Plan and Results

## Approach

Each test calls the same `dao/` functions the web pages use, from the terminal, on a freshly reset database (`.venv/bin/python init_db.py`). All 10 tests passed. The main flows were then repeated by hand in the browser with matching results.

## Results

| # | Test case | Expected result | Actual result | Pass |
|---|---|---|---|---|
| 1 | Build database with `init_db.py` | 20 / 15 / 15 / 25 / 18 / 15 rows | Same counts | Yes |
| 2 | No NULL values in any column | 0 in all six tables | 0 in all six | Yes |
| 3 | Database connection | 20 books; book 1 returned | 20; To Kill a Mockingbird | Yes |
| 4 | Books: search, INSERT, UPDATE, DELETE | "orwell" finds 1984; book added, edited, deleted | ['1984']; BookID 21 added, renamed, then None | Yes |
| 5 | Members: list, history, INSERT, UPDATE, DELETE | 15 members; history joins loans, returns, fines | 15; member 1 shows 2 loans; MemberID 16 added, edited, deleted | Yes |
| 6 | Constraints block bad data | 2 FOREIGN KEY and 2 UNIQUE errors | All 4 blocked | Yes |
| 7 | Staff login and password change | Right password accepted, wrong rejected; old password fails after change | True / True; old False, new True | Yes |
| 8 | Loan lists, fines, dashboard | 7 active, 18 returned, 25 total; 10 days late = $2.50 | Same; overdue 4; unpaid fines $11.25 | Yes |
| 9 | Checkout and return transactions | Status changes; second checkout and second return blocked | Record 26; both repeats blocked; $2.50 fine | Yes |
| 10 | Missing database | Clear error telling the user to run init_db.py | FileNotFoundError with that message | Yes |

## How to rerun

Reset the data first:

```bash
.venv/bin/python init_db.py
```

Example (Test 6, constraints):

```bash
.venv/bin/python -c "
import sqlite3
from dao import books, members
for label, action in [
    ('Delete a book with borrow history', lambda: books.delete_book(1)),
    ('Delete a member with borrow history', lambda: members.delete_member(1)),
    ('Add a book with a duplicate ISBN', lambda: books.add_book('Dup', 'A', 'G', books.get_book(1)['ISBN'])),
    ('Add a member with a duplicate email', lambda: members.add_member('Dup', members.get_member(1)['Email'], '1', '2026-12-06')),
]:
    try: action(); print(label, '-> ALLOWED (problem!)')
    except sqlite3.IntegrityError as e: print(label, '-> BLOCKED:', e)
"
```

Run `init_db.py` again afterwards to restore the sample data.