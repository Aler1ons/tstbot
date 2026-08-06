from datetime import datetime

from sqlalchemy.orm import (
    Mapped,
    mapped_column
)

from sqlalchemy import (
    Integer,
    String,
    DateTime,
    Boolean
)

from database.db import Base



class Event(Base):

    __tablename__ = "events"


    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )


    user_id: Mapped[int] = mapped_column(
        Integer,
        index=True
    )


    text: Mapped[str] = mapped_column(
        String
    )


    remind_at: Mapped[datetime] = mapped_column(
        DateTime
    )


    completed: Mapped[bool] = mapped_column(
        Boolean,
        default=False
    )


    # Типи повторення: None, 'daily', 'weekly', 'monthly', 'yearly'
    recurrence_pattern: Mapped[str] = mapped_column(
        String,
        nullable=True,
        default=None
    )


    # День тижня для weekly (0-6, де 0=понеділок)
    recurrence_day: Mapped[int] = mapped_column(
        Integer,
        nullable=True,
        default=None
    )


    # День місяця для monthly (1-31)
    recurrence_date: Mapped[int] = mapped_column(
        Integer,
        nullable=True,
        default=None
    )


    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow
    )




class Memory(Base):

    __tablename__ = "memory"


    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )


    user_id: Mapped[int] = mapped_column(
        Integer,
        index=True
    )


    key: Mapped[str] = mapped_column(
        String
    )


    value: Mapped[str] = mapped_column(
        String
    )


    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow
    )