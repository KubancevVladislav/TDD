import sqlite3
from contextlib import closing

from .rules import BonusError, check_redemption, earned


def read_balance(db, user_id):
    return db.execute(
        "SELECT coalesce(sum(delta), 0) FROM operations WHERE user_id = ?",
        (user_id,),
    ).fetchone()[0]


def previous_result(db, operation_id, kind, order_id, amount):
    row = db.execute(
        "SELECT kind, order_id, amount, delta, balance "
        "FROM operations WHERE operation_id = ?",
        (operation_id,),
    ).fetchone()
    if row is None:
        return None
    if row[:3] != (kind, order_id, amount):
        raise BonusError("OPERATION_CONFLICT")
    return {"delta": row[3], "balance": row[4]}


class Ledger:
    def __init__(self, database, get_order):
        self.database = database
        self.get_order = get_order
        with closing(sqlite3.connect(database)) as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS operations (
                    operation_id TEXT PRIMARY KEY,
                    kind TEXT NOT NULL,
                    order_id TEXT NOT NULL,
                    user_id TEXT NOT NULL,
                    amount INTEGER NOT NULL,
                    delta INTEGER NOT NULL,
                    balance INTEGER NOT NULL,
                    UNIQUE (order_id, kind)
                )
            """)

    def balance(self, user_id):
        with closing(sqlite3.connect(self.database)) as db:
            return read_balance(db, user_id)

    def apply(self, kind, operation_id, order_id, amount=0):
        with closing(sqlite3.connect(self.database)) as db:
            receipt = previous_result(db, operation_id, kind, order_id, amount)
            if receipt:
                return receipt

        order = self.get_order(order_id)
        required = {"accrue": "PAID", "redeem": "CREATED", "refund": "REFUNDED"}
        if order.status != required[kind]:
            raise BonusError("INVALID_STATUS")

        with closing(sqlite3.connect(self.database)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            # Пока ждали Order Service, другой запрос мог изменить баланс.
            receipt = previous_result(db, operation_id, kind, order_id, amount)
            if receipt:
                return receipt
            if db.execute(
                "SELECT 1 FROM operations WHERE order_id = ? AND kind = ?",
                (order_id, kind),
            ).fetchone():
                raise BonusError("ALREADY_PROCESSED")
            balance = read_balance(db, order.user_id)
            if kind == "accrue":
                delta = earned(order.total_kopecks, order.bonus_paid)
            elif kind == "redeem":
                check_redemption(order.total_kopecks, amount, balance)
                delta = -amount
            else:
                credit = db.execute(
                    "SELECT delta FROM operations WHERE kind = 'accrue' "
                    "AND order_id = ? AND user_id = ?",
                    (order_id, order.user_id),
                ).fetchone()
                if credit is None:
                    raise BonusError("NO_ACCRUAL")
                delta = -credit[0]

            new_balance = balance + delta
            db.execute(
                "INSERT INTO operations VALUES (?, ?, ?, ?, ?, ?, ?)",
                (operation_id, kind, order_id, order.user_id, amount,
                 delta, new_balance),
            )
        return {"delta": delta, "balance": new_balance}
