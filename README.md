# Local Library / Inventory CRUD Application

A beginner-friendly inventory management CLI built with Python's built-in `sqlite3` module. Data is stored persistently in `inventory.db` in this project folder.

## Features

- Create, list, update, and soft-delete products.
- Record sales and restocking in a stock-movement audit table.
- Prevent sales when stock is insufficient.
- Use SQL parameters (`?`) for all user-supplied values.
- Enforce a foreign key from stock movements to products.
- Report total quantities sold for every product, including products with no sales.
- Seed five fictional sample products.
- Persist data after closing and restarting the program.

## Project structure

```text
library_inventory_crud/
├── schema.sql
├── repository.py
├── main.py
├── tests.py
├── README.md
└── verification.log
```

## Requirements

- Python 3.9 or later
- No third-party packages; SQLite is included with Python.

## Run

Open a terminal in this folder:

```bash
python main.py init
python main.py list
python main.py add P105 "Pencil Set" Stationery 35 25
python main.py update P105 "Colour Pencil Set" Stationery 45
python main.py sell P100 2
python main.py restock P101 10
python main.py report
python main.py movements
python main.py delete P105
```

`init` creates `inventory.db` and inserts five sample products only when the products table is empty. Running it again does not duplicate the seed data.

## Run tests

```bash
python -m unittest -v
```

The tests use a temporary database, so they do not alter the real `inventory.db`.

## Database design

- `products`: product ID (primary key), name, category, price, current stock, active flag, creation timestamp.
- `stock_movements`: movement ID (primary key), product ID (foreign key), movement type (`SALE` or `RESTOCK`), quantity, note, timestamp.

A product delete is a **soft delete**: `is_active` becomes `0`. This preserves the product row and its movement history. Normal listing hides inactive products.

## Important SQL report

The report uses `LEFT JOIN` so products without sales still appear:

```sql
SELECT p.product_id, p.name,
       COALESCE(SUM(CASE WHEN m.movement_type = 'SALE'
                         THEN m.quantity ELSE 0 END), 0) AS total_sold
FROM products AS p
LEFT JOIN stock_movements AS m ON m.product_id = p.product_id
GROUP BY p.product_id, p.name
ORDER BY p.product_id;
```

## Verification observations

- Insufficient-stock sales are rejected before a stock update or audit insert. The sale runs in a transaction, so both tables remain unchanged.
- Duplicate product IDs fail because `product_id` is a primary key.
- A restart test creates a new repository object against the same database file and confirms the stock and sales report remain saved.
- The report includes all products, even when their total sold quantity is zero.

## Limitations

- This is a local, single-user command-line application, not a multi-user web application.
- Prices are stored as SQLite `REAL`; a production billing system should use integer minor units (paise/cents) or a decimal-safe approach.
- Soft-deleted products are hidden from the normal list but remain in the database for audit integrity.
