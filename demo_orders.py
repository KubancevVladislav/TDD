"""Заглушка Order Service для локального запуска."""

from flask import Flask


def create_store():
    app = Flask(__name__)
    orders = {
        "first": {
            "orderId": "first",
            "userId": "alice",
            "totalKopecks": 100_000,
            "bonusPaid": 0,
            "status": "PAID",
        },
        "next": {
            "orderId": "next",
            "userId": "alice",
            "totalKopecks": 20_000,
            "bonusPaid": 0,
            "status": "CREATED",
        },
    }

    @app.get("/orders/<order_id>")
    def get_order(order_id):
        if order_id not in orders:
            return {}, 404
        return orders[order_id]

    @app.post("/orders/first/refund")
    def refund():
        orders["first"]["status"] = "REFUNDED"
        return orders["first"]

    return app


if __name__ == "__main__":
    create_store().run(port=5001)
