from flask import Flask, request

from .ledger import Ledger
from .orders import OrderServiceError, valid_id
from .rules import BonusError


def create_app(database, get_order):
    app = Flask(__name__)
    ledger = Ledger(database, get_order)

    @app.errorhandler(BonusError)
    def bonus_error(error):
        status = 400 if str(error) == "INVALID_AMOUNT" else 409
        return {"error": str(error)}, status

    @app.errorhandler(OrderServiceError)
    def order_error(error):
        code = str(error)
        statuses = {"ORDER_NOT_FOUND": 404, "ORDER_TIMEOUT": 504}
        return {"error": code}, statuses.get(code, 502)

    @app.get("/balances/<user_id>")
    def balance(user_id):
        if not valid_id(user_id):
            return {"error": "INVALID_USER"}, 400
        return {"balance": ledger.balance(user_id)}

    def submit(kind):
        data = request.get_json(silent=True)
        fields = {"operationId", "orderId"}
        if kind == "redeem":
            fields.add("amount")
        if not isinstance(data, dict) or set(data) != fields:
            return {"error": "INVALID_REQUEST"}, 400
        if not valid_id(data["orderId"]) or not valid_id(data["operationId"]):
            return {"error": "INVALID_REQUEST"}, 400
        amount = data.get("amount", 0)
        if type(amount) is not int or (kind == "redeem" and amount <= 0):
            return {"error": "INVALID_AMOUNT"}, 400
        return ledger.apply(kind, data["operationId"], data["orderId"], amount)

    @app.post("/accruals")
    def accrue():
        return submit("accrue")

    @app.post("/redemptions")
    def redeem():
        return submit("redeem")

    @app.post("/refunds")
    def refund():
        return submit("refund")

    return app
