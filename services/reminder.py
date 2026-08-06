"""
Сервіс для відправки нагадувань
"""

from database.crud import (
    get_due_events,
    complete_event
)
import logging

logger = logging.getLogger(__name__)


async def send_reminders(app):
    """Відправляє всі нагадування, які настав час"""
    
    try:
        events = get_due_events()
        
        if not events:
            return
        
        logger.info(f"📬 Відправляю {len(events)} нагадувань...")
        
        for event in events:
            try:
                await app.bot.send_message(
                    chat_id=event.user_id,
                    text=(
                        "🔔 <b>Нагадування!</b>\n\n"
                        f"📝 <b>{event.text}</b>\n"
                        f"⏰ {event.remind_at.strftime('%d.%m.%Y %H:%M')}\n\n"
                        "✅ Натисни кнопку <b>✅ Виконані</b> щоб позначити як готово"
                    ),
                    parse_mode="HTML"
                )
                
                # Якщо є повторення - не помічаємо як завершену
                if not event.recurrence_pattern:
                    complete_event(event.id)
                else:
                    # Для повторюваних - помічаємо і створюємо наступну
                    complete_event(event.id)
                    logger.info(f"🔁 Повторення: {event.text} -> {event.recurrence_pattern}")
                
                logger.info(f"✅ Нагадування відправлено користувачу {event.user_id}: {event.text}")
            
            except Exception as e:
                logger.error(f"❌ Помилка при відправці нагадування: {e}")
    
    except Exception as e:
        logger.error(f"❌ Критична помилка в send_reminders: {e}")
