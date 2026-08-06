import logging
from datetime import datetime

# Налаштування логування
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO,
    handlers=[
        logging.FileHandler('bot.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

def log_event(user_id, action, details=""):
    """Логує дії користувача"""
    logger.info(f"User {user_id} | Action: {action} | {details}")

def log_error(error_msg, exception=None):
    """Логує помилки"""
    if exception:
        logger.error(f"{error_msg} | Exception: {str(exception)}")
    else:
        logger.error(error_msg)
