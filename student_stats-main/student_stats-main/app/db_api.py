from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.models.students import Students

def get_student_by_id(db: Session, id: int) -> Students:
    return db.scalar(select(Students).where(Students.id == id))

def get_student_stats(db: Session):
    stats = []
    for subject, column in (
            ("Informatics", Students.inf_score),
            ("Math Analysis", Students.ma_score),
            ("History", Students.history_score),
    ):
        row = db.execute(
            select(func.avg(column), func.max(column), func.min(column))
        ).one()

        stats.append({"subject": subject, "avg": row[0], "max": row[1], "min": row[2]})

    return stats


def update_student_by_id(db: Session, student_id: int, student_data: dict):
    student = get_student_by_id(db, student_id)
    # for key, value in student_data.items():
    #     setattr(student, key, value)
    student.inf_score = student_data["inf_score"]
    student.ma_score = student_data["ma_score"]
    student.history_score = student_data["history_score"]
    db.commit()













