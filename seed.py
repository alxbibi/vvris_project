from datetime import date

from sqlalchemy import select

from database import Base, engine, SessionLocal
from models import RepairRequests, Residents, Rooms, Users
from security import hash_password


def get_or_create_user(db, email, full_name, password, role):
    user = db.scalar(select(Users).where(Users.email == email))
    if user is None:
        user = Users(
            email=email,
            full_name=full_name,
            password_hash=hash_password(password),
            role=role,
        )
        db.add(user)
        db.flush()
    return user


def get_or_create_room(db, room_number, floor, capacity, status):
    room = db.scalar(select(Rooms).where(Rooms.room_number == room_number))
    if room is None:
        room = Rooms(room_number=room_number, floor=floor, capacity=capacity, status=status)
        db.add(room)
        db.flush()
    return room


def init_db():
    Base.metadata.create_all(engine)

    with SessionLocal() as db:
        get_or_create_user(db, "admin@dorm.ru", "Комендант Общежития", "admin123", "commandant")

        students = [
            get_or_create_user(db, "student1@dorm.ru", "Иванов Иван", "student123", "student"),
            get_or_create_user(db, "student2@dorm.ru", "Петров Пётр", "student123", "student"),
            get_or_create_user(db, "student3@dorm.ru", "Сидорова Анна", "student123", "student"),
        ]

        room101 = get_or_create_room(db, "101", 1, 2, "occupied")
        room102 = get_or_create_room(db, "102", 1, 2, "available")
        room201 = get_or_create_room(db, "201", 2, 3, "occupied")
        room202 = get_or_create_room(db, "202", 2, 3, "repair")
        room301 = get_or_create_room(db, "301", 3, 2, "occupied")
        room302 = get_or_create_room(db, "302", 3, 2, "available")

        residents_data = [
            (students[0], room101, "ФИТ", 2),
            (students[1], room201, "ФМФ", 1),
            (students[2], room301, "ФЭФ", 3),
        ]
        for student, room, faculty, course in residents_data:
            if db.scalar(select(Residents).where(Residents.user_id == student.id)) is None:
                db.add(
                    Residents(
                        user_id=student.id,
                        room_id=room.id,
                        faculty=faculty,
                        course=course,
                        check_in_date=date(2026, 9, 1),
                    )
                )

        requests_data = [
            (room101, students[0], "Сломан кран", "На кухне постоянно капает кран.", "new"),
            (room201, students[1], "Не работает розетка", "Розетка у окна искрит и не работает.", "in_progress"),
            (room301, students[2], "Протекает потолок", "После дождя с потолка капает вода.", "done"),
            (room201, students[1], "Шумит холодильник", "Холодильник сильно гудит по ночам.", "new"),
        ]
        for room, author, title, description, status in requests_data:
            exists = db.scalar(
                select(RepairRequests).where(
                    RepairRequests.room_id == room.id,
                    RepairRequests.title == title,
                )
            )
            if exists is None:
                db.add(
                    RepairRequests(
                        room_id=room.id,
                        author_id=author.id,
                        title=title,
                        description=description,
                        status=status,
                    )
                )

        db.commit()


if __name__ == "__main__":
    init_db()
    print("Таблицы созданы, тестовые данные загружены.")
