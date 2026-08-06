"""
Парсинг дат з текстових описів
"""

import dateparser
from datetime import datetime
from config import TIMEZONE


def parse_event(text):
    """Парсить подію та дату з тексту"""
    
    date = dateparser.parse(
        text,
        languages=["uk"],
        settings={
            "PREFER_DATES_FROM": "future",
            "TIMEZONE": TIMEZONE,
            "RETURN_AS_TIMEZONE_AWARE": False
        }
    )

    if not date:
        return None

    # Слова дати для видалення з тексту
    words_to_remove = [
        "сьогодні",
        "завтра",
        "послідзавтра",
        "вчора",
        "через",
        "о",
        "в",
        "於",
        "на",
        "у"
    ]

    clean_text = text
    for word in words_to_remove:
        # Видаляємо слово з початку та кінця
        clean_text = clean_text.replace(word.capitalize(), "").replace(word, "")

    clean_text = clean_text.strip()

    # Якщо текст піший, ніж 3 символи, додаємо оригінальний
    if len(clean_text) < 3:
        clean_text = text

    return {
        "text": clean_text,
        "date": date
    }


def parse_datetime_range(start_text, end_text=None):
    """Парсить діапазон дат"""
    
    start_date = dateparser.parse(
        start_text,
        languages=["uk"],
        settings={
            "PREFER_DATES_FROM": "future",
            "TIMEZONE": TIMEZONE
        }
    )
    
    if end_text:
        end_date = dateparser.parse(
            end_text,
            languages=["uk"],
            settings={
                "PREFER_DATES_FROM": "future",
                "TIMEZONE": TIMEZONE
            }
        )
    else:
        # Якщо кінець не вказаний, беремо той же день
        end_date = start_date.replace(hour=23, minute=59, second=59)
    
    return start_date, end_date


def is_past_date(date):
    """Перевірити, чи дата в минулому"""
    return date < datetime.now()
