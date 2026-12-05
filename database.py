
"""Create and read the sample SQLite database used by the Text-to-SQL app."""

from pathlib import Path
import sqlite3

# Find the main project folder
BASE_DIR = Path(__file__).resolve().parent

# Database folder and database file location
DATA_DIR = BASE_DIR / "data"
DB_PATH = DATA_DIR / "shop.db"


def get_write_connection():
    """Connect to the database for creating tables and inserting data."""

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DB_PATH)

    connection.row_factory = sqlite3.Row

    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def initialize_database():
    """Create all four tables and insert sample data."""

    connection = get_write_connection()

    try:

        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS customers (
                customer_id INTEGER PRIMARY KEY,
                customer_name TEXT NOT NULL,
                city TEXT NOT NULL,
                email TEXT UNIQUE
            );

            CREATE TABLE IF NOT EXISTS products (
                product_id INTEGER PRIMARY KEY,
                product_name TEXT NOT NULL,
                category TEXT NOT NULL,
                price REAL NOT NULL CHECK (price >= 0)
            );

            CREATE TABLE IF NOT EXISTS orders (
                order_id INTEGER PRIMARY KEY,
                customer_id INTEGER NOT NULL,
                order_date TEXT NOT NULL,
                status TEXT NOT NULL,
                FOREIGN KEY (customer_id)
                REFERENCES customers(customer_id)
            );

            CREATE TABLE IF NOT EXISTS order_items (
                order_item_id INTEGER PRIMARY KEY,
                order_id INTEGER NOT NULL,
                product_id INTEGER NOT NULL,
                quantity INTEGER NOT NULL CHECK (quantity > 0),
                unit_price REAL NOT NULL CHECK (unit_price >= 0),
                FOREIGN KEY (order_id)
                REFERENCES orders(order_id),
                FOREIGN KEY (product_id)
                REFERENCES products(product_id)
            );
            """
        )

        # Check whether sample data already exists
        customer_count = connection.execute(
            "SELECT COUNT(*) FROM customers"
        ).fetchone()[0]

        if customer_count == 0:

            # CUSTOMER DATA
            customers = [
                (1, "Arun Kumar", "Chennai", "arun@example.com"),
                (2, "Priya Sharma", "Bengaluru", "priya@example.com"),
                (3, "Karthik Raj", "Chennai", "karthik@example.com"),
                (4, "Meena Iyer", "Hyderabad", "meena@example.com"),
                (5, "Rahul Verma", "Mumbai", "rahul@example.com"),
                (6, "Divya S", "Bengaluru", "divya@example.com"),
            ]

            # PRODUCT DATA
            products = [
                (1, "Laptop", "Electronics", 55000.00),
                (2, "Wireless Mouse", "Accessories", 850.00),
                (3, "Keyboard", "Accessories", 1500.00),
                (4, "Phone", "Electronics", 25000.00),
                (5, "Office Chair", "Furniture", 6500.00),
                (6, "Desk Lamp", "Furniture", 1200.00),
                (7, "Headphones", "Electronics", 3200.00),
            ]

            # ORDER DATA
            orders = [
                (1001, 1, "2026-01-10", "Delivered"),
                (1002, 2, "2026-01-12", "Delivered"),
                (1003, 3, "2026-01-15", "Shipped"),
                (1004, 1, "2026-02-02", "Delivered"),
                (1005, 4, "2026-02-08", "Cancelled"),
                (1006, 5, "2026-02-12", "Delivered"),
                (1007, 6, "2026-03-01", "Delivered"),
                (1008, 2, "2026-03-04", "Processing"),
                (1009, 3, "2026-03-10", "Delivered"),
                (1010, 4, "2026-03-15", "Shipped"),
            ]

            # ORDER ITEM DATA
            order_items = [
                (1, 1001, 1, 1, 55000.00),
                (2, 1001, 2, 2, 850.00),
                (3, 1002, 4, 1, 25000.00),
                (4, 1002, 7, 1, 3200.00),
                (5, 1003, 3, 2, 1500.00),
                (6, 1004, 5, 1, 6500.00),
                (7, 1004, 6, 2, 1200.00),
                (8, 1005, 1, 1, 55000.00),
                (9, 1006, 7, 2, 3200.00),
                (10, 1007, 2, 1, 850.00),
                (11, 1007, 3, 1, 1500.00),
                (12, 1008, 4, 1, 25000.00),
                (13, 1009, 5, 2, 6500.00),
                (14, 1010, 6, 1, 1200.00),
            ]

            # INSERT CUSTOMER RECORDS
            connection.executemany(
                "INSERT INTO customers VALUES (?, ?, ?, ?)",
                customers
            )

            # INSERT PRODUCT RECORDS
            connection.executemany(
                "INSERT INTO products VALUES (?, ?, ?, ?)",
                products
            )

            # INSERT ORDER RECORDS
            connection.executemany(
                "INSERT INTO orders VALUES (?, ?, ?, ?)",
                orders
            )

            # INSERT ORDER ITEM RECORDS
            connection.executemany(
                "INSERT INTO order_items VALUES (?, ?, ?, ?, ?)",
                order_items
            )

            connection.commit()

            print("Sample records inserted successfully.")

    finally:
        connection.close()


def get_readonly_connection():
    """Open the existing database in read-only mode."""

    if not DB_PATH.exists():
        initialize_database()

    uri = f"file:{DB_PATH.as_posix()}?mode=ro"

    connection = sqlite3.connect(
        uri,
        uri=True,
        timeout=10
    )

    connection.row_factory = sqlite3.Row

    return connection


def get_schema_text():
    """Read the actual database table structures for the AI."""

    connection = get_readonly_connection()

    try:

        records = connection.execute(
            """
            SELECT name, sql
            FROM sqlite_master
            WHERE type = 'table'
            AND name NOT LIKE 'sqlite_%'
            ORDER BY name
            """
        ).fetchall()

        return "\n\n".join(
            f"Table: {record['name']}\n{record['sql']}"
            for record in records
        )

    finally:
        connection.close()


# Run this file directly to initialize the database
if __name__ == "__main__":

    initialize_database()

    print(f"Database ready: {DB_PATH}")
