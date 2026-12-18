from contextlib import closing
import sqlite3

from flask import Flask, request

from .rules import earned


def read_balance(db, user_id):
    return db.execute(
        "SELECT coalesce(sum(delta), 0) FROM operations WHERE user_id = ?",
        (user_id,),
    ).fetchone()[0]


def create_app(database, get_order):
    app = Flask(__name__)
    with closing(sqlite3.connect(database)) as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS operations (
                operation_id TEXT PRIMARY KEY,
                kind TEXT NOT NULL,
                order_id TEXT NOT NULL,
                user_id TEXT NOT NULL,
                amount INTEGER NOT NULL,
                delta INTEGER NOT NULL,
                balance INTEGER NOT NULL
            )
        """)

    @app.get("/balances/<user_id>")
    def balance(user_id):
        with closing(sqlite3.connect(database)) as db:
            return {"balance": read_balance(db, user_id)}

    @app.post("/accruals")
    def accrue():
        data = request.get_json()
        order = get_order(data["orderId"])
        if order.status != "PAID":
            return {"error": "INVALID_STATUS"}, 409

        delta = earned(order.total_kopecks, order.bonus_paid)
        with closing(sqlite3.connect(database)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            new_balance = read_balance(db, order.user_id) + delta
            db.execute(
                "INSERT INTO operations VALUES (?, 'accrue', ?, ?, 0, ?, ?)",
                (data["operationId"], data["orderId"], order.user_id,
                 delta, new_balance),
            )
        return {"delta": delta, "balance": new_balance}

    return app
