from database.db import SessionLocal
from database.models import Memory



def save_memory(
    user_id,
    key,
    value
):

    db = SessionLocal()


    memory = Memory(
        user_id=user_id,
        key=key,
        value=value
    )


    db.add(memory)

    db.commit()

    db.close()




def get_memory(
    user_id,
    key
):

    db = SessionLocal()


    memory = (
        db.query(Memory)
        .filter(
            Memory.user_id == user_id,
            Memory.key == key
        )
        .first()
    )


    db.close()


    if memory:

        return memory.value


    return None




def get_all_memory(
    user_id
):

    db = SessionLocal()


    memories = (
        db.query(Memory)
        .filter(
            Memory.user_id == user_id
        )
        .all()
    )


    db.close()


    return memories




def delete_memory(
    user_id,
    key
):

    db = SessionLocal()


    memory = (
        db.query(Memory)
        .filter(
            Memory.user_id == user_id,
            Memory.key == key
        )
        .first()
    )


    if memory:

        db.delete(memory)

        db.commit()


    db.close()