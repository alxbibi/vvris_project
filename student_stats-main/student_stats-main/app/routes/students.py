from fastapi import Request, APIRouter, Form
from fastapi.params import Depends
from fastapi.responses import HTMLResponse
from fastapi.responses import RedirectResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.db_api import get_student_by_id, get_student_stats, update_student_by_id
from app.dependencies import require_user, require_role
from app.models.students import Students
from app.models.users import Users
from app.templates import templates

router = APIRouter()

@router.get("/students/create", response_class=HTMLResponse)
def get_create_student_page(
    request: Request,
    user: Users = Depends(require_role("admin")),
):
    return templates.TemplateResponse(
        request=request,
        name="student_new.html"
    )


@router.get("/students/{id}", response_class=HTMLResponse)
def student_info(
        id: int,
        request: Request,
        db: Session = Depends(get_db),
        user: Users = Depends(require_user),
):
    student = get_student_by_id(db, id)
    return templates.TemplateResponse(
        request=request,
        name="student.html",
        context={
            "student": student,
            "user": user
        }
    )


@router.get("/students/{student_id}/edit", response_class=HTMLResponse)
def student_edit_page(
        student_id: int,
        request: Request,
        db: Session = Depends(get_db),
        user: Users = Depends(require_role("moderator")),
):
    student = get_student_by_id(db, student_id)
    return templates.TemplateResponse(
        request=request,
        name="student_edit.html",
        context={
            "student": student,
            "user": user
        }
    )


@router.post("/students/{student_id}/edit", response_class=RedirectResponse)
def student_edit(
        student_id: int,
        db: Session = Depends(get_db),
        inf_score: int = Form(),
        ma_score: int = Form(),
        history_score: int = Form(),
        user: Users = Depends(require_role("moderator"))
):
    student_data = {
        "inf_score": inf_score,
        "ma_score": ma_score,
        "history_score": history_score,
    }
    update_student_by_id(db, student_id, student_data)

    return RedirectResponse(
        "/students/{id}/edit".format(id=student_id),
        status_code=302,
    )


@router.get("/students", response_class=HTMLResponse)
def students_info(
        request: Request,
        db: Session = Depends(get_db),
        user: Users = Depends(require_user),
):
    students = db.scalars(select(Students).order_by(Students.id)).all()
    return templates.TemplateResponse(
        request=request,
        name="students.html",
        context={
            "students": students,
            "user": user
        }
    )

@router.get("/stat", response_class=HTMLResponse)
def stat_page(
        request: Request,
        db: Session = Depends(get_db),
        user: Users = Depends(require_user),
):
    stats = get_student_stats(db)
    return templates.TemplateResponse(
        request=request,
        name="stat.html",
        context={
            "stats": stats,
            "user": user
        }
    )
