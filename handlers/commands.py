from telegram import Update
from telegram.ext import ContextTypes
from handlers.buttons import main_keyboard


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /start"""

    await update.message.reply_text(
        "🤖 Привіт! Я твій персональний планувальник.\n\n"
        "Я можу:\n"
        "📅 Створювати нагадування\n"
        "⏰ Нагадувати тобі в потрібний час\n"
        "📋 Керувати твоїми справами\n"
        "🔁 Налаштувати повторення подій\n\n"
        "Приклади команд:\n"
        "• Нагадай завтра о 18:00 купити продукти\n"
        "• Через 2 години позвонити\n"
        "• В понеділок о 9 зустріч\n"
        "• Видали останню подію\n"
        "• Що завтра?\n\n"
        "Натисни кнопку нижче для початку! 👇",
        reply_markup=main_keyboard()
    )


async def events(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /events"""

    await update.message.reply_text(
        "📅 Натисни кнопку 'Події' в меню",
        reply_markup=main_keyboard()
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /help"""
    
    help_text = """
🤖 Як користуватися Telegram Planner:

📅 ДОДАВАННЯ ПОДІЙ:
• Нагадай завтра о 18:00 купити продукти
• Через 2 години позвонити мамі
• В понеділок о 9:00 зустріч
• 15 серпня о 15:00 тренування

⏰ ФОРМАТИ ЧАСУ:
• завтра, послідзавтра, сьогодні
• через 2 години, через 30 хвилин
• понеділок, вівторок тощо
• о 18:00, в 18:00

🗑 ВИДАЛЕННЯ:
• Видали останню подію
• Видали стоматолога
• Видали всі события завтра

✏️ РЕДАГУВАННЯ:
• Натисни 'Редагувати' в меню
• Вибери подію та змінюй дату/час/назву

🔁 ПОВТОРЕННЯ:
• При додаванні можна встановити повторення

🔍 ПОШУК:
• Натисни 'Пошук' і вибери період
• Або напиши "Що завтра?"

✅ ПОЗНАЧЕННЯ ЯК ВИКОНАНУ:
• Натисни "Виконано" або "Готово тренування"
• Або натисни кнопку при нагадуванні
"""

    await update.message.reply_text(help_text, reply_markup=main_keyboard())