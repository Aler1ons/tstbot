from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    filters,
    ConversationHandler
)

from config import BOT_TOKEN

from database.db import init_database

from handlers.commands import (
    start,
    events,
    help_command,
    add_event_button,
    add_event_date,
    add_event_time,
    add_event_name,
    add_event_remind,
    search_button,
    search_by_period,
    cancel_handler,
    ADD_EVENT_DATE,
    ADD_EVENT_TIME,
    ADD_EVENT_NAME,
    ADD_EVENT_REMIND,
    SEARCH_STATE
)

from handlers.messages import (
    handle_message,
    handle_callback
)

from services.scheduler import scheduler
from services.reminder import send_reminders

import logging

# Налаштування логування
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

logger = logging.getLogger(__name__)


async def post_init(application):
    """Запуск планувальника після ініціалізації"""

    scheduler.add_job(
        send_reminders,
        "interval",
        seconds=30,
        args=[application]
    )

    scheduler.start()

    logger.info("✅ Планувальник нагадувань запущений")


def main():
    """Основна функція запуску"""

    # Ініціалізація бази даних
    init_database()
    logger.info("✅ База даних ініціалізована")

    # Створення бота
    app = (
        Application
        .builder()
        .token(BOT_TOKEN)
        .post_init(post_init)
        .build()
    )

    # Команда /start
    app.add_handler(
        CommandHandler("start", start)
    )

    # Команда /events
    app.add_handler(
        CommandHandler("events", events)
    )

    # Команда /help
    app.add_handler(
        CommandHandler("help", help_command)
    )

    # Обробка натискання кнопок (InlineKeyboardButton)
    app.add_handler(
        CallbackQueryHandler(handle_callback)
    )

    # Всі звичайні текстові повідомлення
    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            handle_message
        )
    )

    logger.info("✅ Telegram Planner запущений")
    logger.info("🚀 Бот готовий отримувати повідомлення...")

    app.run_polling()


if __name__ == "__main__":
    main()
