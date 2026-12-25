import tempfile
import unittest
import sqlite3
from pathlib import Path
from repository import InventoryRepository


class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db = Path(self.temp_dir.name) / "test_inventory.db"
        self.repo = InventoryRepository(self.db)
        self.repo.seed_products()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_seed_and_crud(self):
        self.assertEqual(len(self.repo.list_products()), 5)
        self.repo.create_product("PX", "Test Item", "Test", 12.5, 4)
        self.assertTrue(self.repo.update_product("PX", "Updated Item", "Test", 15))
        self.assertEqual(self.repo.list_products()[-1]["name"], "Updated Item")
        self.assertTrue(self.repo.delete_product("PX"))
        self.assertFalse(any(p["product_id"] == "PX" for p in self.repo.list_products()))

    def test_sale_updates_stock_and_audit(self):
        before = self.repo.list_products()[0]["current_stock"]
        self.repo.sell("P100", 3)
        after = next(p["current_stock"] for p in self.repo.list_products() if p["product_id"] == "P100")
        self.assertEqual(after, before - 3)
        self.assertEqual(self.repo.movements()[-1]["movement_type"], "SALE")

    def test_insufficient_stock_changes_neither_table(self):
        with self.repo.connect() as conn:
            stock_before = conn.execute(
                "SELECT current_stock FROM products WHERE product_id = ?", ("P103",)
            ).fetchone()[0]
            movement_count_before = conn.execute("SELECT COUNT(*) FROM stock_movements").fetchone()[0]
        with self.assertRaisesRegex(ValueError, "Insufficient stock"):
            self.repo.sell("P103", stock_before + 1)
        with self.repo.connect() as conn:
            stock_after = conn.execute(
                "SELECT current_stock FROM products WHERE product_id = ?", ("P103",)
            ).fetchone()[0]
            movement_count_after = conn.execute("SELECT COUNT(*) FROM stock_movements").fetchone()[0]
        self.assertEqual(stock_before, stock_after)
        self.assertEqual(movement_count_before, movement_count_after)

    def test_duplicate_id_fails(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.repo.create_product("P100", "Duplicate", "Test", 1, 1)

    def test_report_includes_products_without_sales(self):
        report = self.repo.sales_report()
        self.assertEqual(len(report), 5)
        self.assertTrue(all(row["total_sold"] == 0 for row in report))

    def test_persistence_after_repository_restart(self):
        self.repo.sell("P100", 2)
        restarted = InventoryRepository(self.db)
        product = next(p for p in restarted.list_products() if p["product_id"] == "P100")
        self.assertEqual(product["current_stock"], 28)
        self.assertEqual(restarted.sales_report()[0]["total_sold"], 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
