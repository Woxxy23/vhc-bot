import json
ADMIN_IDS = [986688734, 5082760438]

from telegram import Update, ReplyKeyboardMarkup, KeyboardButton
from telegram.ext import (
    Application, CommandHandler, MessageHandler, filters,
    ConversationHandler, ContextTypes
)

BOOKS_FILE = "books.json"

ADD, UPDATE, RETURN, REMOVE = range(4)

def load_books():
    try:
        with open(BOOKS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        return {}

def save_books(books):
    with open(BOOKS_FILE, 'w', encoding='utf-8') as f:
        json.dump(books, f, ensure_ascii=False, indent=2)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id

    keyboard = [
        [KeyboardButton("📚 Книги ВХЦ")],
        [KeyboardButton("📝 Выдать книгу")],
        [KeyboardButton("🔙 Вернуть книгу")]
    ]

    if user_id in ADMIN_IDS:
        keyboard.extend([
            [KeyboardButton("➕ Добавить книгу")],
            [KeyboardButton("🗑️ Удалить книгу")]
        ])
        message = "👋 Привет, админ! Выберите действие:"
    else:
        message = "👋 Привет! У вас ограниченный доступ. Выберите действие:"

    reply_markup = ReplyKeyboardMarkup(keyboard, resize_keyboard=True)

    await update.message.reply_text(message, reply_markup=reply_markup)
async def show_books(update: Update, context: ContextTypes.DEFAULT_TYPE):
    books = load_books()
    if not books:
        await update.message.reply_text("Список книг пуст.")
        return

    msg = "📚 Список книг:\n"
    for name, info in books.items():
        if info["available"]:
            status = "✅ в наличии"
        else:
            status = f"❌ у {info['holder']} до {info['until']}"
        msg += f"\n• {name} — {status}"
    await update.message.reply_text(msg)

async def add_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Введи название книги и место (пример: Гарри Поттер, Полка 3):")
    return ADD

async def add_book(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    parts = text.split(",", 1)
    if len(parts) != 2:
        await update.message.reply_text("⚠️ Формат: Название, Местоположение")
        return ADD

    name, location = parts[0].strip(), parts[1].strip()
    books = load_books()
    books[name] = {
        "available": True,
        "holder": None,
        "until": None,
        "location": location
    }
    save_books(books)
    await update.message.reply_text(f"✅ Книга «{name}» добавлена.")
    return ConversationHandler.END

async def update_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Введи данные (пример: Гарри Поттер, Иван, 2025-08-10, Кабинет 5):")
    return UPDATE

async def update_book(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    parts = text.split(",", 3)
    if len(parts) != 4:
        await update.message.reply_text("⚠️ Формат: Название, Кому, До даты, Где")
        return UPDATE

    name, holder, until, location = [p.strip() for p in parts]
    books = load_books()

    if name not in books:
        await update.message.reply_text("❌ Такой книги нет.")
        return UPDATE

    books[name]["available"] = False
    books[name]["holder"] = holder
    books[name]["until"] = until
    books[name]["location"] = location
    save_books(books)
    await update.message.reply_text(f"📕 Книга «{name}» выдана {holder}.")
    return ConversationHandler.END

async def return_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Введи название книги для возврата:")
    return RETURN

async def return_book(update: Update, context: ContextTypes.DEFAULT_TYPE):
    name = update.message.text.strip()
    books = load_books()

    if name not in books:
        await update.message.reply_text("❌ Такой книги нет.")
        return RETURN

    books[name]["available"] = True
    books[name]["holder"] = None
    books[name]["until"] = None
    save_books(books)
    await update.message.reply_text(f"✅ Книга «{name}» возвращена.")
    return ConversationHandler.END
async def remove_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Введи название книги для удаления:")
    return REMOVE

async def remove_book(update: Update, context: ContextTypes.DEFAULT_TYPE):
    name = update.message.text.strip()
    books = load_books()

    if name in books:
        del books[name]
        save_books(books)
        await update.message.reply_text(f"🗑️ Книга «{name}» удалена.")
    else:
        await update.message.reply_text("❌ Такой книги нет.")
    return ConversationHandler.END

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("❌ Операция отменена.")
    return ConversationHandler.END

def main():
    app = Application.builder().token("8314450251:AAEfJeKqbf4fFiSUzGdHNyVGgz0N0X4X5AI").build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.Regex("^📚 Книги ВХЦ$"), show_books))

    app.add_handler(ConversationHandler(
        entry_points=[MessageHandler(filters.Regex("^➕ Добавить книгу$"), add_start)],
        states={ADD: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_book)]},
        fallbacks=[CommandHandler("cancel", cancel)],
    ))

    app.add_handler(ConversationHandler(
        entry_points=[MessageHandler(filters.Regex("^📝 Выдать книгу$"), update_start)],
        states={UPDATE: [MessageHandler(filters.TEXT & ~filters.COMMAND, update_book)]},
        fallbacks=[CommandHandler("cancel", cancel)],
    ))

    app.add_handler(ConversationHandler(
        entry_points=[MessageHandler(filters.Regex("^🔙 Вернуть книгу$"), return_start)],
        states={RETURN: [MessageHandler(filters.TEXT & ~filters.COMMAND, return_book)]},
        fallbacks=[CommandHandler("cancel", cancel)],
    ))

    app.add_handler(ConversationHandler(
        entry_points=[MessageHandler(filters.Regex("^🗑️ Удалить книгу$"), remove_start)],
        states={REMOVE: [MessageHandler(filters.TEXT & ~filters.COMMAND, remove_book)]},
        fallbacks=[CommandHandler("cancel", cancel)],
    ))

    print("Бот запущен...")
    app.run_polling()

if __name__ == '__main__':
    main()