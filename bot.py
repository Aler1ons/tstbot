from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    filters
)

from config import BOT_TOKEN
from database.db import init_database

from handlers.commands import (
    start,
    events,
    help_command
)

from handlers.messages import (
    handle_message,
    handle_callback
)

from services.scheduler import scheduler
from services.reminder import send_reminders

import logging

logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

logger = logging.getLogger(__name__)


async def post_init(application):
    scheduler.add_job(
        send_reminders,
        "interval",
        seconds=30,
        args=[application]
    )
    scheduler.start()
    logger.info("✅ Планувальник нагадувань запущений")


def main():
    init_database()
    logger.info("✅ База даних ініціалізована")

    app = (
        Application
        .builder()
        .token(BOT_TOKEN)
        .post_init(post_init)
        .build()
    )

    # ВАЖЛИВО: CallbackQueryHandler ПЕРЕД MessageHandler!
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("events", events))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CallbackQueryHandler(handle_callback))  # ← ЦЕ КРИТИЧНО!
    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message)
    )

    logger.info("✅ Telegram Planner запущений")
    logger.info("🚀 Бот готовий отримувати повідомлення...")

    app.run_polling()


if __name__ == "__main__":
    main()