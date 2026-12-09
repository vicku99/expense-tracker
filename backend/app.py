import csv
import uuid
from collections import defaultdict
from datetime import date
from pathlib import Path
from threading import Lock

from flask import Flask, jsonify, request, send_from_directory
from pydantic import ValidationError

from schemas import CategoryTotal, Summary, Transaction, TransactionCreate

BASE_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = BASE_DIR.parent / "frontend"
CSV_FILE = BASE_DIR / "transactions.csv"
FIELDS = ["id", "date", "type", "category", "amount", "description"]

app = Flask(__name__, static_folder=None)
file_lock = Lock()  # prevents two requests writing the CSV at the same time


# ---------- Storage helpers ----------

def initialize_file():
    """Create the CSV with a header. Upgrade old files that have no id column."""
    if not CSV_FILE.exists():
        with open(CSV_FILE, "w", newline="", encoding="utf-8") as f:
            csv.DictWriter(f, fieldnames=FIELDS).writeheader()
        return

    with open(CSV_FILE, "r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        has_id = "id" in (reader.fieldnames or [])
        rows = list(reader)
    if not has_id:
        for row in rows:
            row["id"] = uuid.uuid4().hex
        write_rows(rows)


def read_rows() -> list[dict]:
    initialize_file()
    with open(CSV_FILE, "r", newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_rows(rows: list[dict]):
    with open(CSV_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def load_transactions() -> list[Transaction]:
    return [Transaction(**row) for row in read_rows()]


# ---------- Error handling ----------

@app.errorhandler(ValidationError)
def handle_validation_error(err: ValidationError):
    errors = {
        ".".join(str(part) for part in e["loc"]): e["msg"]
        for e in err.errors(include_url=False, include_context=False, include_input=False)
    }
    return jsonify({"error": "Validation failed", "details": errors}), 400


@app.errorhandler(404)
def handle_not_found(_):
    return jsonify({"error": "Not found"}), 404


# ---------- API routes ----------

@app.get("/api/transactions")
def list_transactions():
    with file_lock:
        items = load_transactions()
    items.reverse()  # newest first
    return jsonify([t.model_dump(mode="json") for t in items])


@app.post("/api/transactions")
def create_transaction():
    payload = request.get_json(silent=True)
    if payload is None:
        return jsonify({"error": "Request body must be valid JSON"}), 400

    data = TransactionCreate.model_validate(payload)  # raises ValidationError on bad input
    transaction = Transaction(id=uuid.uuid4().hex, date=date.today(), **data.model_dump())

    row = transaction.model_dump(mode="json")
    row["amount"] = f"{transaction.amount:.2f}"

    with file_lock:
        initialize_file()
        with open(CSV_FILE, "a", newline="", encoding="utf-8") as f:
            csv.DictWriter(f, fieldnames=FIELDS).writerow(row)

    return jsonify(transaction.model_dump(mode="json")), 201


@app.delete("/api/transactions/<transaction_id>")
def delete_transaction(transaction_id: str):
    with file_lock:
        rows = read_rows()
        remaining = [r for r in rows if r["id"] != transaction_id]
        if len(remaining) == len(rows):
            return jsonify({"error": "Transaction not found"}), 404
        write_rows(remaining)
    return "", 204


@app.get("/api/summary")
def get_summary():
    with file_lock:
        items = load_transactions()

    income = sum(t.amount for t in items if t.type == "Income")
    expenses = sum(t.amount for t in items if t.type == "Expense")

    by_category: dict[str, float] = defaultdict(float)
    for t in items:
        if t.type == "Expense":
            by_category[t.category.title()] += t.amount

    summary = Summary(
        total_income=round(income, 2),
        total_expenses=round(expenses, 2),
        balance=round(income - expenses, 2),
        expenses_by_category=[
            CategoryTotal(category=c, total=round(v, 2))
            for c, v in sorted(by_category.items(), key=lambda kv: kv[1], reverse=True)
        ],
    )
    return jsonify(summary.model_dump())


# ---------- Frontend ----------

@app.get("/")
def index():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.get("/<path:filename>")
def frontend_files(filename: str):
    return send_from_directory(FRONTEND_DIR, filename)


if __name__ == "__main__":
    initialize_file()
    app.run(debug=True, port=5000)