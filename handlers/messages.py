from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from datetime import timedelta, datetime

from ai.gpt_brain import understand_with_ai

from database.crud import (
    create_event,
    get_user_events,
    search_event_by_name,
    delete_event,
    delete_last_event,
    complete_event,
    get_event_by_id,
    reschedule_event_by_name,
)

from handlers.buttons import main_keyboard, add_event_step_menu

import logging

logger = logging.getLogger(__name__)


async def handle_message(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    """
    Обробляє будь-яке повідомлення користувача.
    Розуміння запиту виконує GPT.
    """

    if not update.message or not update.message.text:
        return

    text = update.message.text.strip()
    user_id = update.effective_user.id

    print(f"\n📨 Запит: {text}")

    # ============================================================
    # ОБРОБКА КОМАНД З МЕНЮ
    # ============================================================

    if text == "📅 События":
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

        await update.message.reply_text(msg, reply_markup=main_keyboard())
        return

    if text == "🔎 Пошук":
        from handlers.buttons import search_menu
        await update.message.reply_text(
            "🔍 Виберіть період:",
            reply_markup=search_menu()
        )
        context.user_data['in_search'] = True
        return

    if text in ["📅 Сьогодні", "📆 Завтра", "📊 Цей тиждень", "📋 Цей місяць", "🗓️ Цей рік"]:
        await handle_search_period(update, context, text)
        return

    if text == "◀️ Назад":
        await update.message.reply_text(
            "Повернулися в меню.",
            reply_markup=main_keyboard()
        )
        context.user_data.clear()
        return

    if text == "✅ Виконані":
        events = get_user_events(user_id)

        if not events:
            await update.message.reply_text(
                "📭 Немає активних подій.",
                reply_markup=main_keyboard()
            )
            return

        keyboard = []

        for event in events[:10]:
            keyboard.append([
                InlineKeyboardButton(
                    event.text,
                    callback_data=f"complete_{event.id}"
                )
            ])

        await update.message.reply_text(
            "✅ Яку подію позначити як виконану?",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return

    if text == "✏️ Редагувати":
        events = get_user_events(user_id)

        if not events:
            await update.message.reply_text(
                "📭 Немає подій для редагування.",
                reply_markup=main_keyboard()
            )
            return

        keyboard = []

        for event in events[:10]:
            keyboard.append([
                InlineKeyboardButton(
                    event.text,
                    callback_data=f"edit_select_{event.id}"
                )
            ])

        await update.message.reply_text(
            "✏️ Яку подію редагувати?",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return

    if text == "➕ Додати":
        await update.message.reply_text(
            "📅 Введи дату события (наприклад: завтра, 15.08, у понеділок):",
            reply_markup=add_event_step_menu()
        )
        context.user_data['adding_event'] = True
        context.user_data['step'] = 'date'
        return

    if context.user_data.get('adding_event'):
        if text == "❌ Скасувати":
            context.user_data.clear()
            await update.message.reply_text(
                "❌ Додавання скасовано.",
                reply_markup=main_keyboard()
            )
            return

        if context.user_data.get('step') == 'date':
            context.user_data['event_date'] = text
            context.user_data['step'] = 'time'
            await update.message.reply_text(
                "⏰ Введи час события (наприклад: 15:00, 18:30):",
                reply_markup=add_event_step_menu()
            )
            return

        elif context.user_data.get('step') == 'time':
            context.user_data['event_time'] = text
            context.user_data['step'] = 'name'
            await update.message.reply_text(
                "📝 Введи назву события (наприклад: купити продукти):",
                reply_markup=add_event_step_menu()
            )
            return

        elif context.user_data.get('step') == 'name':
            context.user_data['event_name'] = text
            context.user_data['step'] = 'remind'
            await update.message.reply_text(
                "🔔 За скільки хвилин нагадати? (0 = в час события, наприклад: 15):",
                reply_markup=add_event_step_menu()
            )
            return

        elif context.user_data.get('step') == 'remind':
            try:
                remind_minutes = int(text)
            except ValueError:
                await update.message.reply_text(
                    "❌ Будь ласка, введи число (наприклад: 15)",
                    reply_markup=add_event_step_menu()
                )
                return

            date_str = context.user_data.get('event_date')
            time_str = context.user_data.get('event_time')
            event_name = context.user_data.get('event_name')

            from services.parser import smart_parse_datetime

            datetime_str = f"{date_str} {time_str}"
            parsed_datetime = smart_parse_datetime(datetime_str)

            if not parsed_datetime:
                await update.message.reply_text(
                    "❌ Не зміг розпізнати дату/час. Спробуй ще раз.",
                    reply_markup=main_keyboard()
                )
                context.user_data.clear()
                return

            remind_at = parsed_datetime - timedelta(minutes=remind_minutes)

            event = create_event(user_id, event_name, remind_at)

            await update.message.reply_text(
                f"✅ Подія створена!\n\n"
                f"📝 {event_name}\n"
                f"📅 {parsed_datetime.strftime('%d.%m.%Y %H:%M')}\n"
                f"🔔 Нагадання за {remind_minutes} хвилин",
                reply_markup=main_keyboard()
            )

            context.user_data.clear()
            return

    # ============================================================
    # ОБРОБКА ПРИРОДНОЇ МОВИ ЧЕЗ AI
    # ============================================================

    try:
        result = understand_with_ai(text)
    except Exception as e:
        print(f"❌ Помилка AI: {e}")

        await update.message.reply_text(
            "❌ Не вдалося обробити запит. Спробуй ще раз.",
            reply_markup=main_keyboard()
        )
        return

    action = result.get("action")

    print(f"✅ Action: {action}")

    # ============================================================
    # СТВОРЕННЯ ПОДІЇ
    # ============================================================

    if action == "create_event":

        event_datetime = result.get("datetime")

        if not event_datetime:

            await update.message.reply_text(
                "❌ Не зміг визначити дату та час події.\n\n"
                "Наприклад:\n"
                "Завтра о 18:00 купити продукти",
                reply_markup=main_keyboard()
            )

            return

        remind_before = result.get(
            "remind_before_minutes",
            0
        )

        try:
            remind_before = int(remind_before)
        except (TypeError, ValueError):
            remind_before = 0

        if remind_before < 0:
            remind_before = 0

        remind_at = event_datetime - timedelta(
            minutes=remind_before
        )

        print(
            f"📅 Подія: {event_datetime}"
        )

        print(
            f"⏰ Нагадування: {remind_at}"
        )

        print(
            f"🔔 За {remind_before} хвилин"
        )

        event = create_event(
            user_id,
            result.get("text", "Нагадування"),
            remind_at
        )

        if remind_before > 0:

            await update.message.reply_text(

                "✅ Нагадування створено!\n\n"

                f"📝 {result.get('text', 'Нагадування')}\n"

                f"📅 Поді��: "
                f"{event_datetime.strftime('%d.%m.%Y %H:%M')}\n"

                f"⏰ Нагадаю за {remind_before} хвилин\n"

                f"🔔 Нагадування: "
                f"{remind_at.strftime('%d.%m.%Y %H:%M')}",

                reply_markup=main_keyboard()

            )

        else:

            await update.message.reply_text(

                "✅ Нагадування створено!\n\n"

                f"📝 {result.get('text', 'Нагадування')}\n"

                f"⏰ "
                f"{event_datetime.strftime('%d.%m.%Y %H:%M')}",

                reply_markup=main_keyboard()

            )

        return

    # ============================================================
    # ВИДАЛИТИ ОСТАННЮ ПОДІЮ
    # ============================================================

    if action == "delete_last":

        deleted = delete_last_event(user_id)

        if deleted:

            await update.message.reply_text(
                f"🗑 Видалено:\n\n"
                f"📝 {deleted}",
                reply_markup=main_keyboard()
            )

        else:

            await update.message.reply_text(
                "📭 Немає подій для видалення.",
                reply_markup=main_keyboard()
            )

        return

    # ============================================================
    # ВИДАЛИТИ ПОДІЮ ЗА НАЗВОЮ
    # ============================================================

    if action == "delete_by_name":

        name = result.get(
            "name",
            ""
        ).strip()

        if not name:

            await update.message.reply_text(
                "❌ Не вказано, яку подію видалити.",
                reply_markup=main_keyboard()
            )

            return

        events = search_event_by_name(
            user_id,
            name
        )

        if events:

            event = events[0]

            delete_event(
                user_id,
                event.id
            )

            await update.message.reply_text(
                f"🗑 Видалено:\n\n"
                f"📝 {event.text}",
                reply_markup=main_keyboard()
            )

        else:

            await update.message.reply_text(
                f"❌ Не знайшов подію: {name}",
                reply_markup=main_keyboard()
            )

        return

    # ============================================================
    # ПОШУК / СПИСОК ПОДІЙ
    # ============================================================

    if action == "search_events":

        events = get_user_events(
            user_id
        )

        if not events:

            await update.message.reply_text(
                "📭 Подій поки немає.",
                reply_markup=main_keyboard()
            )

            return

        msg = "📅 Твої події:\n\n"

        for i, event in enumerate(
            events,
            1
        ):

            msg += (
                f"{i}. 📝 {event.text}\n"
                f"   ⏰ "
                f"{event.remind_at.strftime('%d.%m.%Y %H:%M')}\n\n"
            )

        await update.message.reply_text(
            msg,
            reply_markup=main_keyboard()
        )

        return

    # ============================================================
    # ПЕРЕНЕСЕННЯ ПОДІЇ
    # ============================================================

    if action == "reschedule":

        event_name = result.get(
            "name"
        )

        new_datetime = result.get(
            "datetime"
        )

        if not event_name:

            await update.message.reply_text(
                "❌ Не зрозумів, яку подію перенести.",
                reply_markup=main_keyboard()
            )

            return

        if not new_datetime:

            await update.message.reply_text(
                "❌ Не зміг визначити новий час.",
                reply_markup=main_keyboard()
            )

            return

        updated = reschedule_event_by_name(
            user_id,
            event_name,
            new_datetime
        )

        if updated:

            await update.message.reply_text(

                "✅ Подію перенесено!\n\n"

                f"📝 {event_name}\n"

                f"⏰ "
                f"{new_datetime.strftime('%d.%m.%Y %H:%M')}",

                reply_markup=main_keyboard()

            )

        else:

            await update.message.reply_text(
                "❌ Подію не знайдено.",
                reply_markup=main_keyboard()
            )

        return

    # ============================================================
    # ПОЗНАЧИТИ ЯК ВИКОНАНУ
    # ============================================================

    if action == "complete":

        name = result.get(
            "name"
        )

        if name:

            events = search_event_by_name(
                user_id,
                name
            )

            if events:

                event = events[0]

                complete_event(
                    event.id
                )

                await update.message.reply_text(
                    f"✅ Виконано:\n\n"
                    f"📝 {event.text}",
                    reply_markup=main_keyboard()
                )

                return

        events = get_user_events(
            user_id
        )

        if not events:

            await update.message.reply_text(
                "📭 Немає активних подій.",
                reply_markup=main_keyboard()
            )

            return

        keyboard = []

        for event in events[:10]:

            keyboard.append([

                InlineKeyboardButton(
                    event.text,
                    callback_data=f"complete_{event.id}"
                )

            ])

        await update.message.reply_text(

            "✅ Яку подію позначити як виконану?",

            reply_markup=InlineKeyboardMarkup(
                keyboard
            )

        )

        return

    # ============================================================
    # НІЧОГО НЕ ЗРОЗУМІВ
    # ============================================================

    if action == "unknown":

        await update.message.reply_text(

            "🤔 Не зрозумів запит.\n\n"

            "Можеш написати природною мовою, наприклад:\n\n"

            "📅 Завтра о 15:00 перукар\n"
            "⏰ Через 30 хвилин зателефонувати\n"
            "🗑 Видали тренування\n"
            "🔎 Що у мене завтра?\n"
            "✅ Виконано тренування\n"
            "🔁 Перенеси зустріч на понеділок о 10",

            reply_markup=main_keyboard()

        )

        return

    # ============================================================
    # ПОМИЛКА
    # ============================================================

    if action == "error":

        await update.message.reply_text(

            "❌ Сталася помилка:\n\n"
            f"{result.get('message', 'Невідома помилка')}",

            reply_markup=main_keyboard()

        )

        return


async def handle_search_period(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    text: str
):
    """Обробляє вибір періоду пошуку"""

    user_id = update.effective_user.id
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
        return

    from database.crud import get_events_by_date_range

    events = get_events_by_date_range(user_id, start_date, end_date)

    if not events:
        await update.message.reply_text(
            f"📭 Немає подій {period_name}.",
            reply_markup=main_keyboard()
        )
        return

    msg = f"📅 События {period_name}:\n\n"

    for i, event in enumerate(events, 1):
        msg += (
            f"{i}. 📝 {event.text}\n"
            f"   ⏰ {event.remind_at.strftime('%d.%m.%Y %H:%M')}\n\n"
        )

    await update.message.reply_text(msg, reply_markup=main_keyboard())


# ================================================================
# CALLBACK-КНОПКИ
# ================================================================

async def handle_callback(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    """
    Обробляє натискання inline-кнопок.
    """

    query = update.callback_query

    if not query:
        logger.error("❌ query is None!")
        return

    user_id = query.from_user.id
    data = query.data

    logger.info(f"📲 Callback received: {data} from user {user_id}")

    try:
        await query.answer()
    except Exception as e:
        logger.error(f"❌ Error answering query: {e}")

    # ============================================================
    # ПОЗНАЧИТИ ПОДІЮ ЯК ВИКОНАНУ
    # ============================================================

    if data.startswith("complete_"):
        logger.info(f"✅ Completing event")

        try:
            event_id = int(
                data.split("_")[1]
            )

            event = get_event_by_id(
                user_id,
                event_id
            )

            if not event:

                await query.edit_message_text(
                    "❌ Подію не знайдено."
                )

                return

            complete_event(
                event_id
            )

            await query.edit_message_text(

                "✅ Виконано:\n\n"
                f"📝 {event.text}"

            )

            logger.info(f"✅ Event {event_id} completed successfully")

        except Exception as e:
            logger.error(f"❌ Error completing event: {e}")
            await query.edit_message_text(f"❌ Помилка: {e}")

        return

    # ============================================================
    # ПЕРЕНЕСЕННЯ НАГАДУВАННЯ
    # ============================================================

    if data.startswith("remind_"):
        logger.info(f"⏰ Rescheduling reminder")

        try:
            parts = data.split("_")

            if len(parts) < 3:
                logger.error(f"❌ Invalid remind data: {data}")
                return

            event_id = int(
                parts[1]
            )

            minutes = int(
                parts[2]
            )

            event = get_event_by_id(
                user_id,
                event_id
            )

            if not event:

                await query.edit_message_text(
                    "❌ Подію не знайдено."
                )

                return

            new_datetime = (
                event.remind_at
                + timedelta(minutes=minutes)
            )

            reschedule_event_by_name(
                user_id,
                event.text,
                new_datetime
            )

            await query.edit_message_text(

                "⏰ Час нагадування змінено:\n\n"

                f"📝 {event.text}\n"

                f"🔔 "
                f"{new_datetime.strftime('%d.%m.%Y %H:%M')}"

            )

            logger.info(f"⏰ Reminder rescheduled: +{minutes} minutes")

        except Exception as e:
            logger.error(f"❌ Error rescheduling reminder: {e}")
            await query.edit_message_text(f"❌ Помилка: {e}")

        return

    # ============================================================
    # РЕДАГУВАННЯ СОБЫТИЯ
    # ============================================================

    if data.startswith("edit_select_"):
        logger.info(f"📝 Edit event selected")

        try:
            event_id = int(
                data.split("_")[2]
            )

            event = get_event_by_id(
                user_id,
                event_id
            )

            if not event:
                await query.edit_message_text(
                    "❌ Подію не знайдено."
                )
                return

            context.user_data['edit_event_id'] = event_id

            keyboard = [
                [
                    InlineKeyboardButton("📝 Назва", callback_data=f"edit_field_{event_id}_name"),
                    InlineKeyboardButton("📅 Дата/час", callback_data=f"edit_field_{event_id}_datetime"),
                ],
                [
                    InlineKeyboardButton("🔔 Нагадання", callback_data=f"edit_field_{event_id}_remind"),
                    InlineKeyboardButton("❌ Скасувати", callback_data=f"cancel_edit_{event_id}"),
                ]
            ]

            await query.edit_message_text(
                f"✏️ Редагування события:\n\n"
                f"📝 {event.text}\n"
                f"⏰ {event.remind_at.strftime('%d.%m.%Y %H:%M')}\n\n"
                "Виберіть, що редагувати:",
                reply_markup=InlineKeyboardMarkup(keyboard)
            )

        except Exception as e:
            logger.error(f"❌ Error selecting event for edit: {e}")
            await query.edit_message_text(f"❌ Помилка: {e}")

        return

    if data.startswith("cancel_edit_"):
        logger.info(f"❌ Edit cancelled")

        try:
            await query.edit_message_text(
                "❌ Редагування скасовано."
            )

            context.user_data.clear()

        except Exception as e:
            logger.error(f"❌ Error cancelling edit: {e}")

        return

    logger.warning(f"⚠️ Unknown callback data: {data}")
