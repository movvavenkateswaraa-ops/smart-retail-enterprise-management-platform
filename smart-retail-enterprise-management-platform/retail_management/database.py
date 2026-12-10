"""Database and business logic (SQLite)."""

import sqlite3
from contextlib import closing
from datetime import date

import pandas as pd

DB = "retail.db"


def connect():
    con = sqlite3.connect(DB)
    con.execute("PRAGMA foreign_keys = ON")
    return con


def init():
    with closing(connect()) as con, con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS suppliers(
            id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL, phone TEXT);
        CREATE TABLE IF NOT EXISTS products(
            id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL,
            price REAL NOT NULL CHECK(price > 0),
            stock INTEGER NOT NULL CHECK(stock >= 0),
            reorder_level INTEGER NOT NULL,
            supplier_id INTEGER NOT NULL REFERENCES suppliers(id));
        CREATE TABLE IF NOT EXISTS sales(
            id INTEGER PRIMARY KEY, sale_date TEXT NOT NULL,
            product_id INTEGER NOT NULL REFERENCES products(id),
            quantity INTEGER NOT NULL, total REAL NOT NULL);
        """)
        if con.execute("SELECT COUNT(*) FROM suppliers").fetchone()[0] == 0:
            con.executemany("INSERT INTO suppliers(name, phone) VALUES(?, ?)",
                            [("Fresh Foods", "000-111"), ("Home Needs", "000-222")])
            con.executemany(
                "INSERT INTO products(name, price, stock, reorder_level, supplier_id) "
                "VALUES(?, ?, ?, ?, ?)",
                [("Rice 5kg", 14, 40, 10, 1), ("Milk 1L", 2, 60, 20, 1),
                 ("Coffee", 7, 8, 10, 1), ("Soap", 1.5, 100, 25, 2),
                 ("Detergent", 6, 30, 10, 2)])


def query(sql, params=()):
    with closing(connect()) as con:
        return pd.read_sql_query(sql, con, params=params)


def add_supplier(name, phone):
    with closing(connect()) as con, con:
        con.execute("INSERT INTO suppliers(name, phone) VALUES(?, ?)", (name, phone))


def add_product(name, price, stock, reorder_level, supplier_id):
    with closing(connect()) as con, con:
        con.execute(
            "INSERT INTO products(name, price, stock, reorder_level, supplier_id) "
            "VALUES(?, ?, ?, ?, ?)", (name, price, stock, reorder_level, supplier_id))


def restock(product_id, quantity):
    if quantity <= 0:
        raise ValueError("Quantity must be positive")
    with closing(connect()) as con, con:
        con.execute("UPDATE products SET stock = stock + ? WHERE id = ?",
                    (quantity, product_id))


def sell(product_id, quantity):
    """Record a sale and reduce stock in one transaction. Returns the bill total."""
    if quantity <= 0:
        raise ValueError("Quantity must be positive")
    with closing(connect()) as con, con:
        updated = con.execute(
            "UPDATE products SET stock = stock - ? WHERE id = ? AND stock >= ?",
            (quantity, product_id, quantity))
        if updated.rowcount == 0:
            raise ValueError("Not enough stock")
        price = con.execute("SELECT price FROM products WHERE id = ?",
                            (product_id,)).fetchone()[0]
        total = round(price * quantity, 2)
        con.execute(
            "INSERT INTO sales(sale_date, product_id, quantity, total) VALUES(?, ?, ?, ?)",
            (date.today().isoformat(), product_id, quantity, total))
    return total
