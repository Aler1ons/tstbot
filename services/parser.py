import re
from datetime import datetime, timedelta
import calendar
import pytz

from config import TIMEZONE


def _now():
    tz = pytz.timezone(TIMEZONE)
    return datetime.now(tz).replace(tzinfo=None)


def _extract_time(text):
    """
    Витягує конкретний час із тексту.

    Підтримує:
    15
    15:00
    о 15
    о 15:30
    в 9
    в 09:45
    9 ранку
    8 вечора
    """

    text = text.lower()

    # 15:30 / 9:05
    match = re.search(
        r'(?<!\d)(\d{1,2}):(\d{2})(?!\d)',
        text
    )

    if match:
        hour = int(match.group(1))
        minute = int(match.group(2))

        if 0 <= hour <= 23 and 0 <= minute <= 59:
            return hour, minute

    # о 15 / в 15 / на 15
    match = re.search(
        r'(?:о|в|на)\s*(\d{1,2})(?!\d)',
        text
    )

    if match:
        hour = int(match.group(1))

        if 0 <= hour <= 23:
            minute = 0

            # Ранок
            if re.search(
                r'(?:\d{1,2})(?:[:]\d{2})?\s*(?:ранку|ранок|ранці)',
                text
            ):
                if hour == 12:
                    hour = 0

            # Вечір
            elif re.search(
                r'(?:\d{1,2})(?:[:]\d{2})?\s*(?:вечора|вечером|вечір|вечері)',
                text
            ):
                if hour < 12:
                    hour += 12

            # Ніч
            elif re.search(
                r'(?:\d{1,2})(?:[:]\d{2})?\s*(?:ночі|ночью|ніч)',
                text
            ):
                if hour == 12:
                    hour = 0

            return hour, minute

    return None


def _extract_day_period(text):
    """
    Розуміє:
    вранці -> 08:00
    в обід -> 12:00
    після обіду -> 14:00
    ввечері -> 18:00
    вночі -> 02:00
    """

    text = text.lower()

    if any(
        phrase in text
        for phrase in [
            "вранці",
            "зранку",
            "з ранку",
            "ранку",
            "ранок"
        ]
    ):
        return 8, 0

    if "після обіду" in text:
        return 14, 0

    if any(
        phrase in text
        for phrase in [
            "в обід",
            "обід",
            "вдень",
            "полудень"
        ]
    ):
        return 12, 0

    if any(
        phrase in text
        for phrase in [
            "ввечері",
            "вечером",
            "вечора",
            "вечір",
            "вечері"
        ]
    ):
        return 18, 0

    if any(
        phrase in text
        for phrase in [
            "вночі",
            "ночью",
            "ночі",
            "в ночі",
            "ніч"
        ]
    ):
        return 2, 0

    return None


def _next_weekday(now, weekday):
    """
    Найближчий відповідний день тижня в майбутньому.
    """

    days_ahead = weekday - now.weekday()

    if days_ahead <= 0:
        days_ahead += 7

    return now + timedelta(days=days_ahead)


def _parse_relative(text, now):
    """
    Через X секунд/хвилин/годин/днів/тижнів.
    """

    # Через X секунд
    match = re.search(
        r'(?:через|за)\s+(\d+)\s+'
        r'(?:секунд|секунди|сек|с\.)',
        text
    )

    if match:
        return now + timedelta(
            seconds=int(match.group(1))
        )

    # Через хвилину
    if re.search(
        r'(?:через|за)\s+'
        r'(?:хвилину|хвилинку|1\s+хвилину)',
        text
    ):
        return now + timedelta(minutes=1)

    # Через X хвилин
    match = re.search(
        r'(?:через|за)\s+(\d+)\s+'
        r'(?:хвилин|хвилини|хвил|хв\.)',
        text
    )

    if match:
        return now + timedelta(
            minutes=int(match.group(1))
        )

    # Півгодини
    if re.search(
        r'(?:через|за)\s+півгодини',
        text
    ):
        return now + timedelta(minutes=30)

    # Через годину
    if re.search(
        r'(?:через|за)\s+'
        r'(?:годину|годиночку|1\s+годину)',
        text
    ):
        return now + timedelta(hours=1)

    # Через X годин
    match = re.search(
        r'(?:через|за)\s+(\d+)\s+'
        r'(?:годин|години|год|час|часи)',
        text
    )

    if match:
        return now + timedelta(
            hours=int(match.group(1))
        )

    # Через день
    if re.search(
        r'через\s+(?:день|1\s+день)',
        text
    ):
        return now + timedelta(days=1)

    # Через X днів
    match = re.search(
        r'(?:через|за)\s+(\d+)\s+'
        r'(?:днів|дня|день)',
        text
    )

    if match:
        return now + timedelta(
            days=int(match.group(1))
        )

    # Через тиждень
    if re.search(
        r'(?:через|за)\s+'
        r'(?:тиждень|неділю)',
        text
    ):
        return now + timedelta(weeks=1)

    # Через X тижнів
    match = re.search(
        r'(?:через|за)\s+(\d+)\s+'
        r'(?:тижнів|тижні|тиждень)',
        text
    )

    if match:
        return now + timedelta(
            weeks=int(match.group(1))
        )

    return None


def _parse_specific_date(text, now):
    """
    Наприклад:
    15 серпня
    1 вересня
    25 грудня
    """

    months = {
        "січня": 1,
        "січень": 1,
        "лютого": 2,
        "лютий": 2,
        "березня": 3,
        "березень": 3,
        "квітня": 4,
        "квітень": 4,
        "травня": 5,
        "травень": 5,
        "червня": 6,
        "червень": 6,
        "липня": 7,
        "липень": 7,
        "серпня": 8,
        "серпень": 8,
        "вересня": 9,
        "вересень": 9,
        "жовтня": 10,
        "жовтень": 10,
        "листопада": 11,
        "листопад": 11,
        "грудня": 12,
        "грудень": 12,
    }

    for month_name, month_num in months.items():

        match = re.search(
            rf'(\d{{1,2}})\s+{month_name}',
            text
        )

        if not match:
            continue

        day = int(match.group(1))

        year = now.year

        if (
            month_num < now.month
            or (
                month_num == now.month
                and day < now.day
            )
        ):
            year += 1

        try:
            return datetime(
                year,
                month_num,
                day
            )
        except ValueError:
            return None

    return None


def parse_relative_time(text):
    """
    Основний парсер.

    ВАЖЛИВО:
    Спочатку визначаємо дату,
    потім конкретний час.

    Завдяки цьому:
    "завтра 15:00"
    НЕ перетворюється на
    "завтра + поточний час".
    """

    if not text:
        return None

    text = text.lower().strip()

    now = _now()

    # ==========================================================
    # 1. ВІДНОСНИЙ ЧАС
    # ==========================================================

    relative = _parse_relative(
        text,
        now
    )

    if relative:

        # Якщо "через 2 години о 15"
        # конкретний час має пріоритет.
        extracted_time = _extract_time(text)

        if extracted_time:

            hour, minute = extracted_time

            base_date = relative.date()

            return datetime(
                base_date.year,
                base_date.month,
                base_date.day,
                hour,
                minute,
                0
            )

        return relative.replace(
            second=0,
            microsecond=0
        )

    # ==========================================================
    # 2. ВИЗНАЧАЄМО ДАТУ
    # ==========================================================

    target_date = None

    # Сьогодні
    if "сьогодні" in text:
        target_date = now

    # Завтра
    elif "завтра" in text:
        target_date = now + timedelta(days=1)

    # Післязавтра
    elif "післязавтра" in text:
        target_date = now + timedelta(days=2)

    # ==========================================================
    # 3. ДЕНЬ ТИЖНЯ
    # ==========================================================

    if target_date is None:

        days_map = {
            "понеділок": 0,
            "пн": 0,

            "вівторок": 1,
            "вт": 1,

            "середа": 2,
            "середу": 2,
            "ср": 2,

            "четвер": 3,
            "чт": 3,

            "п'ятниця": 4,
            "п'ятницю": 4,
            "пятниця": 4,
            "пт": 4,

            "субота": 5,
            "суботу": 5,
            "сб": 5,

            "неділя": 6,
            "неділю": 6,
            "нд": 6,
        }

        for day_name, weekday in days_map.items():

            if day_name in text:

                target_date = _next_weekday(
                    now,
                    weekday
                )

                break

    # ==========================================================
    # 4. КОНКРЕТНА ДАТА
    # ==========================================================

    if target_date is None:

        target_date = _parse_specific_date(
            text,
            now
        )

    # ==========================================================
    # 5. ЯКЩО ДАТИ НЕМАЄ
    # ==========================================================

    if target_date is None:

        # Якщо є тільки час,
        # використовуємо сьогодні.
        extracted_time = _extract_time(
            text
        )

        if extracted_time:

            hour, minute = extracted_time

            result = now.replace(
                hour=hour,
                minute=minute,
                second=0,
                microsecond=0
            )

            # Якщо цей час уже минув —
            # переносимо на завтра.
            if result <= now:

                result += timedelta(
                    days=1
                )

            return result

        return None

    # ==========================================================
    # 6. ВИЗНАЧАЄМО ЧАС
    # ==========================================================

    extracted_time = _extract_time(
        text
    )

    if extracted_time:

        hour, minute = extracted_time

    else:

        day_period = _extract_day_period(
            text
        )

        if day_period:

            hour, minute = day_period

        else:

            # Якщо дата є, але час не вказаний,
            # залишаємо 10:00.
            hour = 10
            minute = 0

    # ==========================================================
    # 7. ФІНАЛЬНИЙ DATETIME
    # ==========================================================

    return datetime(
        target_date.year,
        target_date.month,
        target_date.day,
        hour,
        minute,
        0
    )


def smart_parse_datetime(text):
    """
    Публічна функція,
    яку використовує gpt_brain.py
    """

    if not text:
        return None

    return parse_relative_time(
        text
    )