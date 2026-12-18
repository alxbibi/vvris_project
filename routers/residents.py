from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from database import get_db
from dependencies import require_commandant
from models import Residents, Rooms, Users
from schemas import ResidentIn, format_validation_errors
from templates import templates

router = APIRouter()


def render_residents(request, db, user, errors=None, form=None, msg=None):
    residents = db.scalars(select(Residents).order_by(Residents.id)).all()
    rooms = db.scalars(select(Rooms).order_by(Rooms.floor, Rooms.room_number)).all()
    students = db.scalars(select(Users).where(Users.role == "student").order_by(Users.full_name)).all()

    occupied_user_ids = {r.user_id for r in residents if r.user_id is not None}
    available_students = [s for s in students if s.id not in occupied_user_ids]

    return templates.TemplateResponse(
        request,
        "residents_list.html",
        {
            "user": user,
            "residents": residents,
            "rooms": rooms,
            "students": available_students,
            "errors": errors or [],
            "form": form or {},
            "msg": msg,
        },
        status_code=400 if errors else 200,
    )


@router.get("/residents", response_class=HTMLResponse)
def residents_list(
    request: Request,
    db: Session = Depends(get_db),
    user: Users = Depends(require_commandant),
    msg: str | None = None,
):
    success_text = None
    if msg == "added":
        success_text = "Студент заселён"
    elif msg == "deleted":
        success_text = "Жилец выселен"
    return render_residents(request, db, user, msg=success_text)


@router.post("/residents/add", response_class=HTMLResponse)
def resident_add(
    request: Request,
    db: Session = Depends(get_db),
    user: Users = Depends(require_commandant),
    user_id: str = Form(),
    room_id: str = Form(),
    faculty: str = Form(),
    course: str = Form(),
    check_in_date: str = Form(),
):
    form = {"user_id": user_id, "room_id": room_id, "faculty": faculty, "course": course, "check_in_date": check_in_date}
    try:
        data = ResidentIn(user_id=user_id, room_id=room_id, faculty=faculty, course=course, check_in_date=check_in_date)
    except ValidationError as exc:
        return render_residents(request, db, user, errors=format_validation_errors(exc), form=form)

    student = db.scalar(select(Users).where(Users.id == data.user_id))
    if student is None:
        return render_residents(request, db, user, errors=["Студент не найден"], form=form)

    if db.scalar(select(Residents).where(Residents.user_id == data.user_id)) is not None:
        return render_residents(request, db, user, errors=["Студент уже заселён"], form=form)

    room = db.scalar(select(Rooms).where(Rooms.id == data.room_id))
    if room is None:
        return render_residents(request, db, user, errors=["Комната не найдена"], form=form)

    if len(room.residents) >= room.capacity:
        return render_residents(request, db, user, errors=["В комнате нет свободных мест"], form=form)

    db.add(
        Residents(
            user_id=data.user_id,
            room_id=data.room_id,
            faculty=data.faculty,
            course=data.course,
            check_in_date=data.check_in_date,
        )
    )
    if room.status == "available":
        room.status = "occupied"
    db.commit()

    return RedirectResponse("/residents?msg=added", status_code=302)


@router.post("/residents/{resident_id}/delete", response_class=RedirectResponse)
def resident_delete(resident_id: int, db: Session = Depends(get_db), user: Users = Depends(require_commandant)):
    resident = db.scalar(select(Residents).where(Residents.id == resident_id))
    if resident is None:
        raise HTTPException(status_code=404, detail="Жилец не найден")

    db.delete(resident)
    db.commit()
    return RedirectResponse("/residents?msg=deleted", status_code=302)
