#!/usr/bin/env python3
"""Bank Guarantee expiry reminder tool.

This script stores bank guarantees in a local SQLite database and helps you
check which guarantees are nearing expiry so you can be reminded daily.
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import sqlite3
from pathlib import Path
from typing import Iterable

DATE_FMT = "%Y-%m-%d"
DEFAULT_DB = "bank_guarantees.db"


def parse_date(value: str) -> dt.date:
    return dt.datetime.strptime(value, DATE_FMT).date()


def connect(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS bank_guarantees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bg_number TEXT NOT NULL UNIQUE,
            beneficiary TEXT NOT NULL,
            amount REAL NOT NULL,
            issue_date TEXT NOT NULL,
            expiry_date TEXT NOT NULL,
            remind_days INTEGER NOT NULL DEFAULT 30,
            last_notified_date TEXT
        )
        """
    )
    conn.commit()


def add_guarantee(
    conn: sqlite3.Connection,
    bg_number: str,
    beneficiary: str,
    amount: float,
    issue_date: str,
    expiry_date: str,
    remind_days: int = 30,
) -> None:
    parse_date(issue_date)
    parse_date(expiry_date)
    conn.execute(
        """
        INSERT INTO bank_guarantees
            (bg_number, beneficiary, amount, issue_date, expiry_date, remind_days)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (bg_number, beneficiary, amount, issue_date, expiry_date, remind_days),
    )
    conn.commit()


def import_csv(conn: sqlite3.Connection, csv_path: Path, default_remind_days: int = 30) -> int:
    required = {"bg_number", "beneficiary", "amount", "issue_date", "expiry_date"}
    inserted = 0
    with csv_path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
            missing = required - set(reader.fieldnames or [])
            raise ValueError(f"CSV missing required columns: {', '.join(sorted(missing))}")

        for row in reader:
            remind_days = int(row.get("remind_days") or default_remind_days)
            add_guarantee(
                conn,
                bg_number=row["bg_number"].strip(),
                beneficiary=row["beneficiary"].strip(),
                amount=float(row["amount"]),
                issue_date=row["issue_date"].strip(),
                expiry_date=row["expiry_date"].strip(),
                remind_days=remind_days,
            )
            inserted += 1

    return inserted


def list_guarantees(conn: sqlite3.Connection) -> Iterable[sqlite3.Row]:
    return conn.execute(
        """
        SELECT bg_number, beneficiary, amount, issue_date, expiry_date, remind_days
        FROM bank_guarantees
        ORDER BY expiry_date ASC
        """
    ).fetchall()


def due_reminders(conn: sqlite3.Connection, today: dt.date | None = None) -> list[sqlite3.Row]:
    today = today or dt.date.today()
    rows = conn.execute(
        """
        SELECT *
        FROM bank_guarantees
        """
    ).fetchall()

    due: list[sqlite3.Row] = []
    for row in rows:
        expiry = parse_date(row["expiry_date"])
        days_left = (expiry - today).days
        if 0 <= days_left <= row["remind_days"]:
            last_notified = row["last_notified_date"]
            if last_notified != today.strftime(DATE_FMT):
                due.append(row)
    return due


def mark_notified(conn: sqlite3.Connection, ids: list[int], date_value: dt.date | None = None) -> None:
    if not ids:
        return
    date_value = date_value or dt.date.today()
    conn.executemany(
        "UPDATE bank_guarantees SET last_notified_date = ? WHERE id = ?",
        [(date_value.strftime(DATE_FMT), item_id) for item_id in ids],
    )
    conn.commit()


def print_reminders(rows: list[sqlite3.Row], today: dt.date | None = None) -> None:
    today = today or dt.date.today()
    if not rows:
        print("✅ No guarantees in reminder window today.")
        return

    print("⚠️  Bank Guarantees nearing expiry:\n")
    for row in rows:
        expiry = parse_date(row["expiry_date"])
        days_left = (expiry - today).days
        print(
            f"- BG {row['bg_number']} | {row['beneficiary']} | "
            f"Expiry: {row['expiry_date']} ({days_left} days left)"
        )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Bank Guarantee reminder app")
    parser.add_argument("--db", default=DEFAULT_DB, help="Path to SQLite DB file")

    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init", help="Initialize database")

    add_cmd = sub.add_parser("add", help="Add one bank guarantee")
    add_cmd.add_argument("bg_number")
    add_cmd.add_argument("beneficiary")
    add_cmd.add_argument("amount", type=float)
    add_cmd.add_argument("issue_date", help="YYYY-MM-DD")
    add_cmd.add_argument("expiry_date", help="YYYY-MM-DD")
    add_cmd.add_argument("--remind-days", type=int, default=30)

    import_cmd = sub.add_parser("import", help="Import guarantees from CSV")
    import_cmd.add_argument("csv_path", type=Path)
    import_cmd.add_argument("--default-remind-days", type=int, default=30)

    sub.add_parser("list", help="List all guarantees")

    check_cmd = sub.add_parser("check", help="Show guarantees needing reminders today")
    check_cmd.add_argument("--mark-notified", action="store_true", help="Mark reminders as sent")

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    conn = connect(args.db)

    if args.command == "init":
        init_db(conn)
        print(f"Database ready at {args.db}")

    elif args.command == "add":
        init_db(conn)
        add_guarantee(
            conn,
            bg_number=args.bg_number,
            beneficiary=args.beneficiary,
            amount=args.amount,
            issue_date=args.issue_date,
            expiry_date=args.expiry_date,
            remind_days=args.remind_days,
        )
        print(f"Added BG {args.bg_number}")

    elif args.command == "import":
        init_db(conn)
        inserted = import_csv(conn, args.csv_path, default_remind_days=args.default_remind_days)
        print(f"Imported {inserted} guarantees")

    elif args.command == "list":
        init_db(conn)
        rows = list_guarantees(conn)
        for row in rows:
            print(
                f"{row['bg_number']}: {row['beneficiary']}, amount={row['amount']}, "
                f"expiry={row['expiry_date']}, remind_days={row['remind_days']}"
            )

    elif args.command == "check":
        init_db(conn)
        due = due_reminders(conn)
        print_reminders(due)
        if args.mark_notified:
            mark_notified(conn, [row["id"] for row in due])


if __name__ == "__main__":
    main()
