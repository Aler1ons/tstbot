from openai import OpenAI
import json
from datetime import datetime
import dateparser
from config import OPENAI_API_KEY, TIMEZONE


client = OpenAI(
    api_key=OPENAI_API_KEY
)


def understand_with_ai(text):
    """Розуміє намір користувача за допомогою GPT"""
    
    prompt = f"""
Ти персональний Telegram асистент для нагадувань.

Користувач пише українською.
Твоє завдання визначити, що він хоче.

ВАЖЛИВО: Завжди повертай валідний JSON, без будь-якого іншого тексту.

Якщо це нагадування або подія — поверни:
{{
    "action": "create_event",
    "text": "описова назва події",
    "datetime_str": "дата і час у форматі: 'завтра о 18:00' або '15.08.2024 19:00'"
}}

Якщо це видалення останньої події:
{{
    "action": "delete_last"
}}

Якщо це видалення конкретної події по назві:
{{
    "action": "delete_by_name",
    "name": "назва події"
}}

Якщо це редагування (перенесення) деякої події:
{{
    "action": "reschedule",
    "name": "назва події",
    "datetime_str": "нова дата і час"
}}

Якщо це пошук подій за датою:
{{
    "action": "search_events",
    "period": "завтра" або "цей тиждень" або "цей місяць"
}}

Якщо це пошук конкретної події:
{{
    "action": "search_by_name",
    "name": "назва або частина назви"
}}

Якщо користувач хоче позначити як виконану:
{{
    "action": "complete",
    "name": "назва події"
}}

Якщо це запит списку всіх подій:
{{
    "action": "show_events"
}}

Якщо це питання про пам'ять:
{{
    "action": "show_memory"
}}

Якщо користувач хоче щось запам'ятати:
{{
    "action": "save_memory",
    "key": "тема",
    "value": "деталь"
}}

Інакше поверни:
{{
    "action": "unknown"
}}

Повідомлення користувача:
"{text}"
"""

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": "Ти розумний персональний асистент для Telegram. Завжди повертай JSON без додаткового тексту."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.3,
            max_tokens=500
        )

        answer = response.choices[0].message.content.strip()
        
        # Очищаємо від markdown форматування якщо є
        if answer.startswith("```"):
            answer = answer.split("```")[1].strip()
            if answer.startswith("json"):
                answer = answer[4:].strip()
        
        result = json.loads(answer)
        
        # Парсимо дату якщо потрібно
        if "datetime_str" in result:
            parsed_date = dateparser.parse(
                result["datetime_str"],
                languages=["uk"],
                settings={
                    "PREFER_DATES_FROM": "future",
                    "TIMEZONE": TIMEZONE,
                    "RETURN_AS_TIMEZONE_AWARE": False
                }
            )
            
            if parsed_date:
                result["datetime"] = parsed_date
            else:
                result["datetime"] = None
        
        return result

    except json.JSONDecodeError as e:
        print(f"❌ JSON parse error: {e}")
        return {"action": "error", "message": "Не зміг розпарсити відповідь"}
    except Exception as e:
        print(f"❌ Error in understand_with_ai: {e}")
        return {"action": "error", "message": str(e)}