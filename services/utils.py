"""
Утиліти для роботи з датами, текстом та іншим
"""

from datetime import datetime, timedelta
import pytz
from config import TIMEZONE


def get_current_time():
    """Отримати поточний час в timezone"""
    tz = pytz.timezone(TIMEZONE)
    return datetime.now(tz)


def format_datetime(dt, format_str="%d.%m.%Y %H:%M"):
    """Форматувати дату у красивий вигляд"""
    if dt:
        return dt.strftime(format_str)
    return "Unknown"


def get_day_name(dt):
    """Отримати назву дня тижня українською"""
    days = {
        0: "Понеділок",
        1: "Вівторок",
        2: "Середа",
        3: "Четвер",
        4: "П'ятниця",
        5: "Субота",
        6: "Неділя"
    }
    return days.get(dt.weekday(), "")


def get_relative_time(dt):
    """Отримати відносний час (завтра, через 2 дня тощо)"""
    now = get_current_time()
    diff = (dt.date() - now.date()).days
    
    if diff == 0:
        return "Сьогодні"
    elif diff == 1:
        return "Завтра"
    elif diff == -1:
        return "Вчора"
    elif diff > 1:
        return f"Через {diff} днів"
    else:
        return f"{abs(diff)} днів тому"


def truncate_text(text, max_length=50):
    """Обрізати текст до довжини"""
    if len(text) > max_length:
        return text[:max_length] + "..."
    return text


def is_valid_time(dt):
    """Перевірити, чи час валідний"""
    return isinstance(dt, datetime)


def parse_time_expression(text):
    """Парсити простих часових виразів"""
    text_lower = text.lower()
    
    expressions = {
        "сьогодні": timedelta(days=0),
        "завтра": timedelta(days=1),
        "послідзавтра": timedelta(days=2),
        "вчора": timedelta(days=-1),
    }
    
    for expr, delta in expressions.items():
        if expr in text_lower:
            return delta
    
    return None
