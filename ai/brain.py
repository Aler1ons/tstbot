"""
Основна логіка обробки даних та рішень
"""

from database.crud import get_user_events, search_event_by_name
from services.memory import get_all_memory


class AssistantBrain:
    """Головний мозок асистента"""
    
    def __init__(self, user_id):
        self.user_id = user_id
        self.context = {}
    
    def get_user_context(self):
        """Отримати контекст користувача для GPT"""
        
        events = get_user_events(self.user_id)
        memories = get_all_memory(self.user_id)
        
        context = {
            "events_count": len(events),
            "next_events": [
                {
                    "text": e.text,
                    "time": e.remind_at.strftime("%d.%m.%Y %H:%M")
                }
                for e in events[:3]
            ],
            "memories": [
                {
                    "key": m.key,
                    "value": m.value
                }
                for m in memories
            ]
        }
        
        return context
    
    def is_relevant_to_memory(self, text, existing_memory):
        """Перевірити, чи текст пов'язаний з існуючою пам'яттю"""
        
        text_lower = text.lower()
        
        for memory in existing_memory:
            key = memory.key.lower()
            if key in text_lower or text_lower in key:
                return True
        
        return False


def create_system_prompt(user_context):
    """Створити системний промпт для GPT з контекстом"""
    
    prompt = f"""
Ти персональний Telegram асистент для нагадувань.

КОНТЕКСТ КОРИСТУВАЧА:
- Усього подій: {user_context.get('events_count', 0)}
- Наступні события: {user_context.get('next_events', [])}
- Знаєш про користувача: {user_context.get('memories', [])}

Твоя роль:
1. Розуміти намір користувача українською мовою
2. Розпізнавати додавання, видалення, редагування подій
3. Відповідати дружелюбно і лаконічно
4. Запам'ятовувати інформацію про користувача

Завжди повертай валідний JSON без будь-якого додаткового тексту.
"""
    
    return prompt
