from functools import partial

from .api import create_app
from .orders import fetch_order


def build_app(database, orders_url):
    return create_app(database, partial(fetch_order, orders_url))


if __name__ == "__main__":
    build_app("bonus.sqlite", "http://127.0.0.1:5001").run(port=5000)
