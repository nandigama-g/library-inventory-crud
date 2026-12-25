"""SQLite repository for a small persistent inventory application."""
from pathlib import Path
import sqlite3
from contextlib import contextmanager
DEFAULT_DB = Path(__file__).with_name("inventory.db")


class InventoryRepository:
    def __init__(self, db_path=DEFAULT_DB):
        self.db_path = str(db_path)
        self.initialize()

    
    @contextmanager
    def connect(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")

        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()


    def initialize(self):
        schema_path = Path(__file__).with_name("schema.sql")
        with self.connect() as conn:
            conn.executescript(schema_path.read_text(encoding="utf-8"))

    def seed_products(self):
        """Insert five fictional products only when the products table is empty."""
        samples = [
            ("P100", "Notebook", "Stationery", 55.00, 30),
            ("P101", "Ball Pen", "Stationery", 10.00, 100),
            ("P102", "Water Bottle", "Accessories", 180.00, 20),
            ("P103", "USB Drive 32GB", "Electronics", 450.00, 12),
            ("P104", "Desk Organizer", "Accessories", 220.00, 8),
        ]
        with self.connect() as conn:
            count = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
            if count == 0:
                conn.executemany(
                    """INSERT INTO products
                       (product_id, name, category, price, current_stock)
                       VALUES (?, ?, ?, ?, ?)""",
                    samples,
                )

    def create_product(self, product_id, name, category, price, stock):
        with self.connect() as conn:
            conn.execute(
                """INSERT INTO products
                   (product_id, name, category, price, current_stock)
                   VALUES (?, ?, ?, ?, ?)""",
                (product_id, name, category, price, stock),
            )

    def list_products(self, include_inactive=False):
        sql = "SELECT * FROM products"
        if not include_inactive:
            sql += " WHERE is_active = ?"
            params = (1,)
        else:
            params = ()
        sql += " ORDER BY product_id"
        with self.connect() as conn:
            return conn.execute(sql, params).fetchall()

    def update_product(self, product_id, name, category, price):
        with self.connect() as conn:
            cur = conn.execute(
                """UPDATE products SET name = ?, category = ?, price = ?
                   WHERE product_id = ? AND is_active = 1""",
                (name, category, price, product_id),
            )
            return cur.rowcount > 0

    def delete_product(self, product_id):
        """Soft delete: preserve rows referenced by the movement audit table."""
        with self.connect() as conn:
            cur = conn.execute(
                "UPDATE products SET is_active = 0 WHERE product_id = ? AND is_active = 1",
                (product_id,),
            )
            return cur.rowcount > 0

    def sell(self, product_id, quantity):
        """Atomically decrease stock and write a SALE audit row."""
        if quantity <= 0:
            raise ValueError("Sale quantity must be greater than zero.")
        with self.connect() as conn:
            conn.execute("BEGIN")
            product = conn.execute(
                "SELECT current_stock, is_active FROM products WHERE product_id = ?",
                (product_id,),
            ).fetchone()
            if product is None or product["is_active"] != 1:
                raise ValueError("Product does not exist or is inactive.")
            if product["current_stock"] < quantity:
                raise ValueError("Insufficient stock.")
            conn.execute(
                """UPDATE products SET current_stock = current_stock - ?
                   WHERE product_id = ?""",
                (quantity, product_id),
            )
            conn.execute(
                """INSERT INTO stock_movements
                   (product_id, movement_type, quantity, note)
                   VALUES (?, 'SALE', ?, ?)""",
                (product_id, quantity, "Sale recorded by CLI"),
            )

    def restock(self, product_id, quantity):
        if quantity <= 0:
            raise ValueError("Restock quantity must be greater than zero.")
        with self.connect() as conn:
            cur = conn.execute(
                "UPDATE products SET current_stock = current_stock + ? WHERE product_id = ? AND is_active = 1",
                (quantity, product_id),
            )
            if cur.rowcount == 0:
                raise ValueError("Product does not exist or is inactive.")
            conn.execute(
                """INSERT INTO stock_movements
                   (product_id, movement_type, quantity, note)
                   VALUES (?, 'RESTOCK', ?, ?)""",
                (product_id, quantity, "Restock recorded by CLI"),
            )

    def sales_report(self):
        """Include products with no sales by using LEFT JOIN and conditional SUM."""
        with self.connect() as conn:
            return conn.execute(
                """SELECT p.product_id, p.name,
                          COALESCE(SUM(CASE WHEN m.movement_type = 'SALE'
                                            THEN m.quantity ELSE 0 END), 0)
                              AS total_sold
                   FROM products AS p
                   LEFT JOIN stock_movements AS m ON m.product_id = p.product_id
                   GROUP BY p.product_id, p.name
                   ORDER BY p.product_id"""
            ).fetchall()

    def movements(self):
        with self.connect() as conn:
            return conn.execute(
                """SELECT movement_id, product_id, movement_type, quantity, note, created_at
                   FROM stock_movements ORDER BY movement_id"""
            ).fetchall()
