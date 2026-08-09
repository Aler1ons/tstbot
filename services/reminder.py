from database.crud import (
    get_due_events,
    complete_event
)
from telegram import InlineKeyboardButton, InlineKeyboardMarkup
import logging

logger = logging.getLogger(__name__)


async def send_reminders(app):
    """Відправляє нагадування з кнопками"""
    
    try:
        events = get_due_events()
        
        if not events:
            return
        
        for event in events:
            try:
                # Кнопки для нагадування
                keyboard = [
                    [
                        InlineKeyboardButton("✅ Виконано", callback_data=f"complete_{event.id}"),
                    ],
                    [
                        InlineKeyboardButton("⏰ Через 10 хв", callback_data=f"remind_{event.id}_10"),
                        InlineKeyboardButton("⏰ Через 20 хв", callback_data=f"remind_{event.id}_20"),
                    ],
                    [
                        InlineKeyboardButton("⏰ Через 30 хв", callback_data=f"remind_{event.id}_30"),
                    ]
                ]
                
                await app.bot.send_message(
                    chat_id=event.user_id,
                    text=(
                        f"🔔 <b>Нагадування!</b>\n\n"
                        f"📝 <b>{event.text}</b>\n"
                        f"⏰ {event.remind_at.strftime('%d.%m.%Y %H:%M')}"
                    ),
                    parse_mode="HTML",
                    reply_markup=InlineKeyboardMarkup(keyboard)
                )
                
                # Не помічаємо як виконану, щоб знову нагадати
                if not event.recurrence_pattern:
                    complete_event(event.id)
                else:
                    complete_event(event.id)
            
            except Exception as e:
                logger.error(f"❌ Помилка при відправці нагадування: {e}")
    
    except Exception as e:
        logger.error(f"❌ Критична помилка в send_reminders: {e}")