import hashlib

from sqlalchemy import select, func

from app.database import Base, engine, SessionLocal
from app.models.students import Students
from app.models.users import Users

DEFAULT_USERS = [
        ("Kirill", 88, 90, 95),
        ("Bulat", 90, 93, 87),
        ("Leyla", 91, 89, 90),
        ("Aliya", 95, 87, 100),
        ("Aleksey", 86, 86, 86)
]

USERS = [
    ("admin", hashlib.sha256("12345".encode()).hexdigest(), "admin"),
    ("moderator", hashlib.sha256("qwerty".encode()).hexdigest(), "moderator"),
    ("user", hashlib.sha256("asdfg".encode()).hexdigest(), "user"),
]

def init_db():
    Base.metadata.create_all(engine)

    with SessionLocal() as db:
        if db.scalar(select(func.count()).select_from(Students)) == 0:
                for name, inf, ma, history in DEFAULT_USERS:
                    db.add(Students(name=name, inf_score=inf, ma_score=ma, history_score=history))

        print(select(func.count()).select_from(Users))
        print(db.scalar(select(func.count()).select_from(Users)))

        if db.scalar(select(func.count()).select_from(Users)) == 0:
            for username, password, role in USERS:
                db.add(Users(username=username, password=password, role=role))

        db.commit()