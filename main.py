# main.py
import telebot
from telebot.types import Message
import database as db
import buttons
import time

TOKEN = "8018029077:AAG5HHlEHYaoes6YbbyAxSWIraSYI61qeX0"
bot = telebot.TeleBot(TOKEN)

db.setup()

user_state = {}
temp_data = {}
current_shop_id = {}  # chat_id -> shop_id mapping

# ================= START =================
@bot.message_handler(commands=["start"])
def start(msg: Message):
    chat_id = msg.chat.id
    user_state[chat_id] = "register_name"
    bot.send_message(chat_id, "Assalomu alaykum! Ismingizni kiriting:")

# ================= MAIN HANDLER =================
@bot.message_handler(func=lambda m: True)
def main_handler(msg: Message):
    chat_id = msg.chat.id
    text = msg.text

    # RO‘YXATDAN O‘TISH TEKSHIRUVI
    if user_state.get(chat_id) is None and current_shop_id.get(chat_id) is None and text != "/start":
        bot.send_message(chat_id, "❌ Avval /start bilan ro‘yxatdan o‘ting!")
        return

    # ------------------ RO‘YXATDAN O‘TISH ------------------
    if user_state.get(chat_id) == "register_name":
        temp_data[chat_id] = {"username": text}
        user_state[chat_id] = "register_shop_name"
        bot.send_message(chat_id, "Do‘kon nomini kiriting:")

    elif user_state.get(chat_id) == "register_shop_name":
        temp_data[chat_id]["shop_name"] = text
        user_state[chat_id] = "register_shop_code"
        bot.send_message(chat_id, "Do‘kon kodini kiriting:")

    elif user_state.get(chat_id) == "register_shop_code":
        temp_data[chat_id]["shop_code"] = text
        shop_id = db.get_or_create_shop(temp_data[chat_id]["shop_name"], temp_data[chat_id]["shop_code"])
        current_shop_id[chat_id] = shop_id
        db.add_user(temp_data[chat_id]["username"], shop_id)
        user_state.pop(chat_id)
        temp_data.pop(chat_id)
        bot.send_message(chat_id, "✅ Ro‘yxatdan o‘tish muvaffaqiyatli!", reply_markup=buttons.main_menu())
        return

    # ------------------ MENYU ------------------
    if text == "➕ Mahsulot qo‘shish":
        user_state[chat_id] = "add_name"
        bot.send_message(chat_id, "Mahsulot nomini kiriting:", reply_markup=buttons.back())

    elif text == "🛒 Sotuv qo‘shish":
        user_state[chat_id] = "sell_name"
        bot.send_message(chat_id, "Sotilayotgan mahsulot nomini kiriting:", reply_markup=buttons.back())

    elif text == "📦 Mahsulotlar":
        products = db.get_products(current_shop_id.get(chat_id))
        if not products:
            bot.send_message(chat_id, "Hozircha mahsulot yo‘q.")
        else:
            msg_text = "📦 Mahsulotlar:\n"
            for p in products:
                msg_text += f"• {p[1]} — {p[2]} {p[3]} — Kelish: {p[4]} — Sotish: {p[5]}\n"
            bot.send_message(chat_id, msg_text)

    elif text == "📊 Kunlik hisobot":
        report = db.get_daily_report(current_shop_id.get(chat_id))
        if not report:
            bot.send_message(chat_id, "Bugun hali sotuvlar yo‘q.")
        else:
            msg_text = "📊 Bugungi sotuvlar:\n"
            total = 0
            for name, qty, sale_price in report:
                msg_text += f"• {name}: {qty} — {sale_price*qty}\n"
                total += sale_price*qty
            msg_text += f"\n💰 Jami tushum: {total}"
            bot.send_message(chat_id, msg_text)

    elif text == "⬅️ Orqaga":
        user_state.pop(chat_id, None)
        temp_data.pop(chat_id, None)
        bot.send_message(chat_id, "Menyu:", reply_markup=buttons.main_menu())

    # ------------------ MAHSULOT QO‘SHISH (UNIT → QTY) ------------------
    elif user_state.get(chat_id) == "add_name":
        temp_data[chat_id] = {"name": text}
        user_state[chat_id] = "add_unit"
        bot.send_message(chat_id, "Birlikni tanlang (dona/kg/litr):", reply_markup=buttons.unit_buttons())

    elif user_state.get(chat_id) == "add_unit":
        if text not in ["dona", "kg", "litr"]:
            bot.send_message(chat_id, "Iltimos birlikni tanlang (dona/kg/litr).")
            return
        temp_data[chat_id]["unit"] = text
        user_state[chat_id] = "add_qty"
        bot.send_message(chat_id, "Miqdor kiriting:")

    elif user_state.get(chat_id) == "add_qty":
        try:
            qty = float(text.replace(',', '.'))
            temp_data[chat_id]["qty"] = qty
            user_state[chat_id] = "add_purchase"
            bot.send_message(chat_id, "Kelish narxini kiriting:")
        except:
            bot.send_message(chat_id, "❗ Faqat son kiriting!")

    elif user_state.get(chat_id) == "add_purchase":
        try:
            purchase = float(text.replace(',', '.'))
            temp_data[chat_id]["purchase"] = purchase
            user_state[chat_id] = "add_sale"
            bot.send_message(chat_id, "Sotish narxini kiriting:")
        except:
            bot.send_message(chat_id, "❗ Faqat son kiriting!")

    elif user_state.get(chat_id) == "add_sale":
        try:
            sale = float(text.replace(',', '.'))
            data = temp_data[chat_id]
            db.add_product(current_shop_id.get(chat_id), data["name"], data["qty"], data["unit"], data["purchase"], sale)
            user_state.pop(chat_id)
            temp_data.pop(chat_id)
            bot.send_message(chat_id, "✅ Mahsulot qo‘shildi!", reply_markup=buttons.main_menu())
        except:
            bot.send_message(chat_id, "❗ Faqat son kiriting!")

    # ------------------ SOTUV (UNIT → QTY) ------------------
    elif user_state.get(chat_id) == "sell_name":
        products = db.get_products(current_shop_id.get(chat_id))
        selected = None
        for p in products:
            if p[1].lower() == text.lower():
                selected = p
                break
        if not selected:
            bot.send_message(chat_id, "❌ Bunday mahsulot yo‘q!")
            return
        temp_data[chat_id] = {"product": selected}
        user_state[chat_id] = "sell_unit"
        bot.send_message(chat_id, "Birlikni tanlang (dona/kg/litr):", reply_markup=buttons.unit_buttons())

    elif user_state.get(chat_id) == "sell_unit":
        if text not in ["dona", "kg", "litr"]:
            bot.send_message(chat_id, "Iltimos birlikni tanlang (dona/kg/litr).")
            return
        temp_data[chat_id]["unit"] = text
        user_state[chat_id] = "sell_qty"
        bot.send_message(chat_id, "Miqdor kiriting:")

    elif user_state.get(chat_id) == "sell_qty":
        try:
            qty = float(text.replace(',', '.'))
            temp_data[chat_id]["qty"] = qty
            user_state[chat_id] = "sell_price"
            bot.send_message(chat_id, f"Sotish narxini kiriting (Kelish narxi: {temp_data[chat_id]['product'][4]}):")
        except:
            bot.send_message(chat_id, "❗ Faqat son kiriting!")

    elif user_state.get(chat_id) == "sell_price":
        try:
            price = float(text.replace(',', '.'))
            product = temp_data[chat_id]["product"]
            if price < product[4]:
                bot.send_message(chat_id, "⚠ Sotish narxi kelish narxidan past!")
            temp_data[chat_id]["sale_price"] = price
            user_state[chat_id] = "sell_confirm"
            bot.send_message(chat_id, "Mahsulotni sotilsinmi? (ha/yo‘q)")
        except:
            bot.send_message(chat_id, "❗ Faqat son kiriting!")

    elif user_state.get(chat_id) == "sell_confirm":
        if text.lower() == "ha":
            product = temp_data[chat_id]["product"]
            qty = temp_data[chat_id]["qty"]
            price = temp_data[chat_id]["sale_price"]
            status, _ = db.sell_product(current_shop_id.get(chat_id), product[0], qty, price)
            if status == "ok":
                bot.send_message(chat_id, "✔ Sotuv amalga oshirildi!", reply_markup=buttons.main_menu())
            elif status == "not_enough":
                bot.send_message(chat_id, "❌ Omborda yetarli mahsulot yo‘q!", reply_markup=buttons.main_menu())
        else:
            bot.send_message(chat_id, "Menyu:", reply_markup=buttons.main_menu())
        user_state.pop(chat_id)
        temp_data.pop(chat_id)

# ================= BOTNI ISHGA TUSHIRISH =================
if __name__ == "__main__":
    print("Bot ishga tushdi...")
    bot.infinity_polling(timeout=60)
