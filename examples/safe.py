"""Let SQLite enforce one simulated payment per business order."""

from order_worker import consume

if __name__ == "__main__":
    consume(unique_orders=True)
