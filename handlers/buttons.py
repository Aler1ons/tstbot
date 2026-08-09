from telegram import ReplyKeyboardMarkup


def main_keyboard():
    """Головне меню"""

    keyboard = [
        ["➕ Додати", "📅 События"],
        ["🔎 Пошук", "✅ Виконані"],
        ["✏️ Редагувати", "❓ Допомога"]
    ]

    return ReplyKeyboardMarkup(
        keyboard,
        resize_keyboard=True
    )


def add_event_menu():
    """Меню для додавання события"""

    keyboard = [
        ["◀️ Назад"]
    ]

    return ReplyKeyboardMarkup(
        keyboard,
        resize_keyboard=True
    )


def search_menu():
    """Меню для пошуку подій"""

    keyboard = [
        ["📅 Сьогодні", "📆 Завтра"],
        ["📊 Цей тиждень", "📋 Цей місяць"],
        ["🗓️ Цей рік"],
        ["◀️ Назад"]
    ]

    return ReplyKeyboardMarkup(
        keyboard,
        resize_keyboard=True
    )


def recurrence_menu():
    """Меню для вибору типу повторення"""

    keyboard = [
        ["📆 Щодня", "🔄 Кожної п'ятниці"],
        ["📅 Щомісяця", "🎯 Щороку"],
        ["◀️ Назад"]
    ]

    return ReplyKeyboardMarkup(
        keyboard,
        resize_keyboard=True
    )


def confirm_keyboard():
    """Меню для підтвердження"""

    keyboard = [
        ["✅ Так", "❌ Ні"]
    ]

    return ReplyKeyboardMarkup(
        keyboard,
        resize_keyboard=True
    )


def add_event_step_menu():
    """Меню під час додавання события по кроках"""
    
    keyboard = [
        ["❌ Скасувати"]
    ]
    
    return ReplyKeyboardMarkup(
        keyboard,
        resize_keyboard=True
    )
