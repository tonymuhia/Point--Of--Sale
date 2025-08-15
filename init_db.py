# init_db.py
import sqlite3
from datetime import datetime

conn = sqlite3.connect('database.db')
c = conn.cursor()

# Users table
c.execute('''
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    first_name TEXT,
    last_name TEXT,
    phone TEXT,
    username TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,
    role TEXT NOT NULL
)
''')

# Insert default admin and cashier
c.execute('''
INSERT OR IGNORE INTO users (first_name, last_name, phone, username, password, role)
VALUES (?, ?, ?, ?, ?, ?)
''', ('Admin', 'User', '0700000000', 'admin', 'admin123', 'admin'))

c.execute('''
INSERT OR IGNORE INTO users (first_name, last_name, phone, username, password, role)
VALUES (?, ?, ?, ?, ?, ?)
''', ('Cashier', 'One', '0700000001', 'cashier', 'cash123', 'user'))

# Products table
c.execute('''
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    description TEXT,
    price REAL NOT NULL,
    stock INTEGER NOT NULL,
    image TEXT,
    created_at TEXT
)
''')

# Sales table (CORRECTED)
c.execute('''
CREATE TABLE IF NOT EXISTS sales (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    timestamp TEXT NOT NULL,
    total_amount REAL NOT NULL,
    payment_type TEXT NOT NULL,
    paid_amount REAL NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id)
)
''')

# Sales Items table (CORRECTED)
c.execute('''
CREATE TABLE IF NOT EXISTS sales_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    sale_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    quantity INTEGER NOT NULL,
    price REAL NOT NULL,
    FOREIGN KEY(sale_id) REFERENCES sales(id),
    FOREIGN KEY(product_id) REFERENCES products(id)
)
''')

# Purchases table
c.execute('''
CREATE TABLE IF NOT EXISTS purchases (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id INTEGER NOT NULL,
    quantity INTEGER NOT NULL,
    purchase_date TEXT NOT NULL,
    FOREIGN KEY(product_id) REFERENCES products(id)
)
''')

conn.commit()
conn.close()
