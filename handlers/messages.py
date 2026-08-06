from telegram import Update
from telegram.ext import ContextTypes
from datetime import datetime, timedelta

from ai.gpt_brain import understand_with_ai

from database.crud import (
    create_event,
    get_user_events,
    get_events_by_date_range,
    search_event_by_name,
    delete_event,
    delete_last_event,
    reschedule_event_by_name,
    complete_event as mark_complete
)

from services.memory import (
    save_memory,
    get_all_memory,
    delete_memory
)

from handlers.buttons import (
    main_keyboard,
    events_menu,
    search_menu,
    recurrence_menu,
    confirm_keyboard
)

from config import TIMEZONE
import pytz


async def handle_message(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    """Основна обробка повідомлень користувача"""

    text = update.message.text.strip()
    user_id = update.effective_user.id

    # ==================================
    # РЕЖИМ ДОДАВАННЯ ПОВТОРЕННЯ
    # ==================================

    if context.user_data.get("waiting_recurrence"):
        
        if text == "◀️ Назад":
            context.user_data["waiting_recurrence"] = False
            context.user_data["temp_event"] = None
            
            await update.message.reply_text(
                "Скасовано.",
                reply_markup=main_keyboard()
            )
            return
        
        recurrence_map = {
            "📆 Щодня": "daily",
            "🔄 Кожної п'ятниці": "weekly",
            "📅 Щомісяця": "monthly",
            "🎯 Щороку": "yearly"
        }
        
        pattern = recurrence_map.get(text)
        
        if pattern:
            temp_event = context.user_data.get("temp_event", {})
            
            create_event(
                user_id,
                temp_event["text"],
                temp_event["datetime"],
                recurrence_pattern=pattern
            )
            
            context.user_data["waiting_recurrence"] = False
            context.user_data["temp_event"] = None
            
            await update.message.reply_text(
                f"✅ Подія створена з повторенням: {text}",
                reply_markup=main_keyboard()
            )
        else:
            await update.message.reply_text(
                "❌ Виберіть тип повторення.",
                reply_markup=recurrence_menu()
            )
        
        return

    # ==================================
    # РЕЖИМ ДОДАВАННЯ ПОДІЇ
    # ==================================

    if context.user_data.get("waiting_event"):
        
        # Кнопки для скасування
        if text in ["📅 События", "🔎 Пошук", "✅ Виконані", "⚙️ Налаштування", "🧠 Пам'ять", "❓ Допомога"]:
            context.user_data["waiting_event"] = False
            await handle_button_click(update, context, text)
            return

        # Парсимо подію через GPT
        result = understand_with_ai(text)

        if result.get("action") == "create_event" and result.get("datetime"):
            
            context.user_data["temp_event"] = {
                "text": result["text"],
                "datetime": result["datetime"]
            }
            
            await update.message.reply_text(
                f"✅ Подія: {result['text']}\n"
                f"⏰ Дата: {result['datetime'].strftime('%d.%m.%Y %H:%M')}\n\n"
                f"Встановити повторення?",
                reply_markup=recurrence_menu()
            )
            
            context.user_data["waiting_event"] = False
            context.user_data["waiting_recurrence"] = True
            
            return
        else:
            await update.message.reply_text(
                "❌ Не зміг розпарсити дату.\n\n"
                "Приклади:\n"
                "• завтра о 18:00 купити продукти\n"
                "• через 2 години позвонити\n"
                "• 15.08.2024 19:00 тренування\n\n"
                "Чи натисни іншу кнопку для скасування.",
                reply_markup=main_keyboard()
            )
            return

    # ==================================
    # РЕЖИМ РЕДАГУВАННЯ
    # ==================================

    if context.user_data.get("waiting_edit_event"):
        
        if text == "◀️ Назад":
            context.user_data["waiting_edit_event"] = False
            await handle_button_click(update, context, "📅 События")
            return
        
        if text == "📝 Редагувати":
            context.user_data["waiting_edit_name"] = True
            await update.message.reply_text(
                "Напиши назву подієї, яку хочеш змінити:",
                reply_markup=main_keyboard()
            )
            return

    if context.user_data.get("waiting_edit_name"):
        
        if text == "◀️ Назад":
            context.user_data["waiting_edit_name"] = False
            context.user_data["waiting_edit_event"] = True
            await handle_button_click(update, context, "📅 События")
            return
        
        events = search_event_by_name(user_id, text)
        
        if not events:
            await update.message.reply_text(
                "❌ Подія не знайдена.",
                reply_markup=main_keyboard()
            )
            context.user_data["waiting_edit_name"] = False
            return
        
        context.user_data["edit_event"] = events[0]
        context.user_data["waiting_edit_name"] = False
        context.user_data["waiting_new_date"] = True
        
        await update.message.reply_text(
            f"📝 Редагуємо: {events[0].text}\n\n"
            f"Напиши нову дату і час:\n"
            f"(Поточна: {events[0].remind_at.strftime('%d.%m.%Y %H:%M')})",
            reply_markup=main_keyboard()
        )
        return

    if context.user_data.get("waiting_new_date"):
        
        result = understand_with_ai(text)
        
        if result.get("datetime"):
            event = context.user_data.get("edit_event")
            
            reschedule_event_by_name(user_id, event.text, result["datetime"])
            
            await update.message.reply_text(
                f"✅ Подія перенесена на {result['datetime'].strftime('%d.%m.%Y %H:%M')}",
                reply_markup=main_keyboard()
            )
            
            context.user_data["waiting_new_date"] = False
            context.user_data["edit_event"] = None
        else:
            await update.message.reply_text(
                "❌ Не зміг розпарсити дату.\n"
                "Спробуй ще раз:",
                reply_markup=main_keyboard()
            )
        
        return

    # ==================================
    # РЕЖИМ ВИДАЛЕННЯ
    # ==================================

    if context.user_data.get("waiting_delete"):
        
        if text == "◀️ Назад":
            context.user_data["waiting_delete"] = False
            await handle_button_click(update, context, "📅 События")
            return
        
        # Видалення останньої
        if text.lower() in ["остання", "последняя", "last"]:
            deleted = delete_last_event(user_id)
            
            if deleted:
                await update.message.reply_text(
                    f"🗑 Видалено: {deleted}",
                    reply_markup=main_keyboard()
                )
            else:
                await update.message.reply_text(
                    "❌ Немає подій для видалення.",
                    reply_markup=main_keyboard()
                )
            
            context.user_data["waiting_delete"] = False
            return
        
        # Видалення по назві
        events = search_event_by_name(user_id, text)
        
        if events:
            delete_event(user_id, events[0].id)
            
            await update.message.reply_text(
                f"🗑 Видалено: {events[0].text}",
                reply_markup=main_keyboard()
            )
        else:
            await update.message.reply_text(
                "❌ Подія не знайдена.",
                reply_markup=main_keyboard()
            )
        
        context.user_data["waiting_delete"] = False
        return

    # ==================================
    # КНОПКИ МЕНЮ
    # ==================================

    await handle_button_click(update, context, text)


async def handle_button_click(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    text: str
):
    """Обробка натискання кнопок"""

    user_id = update.effective_user.id

    # ===== ДОДАВАННЯ НОВОЇ ПОДІЇ =====
    if text == "➕ Додати":
        context.user_data["waiting_event"] = True

        await update.message.reply_text(
            "✏️ Напиши, що і коли нагадати.\n\n"
            "Приклади:\n"
            "• завтра о 18:00 купити продукти\n"
            "• через 2 години позвонити мамі\n"
            "• в понеділок о 9:00 зустріч\n\n"
            "Натисни іншу кнопку для скасування.",
            reply_markup=main_keyboard()
        )
        return

    # ===== ПЕРЕГЛЯД ПОДІЙ =====
    elif text == "📅 События":
        events = get_user_events(user_id)

        if not events:
            await update.message.reply_text(
                "📭 Подій поки немає.",
                reply_markup=main_keyboard()
            )
            return

        msg = "📅 Твої запланові события:\n\n"

        for i, event in enumerate(events, 1):
            msg += (
                f"{i}. 📝 {event.text}\n"
                f"   ⏰ {event.remind_at.strftime('%d.%m.%Y %H:%M')}\n"
            )
            
            if event.recurrence_pattern:
                msg += f"   🔁 Повторення: {event.recurrence_pattern}\n"
            
            msg += "\n"

        await update.message.reply_text(
            msg,
            reply_markup=events_menu()
        )
        
        context.user_data["waiting_edit_event"] = True
        return

    # ===== РЕДАГУВАННЯ ПОДІЙ =====
    elif text == "📝 Редагувати":
        context.user_data["waiting_edit_event"] = False
        context.user_data["waiting_edit_name"] = True
        
        await update.message.reply_text(
            "Напиши назву подієї для редагування:",
            reply_markup=main_keyboard()
        )
        return

    # ===== ВИДАЛЕННЯ ПОДІЙ =====
    elif text == "🗑 Видалити":
        context.user_data["waiting_delete"] = True
        
        await update.message.reply_text(
            "Напиши назву подієї для видалення\n"
            "(або напиши 'остання' для видалення останньої):",
            reply_markup=main_keyboard()
        )
        return

    # ===== ВИКОНАНІ СОБЫТИЯ =====
    elif text == "✅ Виконані":
        events = get_user_events(user_id, include_completed=True)
        completed = [e for e in events if e.completed]

        if not completed:
            await update.message.reply_text(
                "✅ Немає виконаних подій.",
                reply_markup=main_keyboard()
            )
            return

        msg = "✅ Виконані события:\n\n"

        for i, event in enumerate(completed, 1):
            msg += f"{i}. ✔️ {event.text}\n"

        await update.message.reply_text(msg, reply_markup=main_keyboard())
        return

    # ===== ПОШУК ПОДІЙ =====
    elif text == "🔎 Пошук":
        await update.message.reply_text(
            "Що шукаємо?",
            reply_markup=search_menu()
        )
        return

    elif text == "📅 Завтра":
        tz = pytz.timezone('Europe/Kyiv')
        now = datetime.now(tz)
        tomorrow_start = now.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)
        tomorrow_end = tomorrow_start + timedelta(days=1)

        events = get_events_by_date_range(user_id, tomorrow_start, tomorrow_end)

        if not events:
            await update.message.reply_text(
                "📭 Завтра подій немає.",
                reply_markup=main_keyboard()
            )
            return

        msg = "📅 Завтра:\n\n"
        for event in events:
            msg += f"• {event.text} - {event.remind_at.strftime('%H:%M')}\n"

        await update.message.reply_text(msg, reply_markup=main_keyboard())
        return

    elif text == "📆 Цей тиждень":
        tz = pytz.timezone('Europe/Kyiv')
        now = datetime.now(tz)
        week_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        week_end = week_start + timedelta(days=7)

        events = get_events_by_date_range(user_id, week_start, week_end)

        if not events:
            await update.message.reply_text(
                "📭 На цей тиждень подій немає.",
                reply_markup=main_keyboard()
            )
            return

        msg = "📆 Цей тиждень:\n\n"
        for event in events:
            msg += f"• {event.text} - {event.remind_at.strftime('%d.%m %H:%M')}\n"

        await update.message.reply_text(msg, reply_markup=main_keyboard())
        return

    elif text == "📊 Цей місяць":
        tz = pytz.timezone('Europe/Kyiv')
        now = datetime.now(tz)
        month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        
        if now.month == 12:
            month_end = month_start.replace(year=now.year + 1, month=1)
        else:
            month_end = month_start.replace(month=now.month + 1)

        events = get_events_by_date_range(user_id, month_start, month_end)

        if not events:
            await update.message.reply_text(
                "📭 На цей місяць подій немає.",
                reply_markup=main_keyboard()
            )
            return

        msg = f"📊 {now.strftime('%B')}:\n\n"
        for event in events:
            msg += f"• {event.text} - {event.remind_at.strftime('%d.%m %H:%M')}\n"

        await update.message.reply_text(msg, reply_markup=main_keyboard())
        return

    # ===== ПАМ'ЯТЬ =====
    elif text == "🧠 Пам'ять":
        memories = get_all_memory(user_id)

        if not memories:
            await update.message.reply_text(
                "🧠 Пам'ять порожня.\n\n"
                "Напиши щось типу:\n"
                "'Я люблю кави з молоком'",
                reply_markup=main_keyboard()
            )
            return

        msg = "🧠 Я пам'ятаю про тебе:\n\n"

        for memory in memories:
            msg += f"🔹 {memory.key}: {memory.value}\n"

        await update.message.reply_text(msg, reply_markup=main_keyboard())
        return

    # ===== ДОПОМОГА =====
    elif text == "❓ Допомога":
        await update.message.reply_text(
            "🤖 Як користуватися:\n\n"
            "📅 ДОДАВАННЯ:\n"
            "Натисни ➕ Додати і напиши:\n"
            "'завтра о 18:00 купити продукти'\n\n"
            "🗑 ВИДАЛЕННЯ:\n"
            "'Видали стоматолога'\n\n"
            "✏️ РЕДАГУВАННЯ:\n"
            "'Перенеси тренування на вівторок'\n\n"
            "🔍 ПОШУК:\n"
            "'Що завтра?' чи 'Що на цей тиждень?'\n\n"
            "🧠 ПАМ'ЯТЬ:\n"
            "'Я маю тренування кожної середи'\n\n"
            "Натисни ⚙️ для налаштувань",
            reply_markup=main_keyboard()
        )
        return

    # ===== НАЛАШТУВАННЯ =====
    elif text == "⚙️ Налаштування":
        await update.message.reply_text(
            "⚙️ Налаштування:\n\n"
            "🔔 Сповіщення: Увімкнено\n"
            "🌍 Часова зона: Europe/Kyiv\n"
            "🌐 Мова: Українська\n\n"
            "(Детальні налаштування обговоримо пізніше)",
            reply_markup=main_keyboard()
        )
        return

    # ===== НЕВІДОМО =====
    else:
        await update.message.reply_text(
            "🤔 Не зрозумів.\n\n"
            "Натисни кнопку або напиши:\n"
            "'Нагадай завтра о 18:00 купити продукти'",
            reply_markup=main_keyboard()
        )
