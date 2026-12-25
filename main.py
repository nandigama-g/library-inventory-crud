"""Command-line entry point. Run: python main.py --help"""
import argparse
from repository import InventoryRepository


def print_products(rows):
    if not rows:
        print("No products found.")
        return
    print("ID       NAME                 CATEGORY       PRICE    STOCK  ACTIVE")
    for p in rows:
        print(f"{p['product_id']:<8} {p['name']:<20} {p['category']:<14} "
              f"{p['price']:>7.2f} {p['current_stock']:>7} {p['is_active']:>7}")


def main():
    parser = argparse.ArgumentParser(description="Local SQLite inventory CRUD application")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init", help="create database and seed five sample products")
    sub.add_parser("list", help="list active products")

    add = sub.add_parser("add", help="create a product")
    add.add_argument("id"); add.add_argument("name"); add.add_argument("category")
    add.add_argument("price", type=float); add.add_argument("stock", type=int)

    upd = sub.add_parser("update", help="update product details")
    upd.add_argument("id"); upd.add_argument("name"); upd.add_argument("category")
    upd.add_argument("price", type=float)

    delete = sub.add_parser("delete", help="soft-delete a product")
    delete.add_argument("id")

    sale = sub.add_parser("sell", help="record a sale")
    sale.add_argument("id"); sale.add_argument("quantity", type=int)

    restock = sub.add_parser("restock", help="add stock with audit record")
    restock.add_argument("id"); restock.add_argument("quantity", type=int)

    sub.add_parser("report", help="show total quantity sold by product")
    sub.add_parser("movements", help="show stock movement audit records")

    args = parser.parse_args()
    repo = InventoryRepository()

    try:
        if args.command == "init":
            repo.seed_products()
            print("Database initialized. Five sample products are available (if database was empty).")
        elif args.command == "list":
            print_products(repo.list_products())
        elif args.command == "add":
            repo.create_product(args.id, args.name, args.category, args.price, args.stock)
            print("Product created.")
        elif args.command == "update":
            print("Product updated." if repo.update_product(args.id, args.name, args.category, args.price)
                  else "Product not found.")
        elif args.command == "delete":
            print("Product soft-deleted." if repo.delete_product(args.id) else "Product not found.")
        elif args.command == "sell":
            repo.sell(args.id, args.quantity)
            print("Sale recorded and stock updated.")
        elif args.command == "restock":
            repo.restock(args.id, args.quantity)
            print("Stock updated and restock audit recorded.")
        elif args.command == "report":
            print("PRODUCT ID  PRODUCT NAME         TOTAL SOLD")
            for row in repo.sales_report():
                print(f"{row['product_id']:<11} {row['name']:<20} {row['total_sold']:>10}")
        elif args.command == "movements":
            for row in repo.movements():
                print(dict(row))
    except (ValueError, Exception) as exc:
        # sqlite3.IntegrityError is intentionally displayed for duplicate primary keys.
        print(f"Error: {exc}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
