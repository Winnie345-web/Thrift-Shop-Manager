import sqlite3

DATABASE_NAME = "thrift_shop.db"


def get_connection():
    """Create a connection to the database."""
    return sqlite3.connect(DATABASE_NAME)


def create_tables():
    """Create tables and safely update existing database."""

    connection = get_connection()
    cursor = connection.cursor()

    # Products table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            buying_price REAL NOT NULL,
            selling_price REAL NOT NULL,
            quantity INTEGER NOT NULL,
            date_added TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Sales table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            total_amount REAL NOT NULL,
            sale_date TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (product_id) REFERENCES products(id)
        )
    """)

    # Check existing sales columns
    cursor.execute("PRAGMA table_info(sales)")
    sales_columns = [
        column[1] for column in cursor.fetchall()
    ]

    # Add buying_price if it does not exist
    if "buying_price" not in sales_columns:
        cursor.execute("""
            ALTER TABLE sales
            ADD COLUMN buying_price REAL NOT NULL DEFAULT 0
        """)

        cursor.execute("""
            UPDATE sales
            SET buying_price = (
                SELECT buying_price
                FROM products
                WHERE products.id = sales.product_id
            )
            WHERE buying_price = 0
        """)

    # Add archive status to existing products
    cursor.execute("PRAGMA table_info(products)")
    product_columns = [
        column[1] for column in cursor.fetchall()
    ]

    if "is_archived" not in product_columns:
        cursor.execute("""
            ALTER TABLE products
            ADD COLUMN is_archived INTEGER NOT NULL DEFAULT 0
        """)

    # Expenses table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            description TEXT NOT NULL,
            amount REAL NOT NULL,
            expense_date TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)

    connection.commit()
    connection.close()