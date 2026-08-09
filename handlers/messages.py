from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes
from datetime import timedelta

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

    try:
        result = understand_with_ai(text)
    except Exception as e:
        print(f"❌ Помилка AI: {e}")

        await update.message.reply_text(
            "❌ Не вдалося обробити запит. Спробуй ще раз."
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
                "Завтра о 18:00 купити продукти"
            )

            return

        # --------------------------------------------------------
        # За скільки хвилин ДО події нагадати
        # --------------------------------------------------------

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

        # --------------------------------------------------------
        # Обчислюємо фактичний час відправки нагадування
        # --------------------------------------------------------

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

        # --------------------------------------------------------
        # Зберігаємо саме час нагадування
        # --------------------------------------------------------

        event = create_event(
            user_id,
            result.get("text", "Нагадування"),
            remind_at
        )

        # --------------------------------------------------------
        # Відповідь користувачу
        # --------------------------------------------------------

        if remind_before > 0:

            await update.message.reply_text(

                "✅ Нагадування створено!\n\n"

                f"📝 {result.get('text', 'Нагадування')}\n"

                f"📅 Подія: "
                f"{event_datetime.strftime('%d.%m.%Y %H:%M')}\n"

                f"⏰ Нагадаю за {remind_before} хвилин\n"

                f"🔔 Нагадування: "
                f"{remind_at.strftime('%d.%m.%Y %H:%M')}"

            )

        else:

            await update.message.reply_text(

                "✅ Нагадування створено!\n\n"

                f"📝 {result.get('text', 'Нагадування')}\n"

                f"⏰ "
                f"{event_datetime.strftime('%d.%m.%Y %H:%M')}"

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
                f"📝 {deleted}"
            )

        else:

            await update.message.reply_text(
                "📭 Немає подій для видалення."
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
                "❌ Не вказано, яку подію видалити."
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
                f"📝 {event.text}"
            )

        else:

            await update.message.reply_text(
                f"❌ Не знайшов подію: {name}"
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
                "📭 Подій поки немає."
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
            msg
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
                "❌ Не зрозумів, яку подію перенести."
            )

            return

        if not new_datetime:

            await update.message.reply_text(
                "❌ Не зміг визначити новий час."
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
                f"{new_datetime.strftime('%d.%m.%Y %H:%M')}"

            )

        else:

            await update.message.reply_text(
                "❌ Подію не знайдено."
            )

        return

    # ============================================================
    # ПОЗНАЧИТИ ЯК ВИКОНАНУ
    # ============================================================

    if action == "complete":

        name = result.get(
            "name"
        )

        # --------------------------------------------------------
        # Якщо GPT знає назву
        # --------------------------------------------------------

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
                    f"📝 {event.text}"
                )

                return

        # --------------------------------------------------------
        # Якщо назву не визначено
        # --------------------------------------------------------

        events = get_user_events(
            user_id
        )

        if not events:

            await update.message.reply_text(
                "📭 Немає активних подій."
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
            "🔁 Перенеси зустріч на понеділок о 10"

        )

        return

    # ============================================================
    # ПОМИЛКА
    # ============================================================

    if action == "error":

        await update.message.reply_text(

            "❌ Сталася помилка:\n\n"
            f"{result.get('message', 'Невідома помилка')}"

        )

        return

    # ============================================================
    # НЕВІДОМА ДІЯ
    # ============================================================

    await update.message.reply_text(
        "🤔 Не зрозумів, що потрібно зробити."
    )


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

    user_id = query.from_user.id
    data = query.data

    await query.answer()

    # ============================================================
    # ПОЗНАЧИТИ ПОДІЮ ЯК ВИКОНАНУ
    # ============================================================

    if data.startswith("complete_"):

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

        return

    # ============================================================
    # ПЕРЕНЕСЕННЯ НАГАДУВАННЯ
    # ============================================================

    if data.startswith("remind_"):

        parts = data.split("_")

        if len(parts) < 3:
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

        return