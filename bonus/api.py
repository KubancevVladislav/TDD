from flask import Flask, request

from .ledger import Ledger
from .rules import BonusError


def create_app(database, get_order):
    app = Flask(__name__)
    ledger = Ledger(database, get_order)

    @app.errorhandler(BonusError)
    def bonus_error(error):
        return {"error": str(error)}, 409

    @app.get("/balances/<user_id>")
    def balance(user_id):
        return {"balance": ledger.balance(user_id)}

    @app.post("/accruals")
    def accrue():
        data = request.get_json()
        return ledger.apply("accrue", data["operationId"], data["orderId"])

    @app.post("/redemptions")
    def redeem():
        return {"error": "NOT_IMPLEMENTED"}, 501

    @app.post("/refunds")
    def refund():
        return {"error": "NOT_IMPLEMENTED"}, 501

    return app
