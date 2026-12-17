#!/usr/bin/env python3
"""
Cloud-Based Expense Tracker
Student: GOWDA KRISHNAKUMAR MANJAPPA (USN: 4MH24CA016, Sl. No. 17)
Course: Cloud Computing (M23BCS505B) - MIT Mysore
Zero-dependency Python 3 REST API + SQLite persistent storage for Ubuntu VM (OpenStack DevStack).
"""

import json
import os
import sqlite3
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("EXPENSE_DB_PATH", os.path.join(BASE_DIR, "expense_tracker.db"))
STATIC_DIR = os.path.join(BASE_DIR, "static")

DEFAULT_CATEGORIES = [
    ("Food & Dining", "#2563eb", "Meals, groceries, coffee, and dining out"),
    ("Cloud & Hosting", "#0d9488", "OpenStack instances, domains, and cloud storage"),
    ("Transport & Fuel", "#d97706", "Commute, fuel, cab fares, and transit passes"),
    ("Utilities & Internet", "#7c3aed", "Electricity, broadband fiber, and mobile bills"),
    ("Office & Supplies", "#db2777", "Stationery, hardware accessories, and books"),
    ("Healthcare", "#059669", "Pharmacy, clinic visits, and wellness"),
]


def get_connection(db_path=DB_PATH):
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path=DB_PATH):
    conn = get_connection(db_path)
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS categories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            color TEXT NOT NULL DEFAULT '#2563eb',
            description TEXT DEFAULT '',
            created_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            amount REAL NOT NULL CHECK(amount > 0),
            expense_date TEXT NOT NULL,
            payment_mode TEXT NOT NULL DEFAULT 'UPI',
            notes TEXT DEFAULT '',
            created_at TEXT NOT NULL,
            FOREIGN KEY (category_id) REFERENCES categories(id) ON DELETE RESTRICT
        );
        """
    )
    existing = conn.execute("SELECT COUNT(*) AS cnt FROM categories").fetchone()["cnt"]
    if existing == 0:
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        conn.executemany(
            "INSERT INTO categories (name, color, description, created_at) VALUES (?, ?, ?, ?)",
            [(name, color, desc, now_str) for name, color, desc in DEFAULT_CATEGORIES],
        )
    conn.commit()
    conn.close()


def create_category_logic(db_path, name, color="#2563eb", description=""):
    clean_name = (name or "").strip()
    if not clean_name:
        raise ValueError("Category name is required.")
    if len(clean_name) > 50:
        raise ValueError("Category name must be 50 characters or fewer.")
    clean_color = (color or "#2563eb").strip()
    if not clean_color.startswith("#") or len(clean_color) not in (4, 7):
        clean_color = "#2563eb"
    conn = get_connection(db_path)
    dup = conn.execute(
        "SELECT id FROM categories WHERE LOWER(name) = LOWER(?)", (clean_name,)
    ).fetchone()
    if dup is not None:
        conn.close()
        raise ValueError(f"Category '{clean_name}' already exists.")
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cur = conn.execute(
        "INSERT INTO categories (name, color, description, created_at) VALUES (?, ?, ?, ?)",
        (clean_name, clean_color, (description or "").strip(), now_str),
    )
    cat_id = cur.lastrowid
    conn.commit()
    conn.close()
    return {"id": cat_id, "name": clean_name, "color": clean_color}


def add_expense_logic(db_path, category_id, title, amount, expense_date, payment_mode="UPI", notes=""):
    try:
        cat_id = int(category_id)
    except (TypeError, ValueError):
        raise ValueError("Valid expense category is required.")

    clean_title = (title or "").strip()
    if not clean_title:
        raise ValueError("Expense description/title is required.")

    try:
        amt = round(float(amount), 2)
    except (TypeError, ValueError):
        raise ValueError("Amount must be a valid number.")
    if amt <= 0:
        raise ValueError("Expense amount must be greater than zero.")

    clean_date = (expense_date or "").strip()
    try:
        datetime.strptime(clean_date, "%Y-%m-%d")
    except ValueError:
        raise ValueError("Expense date must be in YYYY-MM-DD format.")

    clean_mode = (payment_mode or "UPI").strip() or "UPI"
    clean_notes = (notes or "").strip()

    conn = get_connection(db_path)
    cat = conn.execute("SELECT id, name FROM categories WHERE id = ?", (cat_id,)).fetchone()
    if cat is None:
        conn.close()
        raise ValueError("Selected category does not exist.")

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cur = conn.execute(
        """
        INSERT INTO expenses (category_id, title, amount, expense_date, payment_mode, notes, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (cat_id, clean_title, amt, clean_date, clean_mode, clean_notes, now_str),
    )
    exp_id = cur.lastrowid
    conn.commit()
    conn.close()
    return {
        "id": exp_id,
        "category_id": cat_id,
        "category_name": cat["name"],
        "title": clean_title,
        "amount": amt,
        "expense_date": clean_date,
    }


def delete_expense_logic(db_path, expense_id):
    try:
        exp_id = int(expense_id)
    except (TypeError, ValueError):
        raise ValueError("Invalid expense ID.")
    conn = get_connection(db_path)
    row = conn.execute("SELECT id FROM expenses WHERE id = ?", (exp_id,)).fetchone()
    if row is None:
        conn.close()
        raise ValueError("Expense record not found.")
    conn.execute("DELETE FROM expenses WHERE id = ?", (exp_id,))
    conn.commit()
    conn.close()
    return {"deleted_id": exp_id}


def get_dashboard_state(db_path=DB_PATH, filter_category_id=None):
    conn = get_connection(db_path)
    categories = [
        dict(r)
        for r in conn.execute(
            "SELECT id, name, color, description, created_at FROM categories ORDER BY id ASC"
        ).fetchall()
    ]

    summary_rows = conn.execute(
        """
        SELECT
            c.id AS category_id,
            c.name AS category_name,
            c.color AS color,
            c.description AS description,
            COUNT(e.id) AS tx_count,
            COALESCE(ROUND(SUM(e.amount), 2), 0.0) AS category_total
        FROM categories c
        LEFT JOIN expenses e ON e.category_id = c.id
        GROUP BY c.id, c.name, c.color, c.description
        ORDER BY category_total DESC, c.id ASC
        """
    ).fetchall()

    overall_row = conn.execute(
        """
        SELECT
            COUNT(id) AS total_transactions,
            COALESCE(ROUND(SUM(amount), 2), 0.0) AS overall_expenditure,
            COALESCE(ROUND(AVG(amount), 2), 0.0) AS average_expense
        FROM expenses
        """
    ).fetchone()

    overall_exp = float(overall_row["overall_expenditure"] or 0.0)
    category_summary = []
    for r in summary_rows:
        item = dict(r)
        tot = float(item["category_total"] or 0.0)
        item["share_percent"] = round((tot / overall_exp * 100.0), 1) if overall_exp > 0 else 0.0
        category_summary.append(item)

    if filter_category_id:
        tx_rows = conn.execute(
            """
            SELECT
                e.id, e.category_id, c.name AS category_name, c.color AS category_color,
                e.title, e.amount, e.expense_date, e.payment_mode, e.notes, e.created_at
            FROM expenses e
            JOIN categories c ON c.id = e.category_id
            WHERE e.category_id = ?
            ORDER BY e.expense_date DESC, e.id DESC
            """,
            (int(filter_category_id),),
        ).fetchall()
    else:
        tx_rows = conn.execute(
            """
            SELECT
                e.id, e.category_id, c.name AS category_name, c.color AS category_color,
                e.title, e.amount, e.expense_date, e.payment_mode, e.notes, e.created_at
            FROM expenses e
            JOIN categories c ON c.id = e.category_id
            ORDER BY e.expense_date DESC, e.id DESC
            """
        ).fetchall()

    expenses = [dict(r) for r in tx_rows]
    conn.close()

    top_category = category_summary[0]["category_name"] if (category_summary and overall_exp > 0) else "N/A"
    return {
        "categories": categories,
        "category_summary": category_summary,
        "expenses": expenses,
        "metrics": {
            "overall_expenditure": overall_exp,
            "total_transactions": int(overall_row["total_transactions"] or 0),
            "average_expense": float(overall_row["average_expense"] or 0.0),
            "active_categories": len(categories),
            "top_category": top_category,
        },
    }


class ExpenseTrackerHandler(BaseHTTPRequestHandler):
    def _send_json(self, payload, status=200):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _serve_index(self):
        index_path = os.path.join(STATIC_DIR, "index.html")
        with open(index_path, "rb") as f:
            content = f.read()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def _read_json_body(self):
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length > 0 else b"{}"
        return json.loads(raw.decode("utf-8"))

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path in ("/", "/index.html"):
            self._serve_index()
        elif parsed.path == "/api/state":
            state = get_dashboard_state(DB_PATH)
            self._send_json(state, 200)
        elif parsed.path == "/api/health":
            self._send_json({"status": "ok", "db": os.path.basename(DB_PATH)}, 200)
        else:
            self._send_json({"error": "Endpoint not found"}, 404)

    def do_POST(self):
        parsed = urlparse(self.path)
        try:
            data = self._read_json_body()
            if parsed.path == "/api/categories":
                created = create_category_logic(
                    DB_PATH,
                    name=data.get("name"),
                    color=data.get("color", "#2563eb"),
                    description=data.get("description", ""),
                )
                self._send_json({"message": f"Category '{created['name']}' created.", "category": created}, 200)
            elif parsed.path == "/api/expenses":
                created = add_expense_logic(
                    DB_PATH,
                    category_id=data.get("category_id"),
                    title=data.get("title"),
                    amount=data.get("amount"),
                    expense_date=data.get("expense_date"),
                    payment_mode=data.get("payment_mode", "UPI"),
                    notes=data.get("notes", ""),
                )
                self._send_json(
                    {
                        "message": f"Expense '{created['title']}' (INR {created['amount']:.2f}) recorded.",
                        "expense": created,
                    },
                    200,
                )
            elif parsed.path == "/api/expenses/delete":
                res = delete_expense_logic(DB_PATH, expense_id=data.get("id"))
                self._send_json({"message": f"Expense #{res['deleted_id']} deleted.", "result": res}, 200)
            else:
                self._send_json({"error": "Endpoint not found"}, 404)
        except ValueError as err:
            self._send_json({"error": str(err)}, 400)
        except Exception as exc:
            self._send_json({"error": f"Server error: {exc}"}, 500)


def run_server():
    init_db(DB_PATH)
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "8080"))
    server = ThreadingHTTPServer((host, port), ExpenseTrackerHandler)
    print(f"Cloud-Based Expense Tracker running at http://localhost:{port}")
    print("Press Ctrl+C to stop the server.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server cleanly.")
        server.server_close()


if __name__ == "__main__":
    run_server()
