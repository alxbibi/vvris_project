from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from database import get_db
from dependencies import require_commandant, require_user
from models import REQUEST_STATUS_LABELS, RepairRequests, Residents, Rooms, Users
from schemas import RepairRequestIn, RequestStatusIn, format_validation_errors
from templates import templates

router = APIRouter()


def render_requests(request, db, user, errors=None, form=None, msg=None, error=None):
    rooms = db.scalars(select(Rooms).order_by(Rooms.floor, Rooms.room_number)).all()

    if user.role == "commandant":
        requests = db.scalars(select(RepairRequests).order_by(RepairRequests.created_at.desc())).all()
    else:
        resident = db.scalar(select(Residents).where(Residents.user_id == user.id))
        if resident is not None:
            requests = db.scalars(
                select(RepairRequests)
                .where((RepairRequests.room_id == resident.room_id) | (RepairRequests.author_id == user.id))
                .order_by(RepairRequests.created_at.desc())
            ).all()
        else:
            requests = db.scalars(
                select(RepairRequests)
                .where(RepairRequests.author_id == user.id)
                .order_by(RepairRequests.created_at.desc())
            ).all()

    return templates.TemplateResponse(
        request,
        "requests_list.html",
        {
            "user": user,
            "requests": requests,
            "rooms": rooms,
            "request_status_labels": REQUEST_STATUS_LABELS,
            "errors": errors or [],
            "form": form or {},
            "msg": msg,
            "error": error,
        },
        status_code=400 if errors else 200,
    )


@router.get("/requests", response_class=HTMLResponse)
def requests_list(
    request: Request,
    db: Session = Depends(get_db),
    user: Users = Depends(require_user),
    msg: str | None = None,
    error: str | None = None,
):
    success_text = None
    if msg == "created":
        success_text = "Заявка создана"
    elif msg == "updated":
        success_text = "Статус заявки обновлён"

    error_text = "Недопустимый статус заявки" if error == "bad_status" else None
    return render_requests(request, db, user, msg=success_text, error=error_text)


@router.post("/requests/create", response_class=HTMLResponse)
def request_create(
    request: Request,
    db: Session = Depends(get_db),
    user: Users = Depends(require_user),
    room_id: str = Form(),
    title: str = Form(),
    description: str = Form(),
):
    form = {"room_id": room_id, "title": title, "description": description}
    try:
        data = RepairRequestIn(room_id=room_id, title=title, description=description)
    except ValidationError as exc:
        return render_requests(request, db, user, errors=format_validation_errors(exc), form=form)

    room = db.scalar(select(Rooms).where(Rooms.id == data.room_id))
    if room is None:
        return render_requests(request, db, user, errors=["Комната не найдена"], form=form)

    if user.role == "student":
        resident = db.scalar(select(Residents).where(Residents.user_id == user.id))
        if resident is None or resident.room_id != data.room_id:
            return render_requests(request, db, user, errors=["Вы можете создавать заявки только по своей комнате"], form=form)

    db.add(
        RepairRequests(
            room_id=data.room_id,
            author_id=user.id,
            title=data.title,
            description=data.description,
        )
    )
    db.commit()
    return RedirectResponse("/requests?msg=created", status_code=302)


@router.post("/requests/{request_id}/status", response_class=RedirectResponse)
def request_status(
    request_id: int,
    db: Session = Depends(get_db),
    user: Users = Depends(require_commandant),
    status: str = Form(),
):
    try:
        data = RequestStatusIn(status=status)
    except ValidationError:
        return RedirectResponse("/requests?error=bad_status", status_code=302)

    repair_request = db.scalar(select(RepairRequests).where(RepairRequests.id == request_id))
    if repair_request is None:
        raise HTTPException(status_code=404, detail="Заявка не найдена")

    repair_request.status = data.status
    db.commit()
    return RedirectResponse("/requests?msg=updated", status_code=302)
