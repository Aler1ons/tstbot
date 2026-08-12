from database.db import SessionLocal
from database.models import Event
from datetime import datetime, timedelta
from sqlalchemy import func


def create_event(
    user_id,
    text,
    remind_at,
    recurrence_pattern=None,
    recurrence_day=None,
    recurrence_date=None
):
    """Створює нову подію"""
    
    with SessionLocal() as db:
        event = Event(
            user_id=user_id,
            text=text,
            remind_at=remind_at,
            recurrence_pattern=recurrence_pattern,
            recurrence_day=recurrence_day,
            recurrence_date=recurrence_date
        )

        db.add(event)
        db.commit()
        db.refresh(event)

        return event


def get_user_events(user_id, include_completed=False):
    """Отримує всі невиконані події користувача"""
    
    with SessionLocal() as db:
        query = (
            db.query(Event)
            .filter(Event.user_id == user_id)
            .order_by(Event.remind_at)
        )
        
        if not include_completed:
            query = query.filter(Event.completed == False)
        
        return query.all()


def get_events_by_date_range(user_id, start_date, end_date):
    """Отримує події у діапазоні дат"""
    
    with SessionLocal() as db:
        return (
            db.query(Event)
            .filter(Event.user_id == user_id)
            .filter(Event.completed == False)
            .filter(Event.remind_at >= start_date)
            .filter(Event.remind_at <= end_date)
            .order_by(Event.remind_at)
            .all()
        )


def search_event_by_name(user_id, name):
    """Шукає подію по назві (часткова відповідність)"""
    
    with SessionLocal() as db:
        return (
            db.query(Event)
            .filter(Event.user_id == user_id)
            .filter(Event.completed == False)
            .filter(Event.text.ilike(f"%{name}%"))
            .all()
        )


def get_event_by_id(user_id, event_id):
    """Отримує подію по ID"""
    
    with SessionLocal() as db:
        return (
            db.query(Event)
            .filter(Event.id == event_id)
            .filter(Event.user_id == user_id)
            .first()
        )


def delete_event(user_id, event_id):
    """Видаляє подію по ID"""
    
    with SessionLocal() as db:
        event = (
            db.query(Event)
            .filter(Event.id == event_id)
            .filter(Event.user_id == user_id)
            .first()
        )

        if event:
            db.delete(event)
            db.commit()
            return True

        return False


def delete_last_event(user_id):
    """Видаляє останню подію користувача"""
    
    with SessionLocal() as db:
        event = (
            db.query(Event)
            .filter(Event.user_id == user_id)
            .filter(Event.completed == False)
            .order_by(Event.created_at.desc())
            .first()
        )
        
        if event:
            event_text = event.text
            db.delete(event)
            db.commit()
            return event_text
        
        return None


def reschedule_event(user_id, event_id, new_datetime):
    """Змінює дату/час подієї"""
    
    with SessionLocal() as db:
        event = (
            db.query(Event)
            .filter(Event.id == event_id)
            .filter(Event.user_id == user_id)
            .first()
        )
        
        if event:
            event.remind_at = new_datetime
            db.commit()
            return event
        
        return None


def reschedule_event_by_name(user_id, name, new_datetime):
    """Змінює дату/час подієї по назві"""
    
    with SessionLocal() as db:
        event = (
            db.query(Event)
            .filter(Event.user_id == user_id)
            .filter(Event.text.ilike(f"%{name}%"))
            .filter(Event.completed == False)
            .first()
        )
        
        if event:
            event.remind_at = new_datetime
            db.commit()
            return event
        
        return None


def get_due_events():
    """Отримує всі повинні бути відправлені нагадування"""
    
    with SessionLocal() as db:
        return (
            db.query(Event)
            .filter(Event.completed == False)
            .filter(Event.remind_at <= datetime.now())
            .all()
        )


def complete_event(event_id):
    """Позначає подію як виконану"""
    
    with SessionLocal() as db:
        event = db.get(Event, event_id)

        if event:
            event.completed = True
            db.commit()
            
            # Якщо є повторення - створюємо наступну
            if event.recurrence_pattern:
                create_next_recurring_event(event)


def create_next_recurring_event(event):
    """Створює наступну подію для повторюваних подій"""
    
    next_date = calculate_next_recurrence(event.remind_at, event.recurrence_pattern)
    
    if next_date:
        create_event(
            event.user_id,
            event.text,
            next_date,
            event.recurrence_pattern,
            event.recurrence_day,
            event.recurrence_date
        )


def calculate_next_recurrence(current_datetime, pattern):
    """Обчислює наступну дату повторення"""
    
    if pattern == "daily":
        return current_datetime + timedelta(days=1)
    
    elif pattern == "weekly":
        return current_datetime + timedelta(weeks=1)
    
    elif pattern == "monthly":
        # Додаємо місяць
        if current_datetime.month == 12:
            return current_datetime.replace(year=current_datetime.year + 1, month=1)
        else:
            return current_datetime.replace(month=current_datetime.month + 1)
    
    elif pattern == "yearly":
        return current_datetime.replace(year=current_datetime.year + 1)
    
    return None


def get_events_by_date_range(user_id, start_date, end_date):
    """Отримати события в диапазоні дат"""
    session = SessionLocal()
    events = session.query(Event).filter(
        Event.user_id == user_id,
        Event.remind_at >= start_date,
        Event.remind_at < end_date,
        Event.completed == False
    ).all()
    session.close()
    return events