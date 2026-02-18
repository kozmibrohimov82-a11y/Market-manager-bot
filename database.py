# database.py
import sqlite3
from datetime import datetime

DB_NAME = "store.db"

def connect():
    return sqlite3.connect(DB_NAME, check_same_thread=False)


def setup():
    db = connect()
    cr = db.cursor()

    # Do'konlar
    cr.execute("""
        CREATE TABLE IF NOT EXISTS shops (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            code TEXT,
            UNIQUE(name, code)
        )
    """)

    # Foydalanuvchilar
    cr.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            shop_id INTEGER,
            FOREIGN KEY(shop_id) REFERENCES shops(id)
        )
    """)

    # Mahsulotlar
    cr.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            shop_id INTEGER,
            name TEXT,
            qty REAL,
            unit TEXT,
            purchase_price REAL,
            sale_price REAL,
            UNIQUE(shop_id, name),
            FOREIGN KEY(shop_id) REFERENCES shops(id)
        )
    """)

    # Sotuvlar
    cr.execute("""
        CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            shop_id INTEGER,
            product_id INTEGER,
            qty REAL,
            sale_price REAL,
            date TEXT,
            FOREIGN KEY(shop_id) REFERENCES shops(id),
            FOREIGN KEY(product_id) REFERENCES products(id)
        )
    """)

    db.commit()
    db.close()


# ===========================
# Do'kon qo‘shish yoki olish
# ===========================
def get_or_create_shop(name, code):
    db = connect()
    cr = db.cursor()
    cr.execute("SELECT id FROM shops WHERE name=? AND code=?", (name, code))
    shop = cr.fetchone()
    if shop:
        shop_id = shop[0]
    else:
        cr.execute("INSERT INTO shops(name, code) VALUES(?,?)", (name, code))
        shop_id = cr.lastrowid
        db.commit()
    db.close()
    return shop_id


# ===========================
# Foydalanuvchi qo‘shish
# ===========================
def add_user(username, shop_id):
    db = connect()
    cr = db.cursor()
    cr.execute("SELECT id FROM users WHERE username=? AND shop_id=?", (username, shop_id))
    user = cr.fetchone()
    if not user:
        cr.execute("INSERT INTO users(username, shop_id) VALUES(?,?)", (username, shop_id))
        db.commit()
    db.close()


# ===========================
# Mahsulot qo‘shish yoki yangilash
# ===========================
def add_product(shop_id, name, qty, unit, purchase_price, sale_price):
    db = connect()
    cr = db.cursor()
    cr.execute("SELECT qty FROM products WHERE shop_id=? AND name=?", (shop_id, name))
    product = cr.fetchone()
    if product:
        new_qty = product[0] + qty
        cr.execute("""UPDATE products 
                      SET qty=?, purchase_price=?, sale_price=? 
                      WHERE shop_id=? AND name=?""",
                   (new_qty, purchase_price, sale_price, shop_id, name))
    else:
        cr.execute("""INSERT INTO products(shop_id, name, qty, unit, purchase_price, sale_price)
                      VALUES(?,?,?,?,?,?)""",
                   (shop_id, name, qty, unit, purchase_price, sale_price))
    db.commit()
    db.close()


# ===========================
# Mahsulotlar ro‘yxati
# ===========================
def get_products(shop_id):
    db = connect()
    cr = db.cursor()
    cr.execute("SELECT id, name, qty, unit, purchase_price, sale_price FROM products WHERE shop_id=?", (shop_id,))
    data = cr.fetchall()
    db.close()
    return data  # list of tuples


# ===========================
# Sotuv qo‘shish
# ===========================
def sell_product(shop_id, product_id, qty, sale_price):
    db = connect()
    cr = db.cursor()
    # Ombordagi miqdor
    cr.execute("SELECT qty, purchase_price FROM products WHERE id=? AND shop_id=?", (product_id, shop_id))
    product = cr.fetchone()
    if not product:
        db.close()
        return "not_exist", None
    current_qty, purchase_price = product
    if qty > current_qty:
        db.close()
        return "not_enough", purchase_price
    # Sotuvni qo‘shish
    cr.execute("UPDATE products SET qty=? WHERE id=? AND shop_id=?", (current_qty-qty, product_id, shop_id))
    cr.execute("INSERT INTO sales(shop_id, product_id, qty, sale_price, date) VALUES(?,?,?,?,?)",
               (shop_id, product_id, qty, sale_price, datetime.now().strftime("%Y-%m-%d")))
    db.commit()
    db.close()
    return "ok", purchase_price


# ===========================
# Kunlik hisobot
# ===========================
def get_daily_report(shop_id):
    today = datetime.now().strftime("%Y-%m-%d")
    db = connect()
    cr = db.cursor()
    cr.execute("""SELECT p.name, s.qty, s.sale_price 
                  FROM sales s 
                  JOIN products p ON s.product_id = p.id 
                  WHERE s.shop_id=? AND s.date=?""", (shop_id, today))
    data = cr.fetchall()
    db.close()
    return data
