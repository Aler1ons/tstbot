"""
Інтент-парсер для розпізнавання намірів користувача
Використовується поряд з GPT для додаткової валідації
"""

from enum import Enum

class Intent(Enum):
    CREATE_EVENT = "create_event"
    DELETE_EVENT = "delete_event"
    EDIT_EVENT = "edit_event"
    SEARCH_EVENTS = "search_events"
    SHOW_EVENTS = "show_events"
    SAVE_MEMORY = "save_memory"
    SHOW_MEMORY = "show_memory"
    DELETE_MEMORY = "delete_memory"
    COMPLETE_EVENT = "complete_event"
    UNKNOWN = "unknown"


def detect_intent(text: str) -> Intent:
    """Визначає намір на основі ключових слів"""
    
    text_lower = text.lower()
    
    # Додавання
    if any(word in text_lower for word in ["нагадай", "додай", "запиши", "запам'ятай"]):
        return Intent.CREATE_EVENT
    
    # Видалення
    if any(word in text_lower for word in ["видали", "видаль", "вилучи", "сотри"]):
        return Intent.DELETE_EVENT
    
    # Редагування
    if any(word in text_lower for word in ["перенеси", "змініть", "зміни", "передвин"]):
        return Intent.EDIT_EVENT
    
    # Пошук
    if any(word in text_lower for word in ["коли", "що", "які", "де", "шукай", "знайди"]):
        return Intent.SEARCH_EVENTS
    
    # Список подій
    if any(word in text_lower for word in ["мої события", "мои события", "список", "показ"]):
        return Intent.SHOW_EVENTS
    
    # Пам'ять
    if any(word in text_lower for word in ["запам'ятай", "я маю", "я мав", "я хочу"]):
        return Intent.SAVE_MEMORY
    
    # Позначити як виконану
    if any(word in text_lower for word in ["готово", "зроблено", "виконано", "закінчено"]):
        return Intent.COMPLETE_EVENT
    
    return Intent.UNKNOWN
