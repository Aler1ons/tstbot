from sqlalchemy import create_engine

from sqlalchemy.orm import (
    DeclarativeBase,
    sessionmaker
)

from config import DATABASE_URL



engine = create_engine(
    DATABASE_URL,
    connect_args={
        "check_same_thread": False
    }
)



SessionLocal = sessionmaker(
    bind=engine
)



class Base(DeclarativeBase):
    pass



def init_database():

    from database.models import (
        Event,
        Memory
    )


    Base.metadata.create_all(
        engine
    )