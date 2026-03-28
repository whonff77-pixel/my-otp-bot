import sqlite3
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, ContextTypes

# --- DATABASE SETUP ---
def init_db():
    conn = sqlite3.connect('bot_data.db')
    cursor = conn.cursor()
    cursor.execute('''CREATE TABLE IF NOT EXISTS users 
                      (user_id INTEGER PRIMARY KEY, balance REAL DEFAULT 0.0)''')
    conn.commit()
    conn.close()

def get_all_users():
    conn = sqlite3.connect('bot_data.db')
    cursor = conn.cursor()
    cursor.execute("SELECT user_id FROM users")
    users = cursor.fetchall()
    conn.close()
    return [u[0] for u in users]

def get_balance(user_id):
    conn = sqlite3.connect('bot_data.db')
    cursor = conn.cursor()
    cursor.execute("SELECT balance FROM users WHERE user_id=?", (user_id,))
    result = cursor.fetchone()
    if result:
        balance = result[0]
    else:
        cursor.execute("INSERT INTO users (user_id, balance) VALUES (?, ?)", (user_id, 0.0))
        conn.commit()
        balance = 0.0
    conn.close()
    return balance

def update_balance(user_id, amount):
    conn = sqlite3.connect('bot_data.db')
    cursor = conn.cursor()
    get_balance(user_id) 
    cursor.execute("UPDATE users SET balance = balance + ? WHERE user_id = ?", (amount, user_id))
    conn.commit()
    conn.close()

# --- CONFIGURATION ---
TOKEN = "8701051324:AAGPMNcOumcTgt0Ejsd63WjokFbOas8J4f4"
ADMIN_ID = 8721049145 

RATES = {
    'pak_num': 50, 'egypt_num': 60, 'pal_num': 70, 
    'israel_num': 80, 'ivory_num': 65, 'zimb_num': 75
}

# --- HANDLERS ---

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    user_name = update.message.from_user.first_name
    get_balance(user_id)
    
    keyboard = [
        [InlineKeyboardButton("🇵🇰 Pakistan (50)", callback_data='pak_num'), 
         InlineKeyboardButton("🇪🇬 Egypt (60)", callback_data='egypt_num')],
        [InlineKeyboardButton("🇵🇸 Palestine (70)", callback_data='pal_num'),
         InlineKeyboardButton("🇮🇱 Israel (80)", callback_data='israel_num')],
        [InlineKeyboardButton("💰 Wallet", callback_data='wallet'), 
         InlineKeyboardButton("💳 Add Funds", callback_data='add_money')],
        [InlineKeyboardButton("👨‍💻 Contact Admin", url='https://t.me/Umarpkk')]
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    await update.message.reply_text(
        f"Assalam-o-Alaikum {user_name}!\nYour ID: `{user_id}`\n\nSelect Country for OTP:",
        reply_markup=reply_markup, parse_mode='Markdown'
    )

async def button_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = query.from_user.id
    data = query.data
    await query.answer()
    
    if data in RATES:
        cost = RATES[data]
        bal = get_balance(user_id)
        if bal >= cost:
            update_balance(user_id, -cost)
            await query.edit_message_text(f"✅ **Order Placed!**\n\n{cost} PKR deduct ho gaye.\nAdmin (@Umarpkk) ko apni ID bhej kar number lein.", parse_mode='Markdown')
            await context.bot.send_message(chat_id=ADMIN_ID, text=f"🔔 **NEW ORDER!**\nUser: `{user_id}`\nCountry: {data}")
        else:
            await query.edit_message_text(f"❌ **Low Balance!**\nPrice: {cost} PKR\nYour Bal: {bal} PKR")
    
    elif data == 'wallet':
        bal = get_balance(user_id)
        await query.edit_message_text(f"💰 **Your Balance:** {bal} PKR\nID: `{user_id}`")
    
    elif data == 'add_money':
        await query.edit_message_text("💳 **Payment Method:**\nNayaPay: `03112810599`\n\nScreenshot bhejein: @Umarpkk")

async def add_money_admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.from_user.id != ADMIN_ID: return
    try:
        target_id = int(context.args[0])
        amount = float(context.args[1])
        update_balance(target_id, amount)
        await update.message.reply_text(f"✅ Added {amount} to {target_id}")
        await context.bot.send_message(chat_id=target_id, text=f"💰 Account Updated! +{amount} PKR")
    except:
        await update.message.reply_text("Usage: `/add ID Amount` (Example: /add 12345 500)")

async def broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.from_user.id != ADMIN_ID: return
    msg = " ".join(context.args)
    if not msg: return
    users = get_all_users()
    for u_id in users:
        try:
            await context.bot.send_message(chat_id=u_id, text=f"📢 **ANNOUNCEMENT:**\n\n{msg}", parse_mode='Markdown')
        except: continue
    await update.message.reply_text("✅ Broadcast sent!")

if __name__ == '__main__':
    init_db()
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("add", add_money_admin))
    app.add_handler(CommandHandler("broadcast", broadcast))
    app.add_handler(CallbackQueryHandler(button_handler))
    print("Bot is LIVE...")
    app.run_polling()
  
