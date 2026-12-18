from flask import Flask


def create_app(database, get_order):
    app = Flask(__name__)

    @app.get("/balances/<user_id>")
    def balance(user_id):
        return {"balance": 0}

    @app.post("/accruals")
    def accrue():
        return {"delta": 0, "balance": 0}

    return app
