import csv
import io

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from database import get_db
from dependencies import require_commandant, require_user
from models import ROOM_STATUS_LABELS, REQUEST_STATUS_LABELS, Rooms, Users
from schemas import RoomCsvRow, RoomIn, format_validation_errors
from templates import templates

router = APIRouter()


def render_room_form(request, user, errors=None, form=None, room=None, mode="create"):
    return templates.TemplateResponse(
        request,
        "room_form.html",
        {"user": user, "errors": errors or [], "form": form or {}, "room": room, "mode": mode},
        status_code=400 if errors else 200,
    )


@router.get("/rooms", response_class=HTMLResponse)
def rooms_list(
    request: Request,
    db: Session = Depends(get_db),
    user: Users = Depends(require_user),
    msg: str | None = None,
):
    rooms = db.scalars(select(Rooms).order_by(Rooms.floor, Rooms.room_number)).all()
    rooms_data = [
        {
            "room": room,
            "residents_count": len(room.residents),
            "status_label": ROOM_STATUS_LABELS.get(room.status, room.status),
        }
        for room in rooms
    ]
    success_text = "Комната удалена" if msg == "deleted" else None
    return templates.TemplateResponse(
        request,
        "rooms_list.html",
        {"user": user, "rooms": rooms_data, "msg": success_text},
    )


@router.get("/rooms/import", response_class=HTMLResponse)
def rooms_import_page(request: Request, user: Users = Depends(require_commandant)):
    return templates.TemplateResponse(request, "rooms_import.html", {"user": user, "import_result": False})


@router.post("/rooms/import", response_class=HTMLResponse)
def rooms_import(
    request: Request,
    db: Session = Depends(get_db),
    user: Users = Depends(require_commandant),
    file: UploadFile = File(),
):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        return templates.TemplateResponse(
            request,
            "rooms_import.html",
            {"user": user, "import_result": True, "errors": ["Загрузите файл в формате .csv"]},
            status_code=400,
        )

    content = file.file.read()
    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = content.decode("cp1251")

    existing_numbers = set(db.scalars(select(Rooms.room_number)))

    added = 0
    skipped = []
    errors = []

    reader = csv.DictReader(io.StringIO(text))
    for line_number, row in enumerate(reader, start=2):
        try:
            data = RoomCsvRow(**row)
        except ValidationError as exc:
            errors.append(f"Строка {line_number}: {', '.join(format_validation_errors(exc))}")
            continue

        if data.room_number in existing_numbers:
            skipped.append(f"Строка {line_number}: номер {data.room_number} уже существует")
            continue

        db.add(Rooms(**data.model_dump()))
        existing_numbers.add(data.room_number)
        added += 1

    db.commit()
    return templates.TemplateResponse(
        request,
        "rooms_import.html",
        {"user": user, "import_result": True, "added": added, "skipped": skipped, "errors": errors},
    )


@router.get("/rooms/create", response_class=HTMLResponse)
def room_create_page(request: Request, user: Users = Depends(require_commandant)):
    return render_room_form(request, user, mode="create")


@router.post("/rooms/create", response_class=HTMLResponse)
def room_create(
    request: Request,
    db: Session = Depends(get_db),
    user: Users = Depends(require_commandant),
    room_number: str = Form(),
    floor: str = Form(),
    capacity: str = Form(),
    status: str = Form(),
):
    form = {"room_number": room_number, "floor": floor, "capacity": capacity, "status": status}
    try:
        data = RoomIn(room_number=room_number, floor=floor, capacity=capacity, status=status)
    except ValidationError as exc:
        return render_room_form(request, user, errors=format_validation_errors(exc), form=form, mode="create")

    if db.scalar(select(Rooms).where(Rooms.room_number == data.room_number)) is not None:
        return render_room_form(request, user, errors=["Комната с таким номером уже существует"], form=form, mode="create")

    room = Rooms(**data.model_dump())
    db.add(room)
    db.commit()
    return RedirectResponse(f"/rooms/{room.id}?msg=created", status_code=302)


@router.get("/rooms/{room_id}", response_class=HTMLResponse)
def room_detail(
    request: Request,
    room_id: int,
    db: Session = Depends(get_db),
    user: Users = Depends(require_user),
    msg: str | None = None,
    error: str | None = None,
):
    room = db.scalar(select(Rooms).where(Rooms.id == room_id))
    if room is None:
        raise HTTPException(status_code=404, detail="Комната не найдена")

    error_text = None
    if error == "has_residents":
        error_text = "Нельзя удалить комнату: в ней проживают жильцы."
    elif error == "has_requests":
        error_text = "Нельзя удалить комнату: по ней есть заявки на ремонт."

    success_text = None
    if msg == "created":
        success_text = "Комната создана"
    elif msg == "updated":
        success_text = "Комната обновлена"

    return templates.TemplateResponse(
        request,
        "room_detail.html",
        {
            "user": user,
            "room": room,
            "residents": room.residents,
            "requests": room.repair_requests,
            "room_status_labels": ROOM_STATUS_LABELS,
            "request_status_labels": REQUEST_STATUS_LABELS,
            "error": error_text,
            "msg": success_text,
        },
    )


@router.get("/rooms/{room_id}/edit", response_class=HTMLResponse)
def room_edit_page(
    request: Request,
    room_id: int,
    db: Session = Depends(get_db),
    user: Users = Depends(require_commandant),
):
    room = db.scalar(select(Rooms).where(Rooms.id == room_id))
    if room is None:
        raise HTTPException(status_code=404, detail="Комната не найдена")

    form = {"room_number": room.room_number, "floor": room.floor, "capacity": room.capacity, "status": room.status}
    return render_room_form(request, user, form=form, room=room, mode="edit")


@router.post("/rooms/{room_id}/edit", response_class=HTMLResponse)
def room_edit(
    request: Request,
    room_id: int,
    db: Session = Depends(get_db),
    user: Users = Depends(require_commandant),
    room_number: str = Form(),
    floor: str = Form(),
    capacity: str = Form(),
    status: str = Form(),
):
    room = db.scalar(select(Rooms).where(Rooms.id == room_id))
    if room is None:
        raise HTTPException(status_code=404, detail="Комната не найдена")

    form = {"room_number": room_number, "floor": floor, "capacity": capacity, "status": status}
    try:
        data = RoomIn(room_number=room_number, floor=floor, capacity=capacity, status=status)
    except ValidationError as exc:
        return render_room_form(request, user, errors=format_validation_errors(exc), form=form, room=room, mode="edit")

    existing = db.scalar(select(Rooms).where(Rooms.room_number == data.room_number, Rooms.id != room_id))
    if existing is not None:
        return render_room_form(request, user, errors=["Комната с таким номером уже существует"], form=form, room=room, mode="edit")

    room.room_number = data.room_number
    room.floor = data.floor
    room.capacity = data.capacity
    room.status = data.status
    db.commit()
    return RedirectResponse(f"/rooms/{room.id}?msg=updated", status_code=302)


@router.post("/rooms/{room_id}/delete", response_class=RedirectResponse)
def room_delete(room_id: int, db: Session = Depends(get_db), user: Users = Depends(require_commandant)):
    room = db.scalar(select(Rooms).where(Rooms.id == room_id))
    if room is None:
        raise HTTPException(status_code=404, detail="Комната не найдена")

    if room.residents:
        return RedirectResponse(f"/rooms/{room.id}?error=has_residents", status_code=302)
    if room.repair_requests:
        return RedirectResponse(f"/rooms/{room.id}?error=has_requests", status_code=302)

    db.delete(room)
    db.commit()
    return RedirectResponse("/rooms?msg=deleted", status_code=302)
