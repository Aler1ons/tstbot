from telegram import ReplyKeyboardMarkup, KeyboardButton


def main_keyboard():
    """Головне меню"""
    
    keyboard = [
        ["➕ Додати", "📅 События"],
        ["🔎 Пошук", "✅ Виконані"],
        ["🧠 Пам'ять", "⚙️ Налаштування"],
        ["❓ Допомога"]
    ]

    return ReplyKeyboardMarkup(
        keyboard,
        resize_keyboard=True
    )


def events_menu():
    """Меню для керування подіями"""
    
    keyboard = [
        ["📝 Редагувати", "🗑 Видалити"],
        ["🔁 Повторення", "✔️ Виконано"],
        ["◀️ Назад"]
    ]
    
    return ReplyKeyboardMarkup(
        keyboard,
        resize_keyboard=True
    )


def search_menu():
    """Меню для пошуку подій"""
    
    keyboard = [
        ["📅 Завтра", "📆 Цей тиждень"],
        ["📊 Цей місяць", "🔍 За назвою"],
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