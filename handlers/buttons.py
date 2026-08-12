from telegram import ReplyKeyboardMarkup, InlineKeyboardMarkup, InlineKeyboardButton


def main_keyboard():
    """Головне меню"""
    
    keyboard = [
        ["➕ Додати", "📅 Події"],
        ["🔍 Пошук", "✅ Виконані"],
        ["✏️ Редагувати", "❓ Допомога"]
    ]

    return ReplyKeyboardMarkup(keyboard, resize_keyboard=True)


def search_menu():
    """Меню для пошуку подій"""
    
    keyboard = [
        [InlineKeyboardButton("📅 Сьогодні", callback_data="search_today")],
        [InlineKeyboardButton("🌅 Завтра", callback_data="search_tomorrow")],
        [InlineKeyboardButton("📆 Цей тиждень", callback_data="search_week")],
        [InlineKeyboardButton("📊 Цей місяць", callback_data="search_month")],
        [InlineKeyboardButton("📈 Цей рік", callback_data="search_year")],
        [InlineKeyboardButton("◀️ Назад", callback_data="back_menu")]
    ]
    
    return InlineKeyboardMarkup(keyboard)


def events_keyboard(events):
    """Меню з переліком подій для редагування"""
    
    keyboard = []
    for event in events[:10]:
        keyboard.append([
            InlineKeyboardButton(event.text, callback_data=f"edit_event_{event.id}")
        ])
    keyboard.append([InlineKeyboardButton("◀️ Назад", callback_data="back_menu")])
    
    return InlineKeyboardMarkup(keyboard)


def edit_event_keyboard(event_id):
    """Меню для редагування конкретної подієї"""
    
    keyboard = [
        [InlineKeyboardButton("✏️ Змінити час", callback_data=f"edit_time_{event_id}")],
        [InlineKeyboardButton("📅 Змінити дату", callback_data=f"edit_date_{event_id}")],
        [InlineKeyboardButton("📝 Змінити назву", callback_data=f"edit_name_{event_id}")],
        [InlineKeyboardButton("🗑️ Видалити", callback_data=f"delete_event_{event_id}")],
        [InlineKeyboardButton("◀️ Назад", callback_data="back_menu")]
    ]
    
    return InlineKeyboardMarkup(keyboard)


def reminder_keyboard(event_id):
    """Кнопки для нагадування"""
    
    keyboard = [
        [
            InlineKeyboardButton("✅ Виконано", callback_data=f"complete_{event_id}"),
        ],
        [
            InlineKeyboardButton("⏰ Через 10 хв", callback_data=f"remind_{event_id}_10"),
            InlineKeyboardButton("⏰ Через 20 хв", callback_data=f"remind_{event_id}_20"),
        ],
        [
            InlineKeyboardButton("⏰ Через 30 хв", callback_data=f"remind_{event_id}_30"),
        ]
    ]
    
    return InlineKeyboardMarkup(keyboard)


def add_event_keyboard():
    """Меню для додавання подієї"""
    
    keyboard = [
        [InlineKeyboardButton("✍️ Просто вписати", callback_data="add_simple")],
        [InlineKeyboardButton("📋 По кроках", callback_data="add_steps")],
        [InlineKeyboardButton("◀️ Назад", callback_data="back_menu")]
    ]
    
    return InlineKeyboardMarkup(keyboard)