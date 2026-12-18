from fastapi import APIRouter
from fastapi.params import Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_role
from app.models.students import Students
from app.models.users import Users
from app.schemas import StudentsOut, StudentsIn

router = APIRouter()

@router.post("/api/students", response_model=StudentsOut, status_code=201)
def create_student(
    payload: StudentsIn,
    db: Session = Depends(get_db),
    user: Users = Depends(require_role("admin"))
):
    student = Students(**payload.model_dump())
    db.add(student)
    db.commit()
    return student