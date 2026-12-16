"""Every delivery creates a separate simulated payment."""

from order_worker import consume

if __name__ == "__main__":
    consume(unique_orders=False)
