"""Add realistic sample records to the existing QueryPilot SQLite database.

Run from the project root:
    python add_sample_data.py

The script preserves existing records and is safe to run more than once.
"""

from datetime import date, timedelta
from pathlib import Path

from database import get_write_connection

BASE_DIR = Path(__file__).resolve().parent
MARKER_PATH = BASE_DIR / "data" / ".querypilot_sample_expansion_v1"


CUSTOMER_NAMES = [
    "Ananya Rao", "Vikram Nair", "Sneha Reddy", "Arjun Menon",
    "Kavya Iyer", "Rahul Das", "Meera Krishnan", "Aditya Shah",
    "Ishita Bose", "Sanjay Pillai", "Nithya Kumar", "Rohan Mehta",
    "Divya Narayan", "Karthik Subramanian", "Pooja Singh", "Varun Gupta",
    "Aishwarya Raj", "Manoj Kumar", "Swathi Mohan", "Abhishek Jain",
    "Lavanya S", "Pranav Rao", "Keerthi R", "Deepak N",
    "Harini V", "Siddharth Roy", "Mithila Sen", "Naveen Babu",
    "Bhavana P", "Gokul Krish", "Tanvi Desai", "Aravind M",
    "Shruti Patil", "Dinesh R",
]

CITIES = [
    "Chennai", "Bengaluru", "Hyderabad", "Mumbai", "Pune",
    "Delhi", "Coimbatore", "Kochi", "Jaipur", "Kolkata",
]

PRODUCTS = [
    ("Monitor 24-inch", "Electronics", 11200.00),
    ("USB-C Hub", "Accessories", 1850.00),
    ("SSD 1TB", "Electronics", 7200.00),
    ("External HDD 2TB", "Electronics", 5900.00),
    ("HD Webcam", "Electronics", 2650.00),
    ("Bluetooth Speaker", "Electronics", 3400.00),
    ("Power Bank 20000mAh", "Accessories", 2100.00),
    ("Android Tablet", "Electronics", 18500.00),
    ("Smartwatch", "Electronics", 6800.00),
    ("Laser Printer", "Electronics", 12400.00),
    ("Wi-Fi Router", "Electronics", 3200.00),
    ("Gaming Mouse", "Accessories", 2300.00),
    ("Mechanical Keyboard", "Accessories", 4100.00),
    ("Laptop Stand", "Accessories", 1450.00),
    ("USB Drive 64GB", "Accessories", 550.00),
    ("HDMI Cable", "Accessories", 400.00),
    ("Phone Case", "Accessories", 650.00),
    ("Screen Protector", "Accessories", 300.00),
    ("Desk Organizer", "Furniture", 950.00),
    ("Study Table", "Furniture", 7800.00),
    ("Ergonomic Chair", "Furniture", 9800.00),
    ("Bookshelf", "Furniture", 5400.00),
    ("Water Bottle", "Lifestyle", 500.00),
    ("Laptop Backpack", "Lifestyle", 1900.00),
    ("Wireless Charger", "Accessories", 1350.00),
    ("Wireless Earbuds", "Electronics", 2990.00),
    ("USB Microphone", "Electronics", 4600.00),
    ("Ring Light", "Electronics", 1750.00),
    ("Ethernet Cable", "Accessories", 250.00),
    ("Graphics Tablet", "Electronics", 6300.00),
    ("Mini Projector", "Electronics", 15900.00),
    ("Document Scanner", "Electronics", 8900.00),
    ("Portable SSD 512GB", "Electronics", 5100.00),
]

STATUSES = ["Delivered", "Delivered", "Shipped", "Processing", "Cancelled", "Delivered"]


def next_id(connection, table_name, id_column):
    """Return the next integer ID for a known local table/column."""
    row = connection.execute(
        f"SELECT COALESCE(MAX({id_column}), 0) + 1 FROM {table_name}"
    ).fetchone()
    return int(row[0])


def add_sample_data():
    connection = get_write_connection()

    try:
        # A marker file prevents duplicate insertion if this script is run again.
        # It does not add an extra table to the user's SQLite schema.
        if MARKER_PATH.exists():
            print("\nThis sample-data batch has already been added. No duplicate rows were inserted.\n")
            for table in ("customers", "products", "orders", "order_items"):
                count = connection.execute(
                    f"SELECT COUNT(*) FROM {table}"
                ).fetchone()[0]
                print(f"{table}: {count} rows")
            return

        # 1. Add 34 customers. Existing six customers are preserved.
        customer_start = next_id(connection, "customers", "customer_id")
        new_customers = []
        for index, full_name in enumerate(CUSTOMER_NAMES):
            customer_id = customer_start + index
            city = CITIES[index % len(CITIES)]
            email_name = full_name.lower().replace(" ", ".")
            email = f"{email_name}.{customer_id}@example.com"
            new_customers.append((customer_id, full_name, city, email))

        connection.executemany(
            """INSERT OR IGNORE INTO customers
               (customer_id, customer_name, city, email)
               VALUES (?, ?, ?, ?)""",
            new_customers,
        )

        # 2. Add 33 products. Existing seven products are preserved.
        product_start = next_id(connection, "products", "product_id")
        new_products = [
            (product_start + index, name, category, price)
            for index, (name, category, price) in enumerate(PRODUCTS)
        ]

        connection.executemany(
            """INSERT OR IGNORE INTO products
               (product_id, product_name, category, price)
               VALUES (?, ?, ?, ?)""",
            new_products,
        )

        # Read the actual IDs after inserting customers and products.
        customer_ids = [
            row[0] for row in connection.execute(
                "SELECT customer_id FROM customers ORDER BY customer_id"
            ).fetchall()
        ]
        product_rows = connection.execute(
            "SELECT product_id, price FROM products ORDER BY product_id"
        ).fetchall()
        product_prices = {int(row[0]): float(row[1]) for row in product_rows}
        product_ids = list(product_prices)

        if not customer_ids or not product_ids:
            raise RuntimeError("Customers or products table is empty.")

        # 3. Add 30 orders. Existing ten orders are preserved.
        order_start = next_id(connection, "orders", "order_id")
        new_orders = []
        order_ids = []
        start_date = date(2026, 4, 1)

        for index in range(30):
            order_id = order_start + index
            customer_id = customer_ids[(index * 3 + 2) % len(customer_ids)]
            order_date = (start_date + timedelta(days=index * 2)).isoformat()
            status = STATUSES[index % len(STATUSES)]
            new_orders.append((order_id, customer_id, order_date, status))
            order_ids.append(order_id)

        connection.executemany(
            """INSERT OR IGNORE INTO orders
               (order_id, customer_id, order_date, status)
               VALUES (?, ?, ?, ?)""",
            new_orders,
        )

        # 4. Add two order items for each new order (60 additional rows).
        item_start = next_id(connection, "order_items", "order_item_id")
        new_items = []
        item_id = item_start

        for order_index, order_id in enumerate(order_ids):
            for item_number in range(2):
                product_index = (order_index * 3 + item_number * 11) % len(product_ids)
                product_id = product_ids[product_index]
                quantity = 1 + ((order_index + item_number) % 4)
                unit_price = product_prices[product_id]
                new_items.append(
                    (item_id, order_id, product_id, quantity, unit_price)
                )
                item_id += 1

        connection.executemany(
            """INSERT OR IGNORE INTO order_items
               (order_item_id, order_id, product_id, quantity, unit_price)
               VALUES (?, ?, ?, ?, ?)""",
            new_items,
        )

        connection.commit()
        MARKER_PATH.write_text(
            "Sample data batch querypilot_sample_expansion_v1 was added.\n",
            encoding="utf-8",
        )

        # 5. Print final table counts so the user can verify the database.
        print("\nSample data added successfully. Existing records were preserved.\n")
        for table in ("customers", "products", "orders", "order_items"):
            count = connection.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]
            print(f"{table}: {count} rows")

        print("\nYou can now ask QueryPilot questions across the expanded dataset.")

    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


if __name__ == "__main__":
    add_sample_data()
