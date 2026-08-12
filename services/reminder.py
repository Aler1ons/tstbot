from database.crud import get_due_events, complete_event
from handlers.buttons import reminder_keyboard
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
                await app.bot.send_message(
                    chat_id=event.user_id,
                    text=(
                        f"🔔 <b>Нагадування!</b>\n\n"
                        f"📝 <b>{event.text}</b>\n"
                        f"⏰ {event.remind_at.strftime('%d.%m.%Y %H:%M')}"
                    ),
                    parse_mode="HTML",
                    reply_markup=reminder_keyboard(event.id)
                )
                
                if not event.recurrence_pattern:
                    complete_event(event.id)
                else:
                    complete_event(event.id)
            
            except Exception as e:
                logger.error(f"❌ Помилка при відправці нагадування: {e}")
    
    except Exception as e:
        logger.error(f"❌ Критична помилка в send_reminders: {e}")