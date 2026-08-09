from telegram import Update
from telegram.ext import ContextTypes, ConversationHandler
from datetime import datetime, timedelta

from handlers.buttons import main_keyboard, add_event_step_menu, search_menu
from database.crud import get_user_events, get_events_by_date_range

# Стани для діалогів
ADD_EVENT_DATE, ADD_EVENT_TIME, ADD_EVENT_NAME, ADD_EVENT_REMIND = range(4)
SEARCH_STATE = "search_state"
EDIT_SELECT_EVENT = "edit_select_event"
EDIT_EVENT_FIELD = "edit_event_field"


async def start(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    """Команда /start"""

    await update.message.reply_text(

        "🤖 Привіт! Я твій персональний планувальник.\n\n"
        "Я можу:\n"
        "📅 Створювати нагадування\n"
        "⏰ Нагадувати тобі в потрібний час\n"
        "📋 Керувати твоїми справами\n"
        "✏️ Редагувати события\n"
        "🔁 Налаштувати повторення подій\n\n"
        "Приклади:\n"
        "• Нагадай завтра о 18:00 купити продукти\n"
        "• Через 2 години напомни позвонити\n"
        "• В понеділок о 9 зустріч\n"
        "• Видали останню подію\n"
        "• Коли стоматолог?\n\n"
        "Натисни кнопку нижче для початку! 👇",

        reply_markup=main_keyboard()

    )


async def events(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    """Команда /events - показує всі события"""

    user_id = update.effective_user.id
    events = get_user_events(user_id)

    if not events:
        await update.message.reply_text(
            "📭 Подій поки немає.",
            reply_markup=main_keyboard()
        )
        return

    msg = "📅 Твої события:\n\n"

    for i, event in enumerate(events, 1):
        msg += (
            f"{i}. 📝 {event.text}\n"
            f"   ⏰ {event.remind_at.strftime('%d.%m.%Y %H:%M')}\n\n"
        )

    await update.message.reply_text(
        msg,
        reply_markup=main_keyboard()
    )


async def add_event_button(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    """Кнопка 'Додати' - запит на дату"""

    await update.message.reply_text(
        "📅 Введи дату события (наприклад: завтра, 15.08, у понеділок):",
        reply_markup=add_event_step_menu()
    )

    return ADD_EVENT_DATE


async def add_event_date(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    """Введення дати"""

    if update.message.text == "❌ Скасувати":
        await update.message.reply_text(
            "❌ Додавання скасовано.",
            reply_markup=main_keyboard()
        )
        return ConversationHandler.END

    context.user_data['event_date'] = update.message.text

    await update.message.reply_text(
        "⏰ Введи час события (наприклад: 15:00, 18:30):",
        reply_markup=add_event_step_menu()
    )

    return ADD_EVENT_TIME


async def add_event_time(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    """Введення часу"""

    if update.message.text == "❌ Скасувати":
        await update.message.reply_text(
            "❌ Додавання скасовано.",
            reply_markup=main_keyboard()
        )
        return ConversationHandler.END

    context.user_data['event_time'] = update.message.text

    await update.message.reply_text(
        "📝 Введи назву события (наприклад: купити продукти):",
        reply_markup=add_event_step_menu()
    )

    return ADD_EVENT_NAME


async def add_event_name(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    """Введення назви события"""

    if update.message.text == "❌ Скасувати":
        await update.message.reply_text(
            "❌ Додавання скасовано.",
            reply_markup=main_keyboard()
        )
        return ConversationHandler.END

    context.user_data['event_name'] = update.message.text

    await update.message.reply_text(
        "🔔 За скільки хвилин нагадати? (0 = в час события, наприклад: 15):",
        reply_markup=add_event_step_menu()
    )

    return ADD_EVENT_REMIND


async def add_event_remind(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    """Введення часу нагадування та створення события"""

    if update.message.text == "❌ Скасувати":
        await update.message.reply_text(
            "❌ Додавання скасовано.",
            reply_markup=main_keyboard()
        )
        return ConversationHandler.END

    try:
        remind_minutes = int(update.message.text)
    except ValueError:
        await update.message.reply_text(
            "❌ Будь ласка, введи число (наприклад: 15)",
            reply_markup=add_event_step_menu()
        )
        return ADD_EVENT_REMIND

    # Отримуємо дані
    date_str = context.user_data.get('event_date')
    time_str = context.user_data.get('event_time')
    event_name = context.user_data.get('event_name')
    user_id = update.effective_user.id

    # Парсимо дату та час
    from services.parser import smart_parse_datetime
    
    datetime_str = f"{date_str} {time_str}"
    parsed_datetime = smart_parse_datetime(datetime_str)

    if not parsed_datetime:
        await update.message.reply_text(
            "❌ Не зміг розпізнати дату/час. Спробуй ще раз.",
            reply_markup=main_keyboard()
        )
        return ConversationHandler.END

    # Обчислюємо час нагадування
    remind_at = parsed_datetime - timedelta(minutes=remind_minutes)

    # Створюємо подію
    from database.crud import create_event
    
    event = create_event(user_id, event_name, remind_at)

    await update.message.reply_text(
        f"✅ Подія створена!\n\n"
        f"📝 {event_name}\n"
        f"📅 {parsed_datetime.strftime('%d.%m.%Y %H:%M')}\n"
        f"🔔 Нагадання за {remind_minutes} хвилин",
        reply_markup=main_keyboard()
    )

    # Чистимо дані
    context.user_data.clear()

    return ConversationHandler.END


async def search_button(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    """Кнопка 'Пошук' - показує меню пошуку"""

    await update.message.reply_text(
        "🔍 Виберіть період:",
        reply_markup=search_menu()
    )

    context.user_data['in_search'] = True

    return SEARCH_STATE


async def search_by_period(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    """Пошук за періодом"""

    text = update.message.text
    user_id = update.effective_user.id

    if text == "◀️ Назад":
        await update.message.reply_text(
            "Повернулися в меню.",
            reply_markup=main_keyboard()
        )
        context.user_data['in_search'] = False
        return ConversationHandler.END

    now = datetime.now()
    today = now.replace(hour=0, minute=0, second=0, microsecond=0)

    if text == "📅 Сьогодні":
        start_date = today
        end_date = today.replace(hour=23, minute=59, second=59)
        period_name = "сьогодні"

    elif text == "📆 Завтра":
        tomorrow = today + timedelta(days=1)
        start_date = tomorrow
        end_date = tomorrow.replace(hour=23, minute=59, second=59)
        period_name = "завтра"

    elif text == "📊 Цей тиждень":
        weekday = today.weekday()
        start_date = today - timedelta(days=weekday)
        end_date = start_date + timedelta(days=6, hours=23, minutes=59, seconds=59)
        period_name = "цього тижня"

    elif text == "📋 Цей місяць":
        start_date = today.replace(day=1)
        if today.month == 12:
            end_date = start_date.replace(year=today.year + 1, month=1, day=1) - timedelta(seconds=1)
        else:
            end_date = start_date.replace(month=today.month + 1, day=1) - timedelta(seconds=1)
        period_name = "цього місяця"

    elif text == "🗓️ Цей рік":
        start_date = today.replace(month=1, day=1)
        end_date = today.replace(month=12, day=31, hour=23, minute=59, second=59)
        period_name = "цього року"

    else:
        await update.message.reply_text(
            "🤔 Не зрозумів вибір.",
            reply_markup=search_menu()
        )
        return SEARCH_STATE

    # Отримуємо события за період
    events = get_events_by_date_range(user_id, start_date, end_date)

    if not events:
        await update.message.reply_text(
            f"📭 Немає подій {period_name}.",
            reply_markup=main_keyboard()
        )
        context.user_data['in_search'] = False
        return ConversationHandler.END

    msg = f"📅 События {period_name}:\n\n"

    for i, event in enumerate(events, 1):
        msg += (
            f"{i}. 📝 {event.text}\n"
            f"   ⏰ {event.remind_at.strftime('%d.%m.%Y %H:%M')}\n\n"
        )

    await update.message.reply_text(
        msg,
        reply_markup=main_keyboard()
    )

    context.user_data['in_search'] = False

    return ConversationHandler.END


async def help_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    """Команда /help"""

    help_text = """
🤖 Як користуватися Telegram Planner:

📅 ДОДАВАННЯ ПОДІЙ:
• Нагадай завтра о 18:00 купити продукти
• Через 2 години напомни про дзвінок
• В понеділок о 9:00 зустріч
• 15 серпня о 15:00 тренування
• Послідзавтра о 19:00

⏰ ФОРМАТИ ЧАСУ:
• завтра, послідзавтра, сьогодні
• через 2 години, через 30 хвилин
• понеділок, вівторок тощо
• о 18:00, в 18:00

🗑 ВИДАЛЕННЯ:
• Видали останню подію
• Видали стоматолога
• Видали всі події завтра

✏️ РЕДАГУВАННЯ:
• Перенеси останню на завтра
• Перенеси тренування на вівторок
• Зміни час на 19:00

🔁 ПОВТОРЕННЯ:
• Кожної п'ятниці
• Щодня
• Щомісяця
• Щороку

🔍 ПОШУК:
• Що завтра?
• Що у мене цього тижня?
• Які события у вересні?
• Коли тренування?
"""

    await update.message.reply_text(
        help_text,
        reply_markup=main_keyboard()
    )


async def cancel_handler(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    """Скасування діалогу"""

    await update.message.reply_text(
        "❌ Скасовано.",
        reply_markup=main_keyboard()
    )
    context.user_data.clear()

    return ConversationHandler.END
