# buttons.py
from telebot.types import ReplyKeyboardMarkup, KeyboardButton

def main_menu():
    kb = ReplyKeyboardMarkup(resize_keyboard=True)
    kb.add("➕ Mahsulot qo‘shish", "📦 Mahsulotlar")
    kb.add("🛒 Sotuv qo‘shish", "📊 Kunlik hisobot")
    return kb

def back():
    kb = ReplyKeyboardMarkup(resize_keyboard=True)
    kb.add("⬅️ Orqaga")
    return kb

def unit_buttons():
    kb = ReplyKeyboardMarkup(resize_keyboard=True)
    kb.add("dona", "kg", "litr")
    kb.add("⬅️ Orqaga")
    return kb
