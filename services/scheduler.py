"""
Планувальник для автоматичних нагадувань
"""

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from services.reminder import send_reminders
import logging

logger = logging.getLogger(__name__)

# Глобальний екземпляр планувальника
scheduler = AsyncIOScheduler()


def start_scheduler(app):
    """Запустити планувальник (застаріло, використовувати post_init у bot.py)"""
    
    scheduler.add_job(
        send_reminders,
        "interval",
        seconds=30,
        args=[app]
    )

    scheduler.start()
    logger.info("✅ Планувальник запущений")
