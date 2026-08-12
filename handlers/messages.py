from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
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
    complete_event,
    get_event_by_id,
    reschedule_event_by_name,
)
from handlers.buttons import (
    main_keyboard,
    search_menu,
    events_keyboard,
    edit_event_keyboard,
    reminder_keyboard,
    add_event_keyboard
)
from config import TIMEZONE
import pytz


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обробляє БУДЬ-ЯКЕ повідомлення"""

    text = update.message.text.strip()
    user_id = update.effective_user.id
    
    print(f"📨 Повідомлення отримано: {text}")  # ← ДОДАЙ!

    # КНОПКИ МЕНЮ
    if text == "🔍 Пошук":
        print(f"✅ Натиснута кнопка Пошук")  # ← ДОДАЙ!
        await update.message.reply_text(
            "Вибери період пошуку:",
            reply_markup=search_menu()
        )
        print(f"✅ Меню пошуку відправлено")  # ← ДОДАЙ!
        return
    

    # КНОПКИ МЕНЮ
    if text == "➕ Додати":
        await update.message.reply_text(
            "Як ти хочеш додати подію?",
            reply_markup=add_event_keyboard()
        )
        context.user_data["mode"] = "add_event"
        return

    if text == "📅 Події":
        events = get_user_events(user_id)
        if not events:
            await update.message.reply_text("📭 Подій немає", reply_markup=main_keyboard())
            return
        
        msg = "📅 Твої події:\n\n"
        for i, event in enumerate(events, 1):
            msg += f"{i}. {event.text} - {event.remind_at.strftime('%d.%m %H:%M')}\n"
        
        await update.message.reply_text(msg, reply_markup=main_keyboard())
        return

    if text == "🔍 Пошук":
        await update.message.reply_text(
            "Вибери період пошуку:",
            reply_markup=search_menu()
        )
        return

    if text == "✅ Виконані":
        events = get_user_events(user_id, include_completed=True)
        completed = [e for e in events if e.completed]
        
        if not completed:
            await update.message.reply_text("✅ Немає виконаних подій", reply_markup=main_keyboard())
            return
        
        msg = "✅ Виконані події:\n\n"
        for i, event in enumerate(completed, 1):
            msg += f"{i}. {event.text}\n"
        
        await update.message.reply_text(msg, reply_markup=main_keyboard())
        return

    if text == "✏️ Редагувати":
        events = get_user_events(user_id)
        if not events:
            await update.message.reply_text("📭 Подій немає", reply_markup=main_keyboard())
            return
        
        await update.message.reply_text(
            "Вибери подію для редагування:",
            reply_markup=events_keyboard(events)
        )
        return

    if text == "❓ Допомога":
        await update.message.reply_text(
            "🤖 Як користуватися:\n\n"
            "📝 Додавання:\n"
            "  • Нагадай завтра о 18 купити хліб\n"
            "  • Через 2 години позвонити\n"
            "  • На вівторок о 9 зустріч\n\n"
            "🗑 Видалення:\n"
            "  • Видали останню\n"
            "  • Видали тренування\n\n"
            "🔍 Пошук:\n"
            "  • Що завтра?\n"
            "  • Мої події\n\n"
            "✅ Виконано:\n"
            "  • Готово тренування",
            reply_markup=main_keyboard()
        )
        return

    # РЕЖИМ ДОДАВАННЯ ПОДІБНО
    if context.user_data.get("mode") == "add_simple":
        context.user_data["mode"] = None
        result = understand_with_ai(text)
        
        if result.get("action") == "create_event" and result.get("datetime"):
            create_event(user_id, result["text"], result["datetime"])
            await update.message.reply_text(
                f"✅ Створено!\n📝 {result['text']}\n⏰ {result['datetime'].strftime('%d.%m.%Y %H:%M')}",
                reply_markup=main_keyboard()
            )
        else:
            await update.message.reply_text("❌ Не зміг розпарсити. Спробуй ще раз.", reply_markup=main_keyboard())
        return

    # РЕЖИМ ДОДАВАННЯ ПО КРОКАХ
    if context.user_data.get("mode") == "add_steps":
        if "step" not in context.user_data:
            context.user_data["step"] = 1
            await update.message.reply_text("Крок 1/4: Напиши назву подієї", reply_markup=main_keyboard())
            return
        
        step = context.user_data["step"]
        
        if step == 1:
            context.user_data["event_name"] = text
            context.user_data["step"] = 2
            await update.message.reply_text("Крок 2/4: Напиши дату (наприклад: завтра, 15 серпня, вівторок)", reply_markup=main_keyboard())
            return
        
        elif step == 2:
            from services.parser import smart_parse_datetime
            date = smart_parse_datetime(text)
            if date:
                context.user_data["event_date"] = date
                context.user_data["step"] = 3
                await update.message.reply_text("Крок 3/4: Напиши час (наприклад: 18:00, 15, вечером)", reply_markup=main_keyboard())
            else:
                await update.message.reply_text("❌ Не зміг розпарсити дату. Спробуй ще раз.", reply_markup=main_keyboard())
            return
        
        elif step == 3:
            from services.parser import smart_parse_datetime
            time_str = text
            date_obj = context.user_data["event_date"]
            combined = smart_parse_datetime(f"{date_obj.strftime('%d.%m.%Y')} {time_str}")
            
            if combined:
                context.user_data["event_datetime"] = combined
                context.user_data["step"] = 4
                await update.message.reply_text(
                    f"Крок 4/4: Перевір дані:\n"
                    f"📝 {context.user_data['event_name']}\n"
                    f"⏰ {combined.strftime('%d.%m.%Y %H:%M')}\n\n"
                    f"Напиши 'так' для підтвердження або 'ні' для скасування",
                    reply_markup=main_keyboard()
                )
            else:
                await update.message.reply_text("❌ Не зміг розпарсити час. Спробуй ще раз.", reply_markup=main_keyboard())
            return
        
        elif step == 4:
            if text.lower() in ["так", "да", "yes"]:
                create_event(
                    user_id,
                    context.user_data["event_name"],
                    context.user_data["event_datetime"]
                )
                await update.message.reply_text("✅ Подія створена!", reply_markup=main_keyboard())
            else:
                await update.message.reply_text("❌ Скасовано", reply_markup=main_keyboard())
            
            context.user_data["mode"] = None
            context.user_data["step"] = None
            context.user_data.pop("event_name", None)
            context.user_data.pop("event_date", None)
            context.user_data.pop("event_datetime", None)
            return

    # РЕДАГУВАННЯ (ВВОДИМО НОВИЙ ЧАС/ДАТУ)
    if context.user_data.get("edit_mode"):
        edit_mode = context.user_data["edit_mode"]
        event_id = context.user_data["edit_event_id"]
        event = get_event_by_id(user_id, event_id)
        
        if not event:
            await update.message.reply_text("❌ Подія не знайдена", reply_markup=main_keyboard())
            context.user_data["edit_mode"] = None
            return
        
        if edit_mode == "time":
            from services.parser import smart_parse_datetime
            new_time = smart_parse_datetime(text)
            if new_time:
                # Зберігаємо дату, міняємо час
                new_datetime = event.remind_at.replace(hour=new_time.hour, minute=new_time.minute)
                reschedule_event_by_name(user_id, event.text, new_datetime)
                await update.message.reply_text(f"✅ Час змінено на {new_datetime.strftime('%H:%M')}", reply_markup=main_keyboard())
            else:
                await update.message.reply_text("❌ Не зміг розпарсити час", reply_markup=main_keyboard())
            context.user_data["edit_mode"] = None
            return
        
        elif edit_mode == "date":
            from services.parser import smart_parse_datetime
            new_date = smart_parse_datetime(text)
            if new_date:
                # Зберігаємо час, міняємо дату
                new_datetime = new_date.replace(hour=event.remind_at.hour, minute=event.remind_at.minute)
                reschedule_event_by_name(user_id, event.text, new_datetime)
                await update.message.reply_text(f"✅ Дата змінена на {new_datetime.strftime('%d.%m.%Y')}", reply_markup=main_keyboard())
            else:
                await update.message.reply_text("❌ Не зміг розпарсити дату", reply_markup=main_keyboard())
            context.user_data["edit_mode"] = None
            return
        
        elif edit_mode == "name":
            create_event(user_id, text, event.remind_at)
            delete_event(user_id, event_id)
            await update.message.reply_text(f"✅ Назву змінено на '{text}'", reply_markup=main_keyboard())
            context.user_data["edit_mode"] = None
            return

    # ПАРСИМО ВСЕ ІНШЕ ЧЕРЕЗ GPT
    result = understand_with_ai(text)
    action = result.get("action")

    if action == "create_event" and result.get("datetime"):
        create_event(user_id, result["text"], result["datetime"])
        await update.message.reply_text(
            f"✅ Нагадування створено!\n📝 {result['text']}\n⏰ {result['datetime'].strftime('%d.%m.%Y %H:%M')}",
            reply_markup=main_keyboard()
        )
        return

    if action == "delete_last":
        deleted = delete_last_event(user_id)
        if deleted:
            await update.message.reply_text(f"🗑 Видалено: {deleted}", reply_markup=main_keyboard())
        else:
            await update.message.reply_text("📭 Немає подій", reply_markup=main_keyboard())
        return

    if action == "delete_by_name":
        events = search_event_by_name(user_id, result.get("name", ""))
        if events:
            delete_event(user_id, events[0].id)
            await update.message.reply_text(f"🗑 Видалено: {events[0].text}", reply_markup=main_keyboard())
        else:
            await update.message.reply_text("❌ Подія не знайдена", reply_markup=main_keyboard())
        return

    if action == "complete":
        events = search_event_by_name(user_id, result.get("name", ""))
        if events:
            complete_event(events[0].id)
            await update.message.reply_text(f"✅ Виконано: {events[0].text}", reply_markup=main_keyboard())
        else:
            await update.message.reply_text("❌ Подія не знайдена", reply_markup=main_keyboard())
        return

    await update.message.reply_text(
        "🤔 Не розумію. Напиши команду або натисни кнопку.",
        reply_markup=main_keyboard()
    )


async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обробляє натискання кнопок"""

    query = update.callback_query
    user_id = query.from_user.id
    data = query.data

    print(f"🔵 CALLBACK ОТРИМАНО: {data}")  # ← ДОДАЙ ЦЕ!
    print(f"👤 User ID: {user_id}")  # ← І ЦЕ!

    await query.answer()

    # ПОШУК
    if data == "search_today":
        tz = pytz.timezone(TIMEZONE)
        now = datetime.now(tz).replace(tzinfo=None)
        start = now.replace(hour=0, minute=0, second=0)
        end = start + timedelta(days=1)
        
        events = get_events_by_date_range(user_id, start, end)
        if events:
            msg = "📅 Сьогодні:\n\n"
            for event in events:
                msg += f"• {event.text} - {event.remind_at.strftime('%H:%M')}\n"
            await query.edit_message_text(msg, reply_markup=search_menu())
        else:
            await query.edit_message_text("📭 Сьогодні подій немає", reply_markup=search_menu())
        return

    if data == "search_tomorrow":
        tz = pytz.timezone(TIMEZONE)
        now = datetime.now(tz).replace(tzinfo=None)
        tomorrow = now + timedelta(days=1)
        start = tomorrow.replace(hour=0, minute=0, second=0)
        end = start + timedelta(days=1)
        
        events = get_events_by_date_range(user_id, start, end)
        if events:
            msg = "🌅 Завтра:\n\n"
            for event in events:
                msg += f"• {event.text} - {event.remind_at.strftime('%H:%M')}\n"
            await query.edit_message_text(msg, reply_markup=search_menu())
        else:
            await query.edit_message_text("📭 Завтра подій немає", reply_markup=search_menu())
        return

    if data == "search_week":
        tz = pytz.timezone(TIMEZONE)
        now = datetime.now(tz).replace(tzinfo=None)
        start = now.replace(hour=0, minute=0, second=0)
        end = start + timedelta(days=7)
        
        events = get_events_by_date_range(user_id, start, end)
        if events:
            msg = "📆 Цей тиждень:\n\n"
            for event in events:
                msg += f"• {event.text} - {event.remind_at.strftime('%d.%m %H:%M')}\n"
            await query.edit_message_text(msg, reply_markup=search_menu())
        else:
            await query.edit_message_text("📭 На цьому тижні подій немає", reply_markup=search_menu())
        return

    if data == "search_month":
        tz = pytz.timezone(TIMEZONE)
        now = datetime.now(tz).replace(tzinfo=None)
        start = now.replace(day=1, hour=0, minute=0, second=0)
        if now.month == 12:
            end = start.replace(year=now.year + 1, month=1)
        else:
            end = start.replace(month=now.month + 1)
        
        events = get_events_by_date_range(user_id, start, end)
        if events:
            msg = f"📊 {now.strftime('%B')}:\n\n"
            for event in events:
                msg += f"• {event.text} - {event.remind_at.strftime('%d.%m %H:%M')}\n"
            await query.edit_message_text(msg, reply_markup=search_menu())
        else:
            await query.edit_message_text(f"📭 У цьому місяці подій немає", reply_markup=search_menu())
        return

    if data == "search_year":
        tz = pytz.timezone(TIMEZONE)
        now = datetime.now(tz).replace(tzinfo=None)
        start = now.replace(month=1, day=1, hour=0, minute=0, second=0)
        end = start.replace(year=now.year + 1)
        
        events = get_events_by_date_range(user_id, start, end)
        if events:
            msg = f"📈 {now.year}:\n\n"
            for event in events:
                msg += f"• {event.text} - {event.remind_at.strftime('%d.%m %H:%M')}\n"
            await query.edit_message_text(msg, reply_markup=search_menu())
        else:
            await query.edit_message_text(f"📭 У цьому році подій немає", reply_markup=search_menu())
        return

    # РЕДАГУВАННЯ
    if data.startswith("edit_event_"):
        event_id = int(data.split("_")[2])
        await query.edit_message_text(
            "Що редагуємо?",
            reply_markup=edit_event_keyboard(event_id)
        )
        return

    if data.startswith("edit_time_"):
        event_id = int(data.split("_")[2])
        context.user_data["edit_mode"] = "time"
        context.user_data["edit_event_id"] = event_id
        await query.edit_message_text("Напиши новий час (наприклад: 18:00, 15, вечером)")
        return

    if data.startswith("edit_date_"):
        event_id = int(data.split("_")[2])
        context.user_data["edit_mode"] = "date"
        context.user_data["edit_event_id"] = event_id
        await query.edit_message_text("Напиши нову дату (наприклад: завтра, 15 серпня, вівторок)")
        return

    if data.startswith("edit_name_"):
        event_id = int(data.split("_")[2])
        context.user_data["edit_mode"] = "name"
        context.user_data["edit_event_id"] = event_id
        await query.edit_message_text("Напиши нову назву подієї")
        return

    if data.startswith("delete_event_"):
        event_id = int(data.split("_")[2])
        delete_event(user_id, event_id)
        await query.edit_message_text("🗑 Подія видалена")
        return

    # НАГАДУВАННЯ
    if data.startswith("complete_"):
        event_id = int(data.split("_")[1])
        complete_event(event_id)
        await query.edit_message_text("✅ Виконано")
        return

    if data.startswith("remind_"):
        parts = data.split("_")
        event_id = int(parts[1])
        minutes = int(parts[2])
        
        event = get_event_by_id(user_id, event_id)
        if event:
            new_datetime = event.remind_at + timedelta(minutes=minutes)
            reschedule_event_by_name(user_id, event.text, new_datetime)
            await query.edit_message_text(f"⏰ Нагадання на {new_datetime.strftime('%H:%M')}")
        return

    # ДОДАВАННЯ
    if data == "add_simple":
        context.user_data["mode"] = "add_simple"
        await query.edit_message_text("Напиши подію (наприклад: завтра о 18 купити хліб)")
        return

    if data == "add_steps":
        context.user_data["mode"] = "add_steps"
        context.user_data["step"] = 1
        await query.edit_message_text("Крок 1/4: Напиши назву подієї")
        return

    # НАЗАД
    if data == "back_menu":
        await query.edit_message_text("Меню закрито", reply_markup=None)
        return