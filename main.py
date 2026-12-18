from fastapi import Depends, FastAPI, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from database import get_db
from dependencies import require_user
from exceptions import NotAuthenticatedError, PermissionDeniedError
from models import (
    ROOM_STATUS_LABELS,
    REQUEST_STATUS_LABELS,
    RepairRequests,
    Residents,
    Rooms,
    Users,
)
from routers import auth, residents, requests as requests_router, rooms
from seed import init_db
from templates import templates

app = FastAPI()

init_db()

app.include_router(auth.router)
app.include_router(rooms.router)
app.include_router(residents.router)
app.include_router(requests_router.router)


@app.exception_handler(NotAuthenticatedError)
def handle_not_authenticated(request: Request, exc: NotAuthenticatedError):
    response = RedirectResponse("/login", status_code=302)
    response.delete_cookie("session_token")
    return response


@app.exception_handler(PermissionDeniedError)
def handle_permission_denied(request: Request, exc: PermissionDeniedError):
    return templates.TemplateResponse(
        request=request,
        name="error.html",
        context={
            "user": None,
            "status_code": 403,
            "message": "У вас недостаточно прав для этого действия.",
        },
        status_code=403,
    )


@app.get("/", response_class=HTMLResponse)
def index(request: Request, db: Session = Depends(get_db), user: Users = Depends(require_user)):
    if user.role == "commandant":
        stats = {
            "rooms": db.scalar(select(func.count()).select_from(Rooms)),
            "available": db.scalar(select(func.count()).select_from(Rooms).where(Rooms.status == "available")),
            "residents": db.scalar(select(func.count()).select_from(Residents)),
            "new_requests": db.scalar(select(func.count()).select_from(RepairRequests).where(RepairRequests.status == "new")),
        }
        return templates.TemplateResponse(request, "index.html", {"user": user, "stats": stats})

    resident = db.scalar(select(Residents).where(Residents.user_id == user.id))
    context = {
        "user": user,
        "resident": resident,
        "room_status_labels": ROOM_STATUS_LABELS,
        "request_status_labels": REQUEST_STATUS_LABELS,
    }
    if resident is not None:
        context["neighbors"] = db.scalars(
            select(Residents).where(Residents.room_id == resident.room_id, Residents.user_id != user.id)
        ).all()
        context["my_requests"] = db.scalars(
            select(RepairRequests)
            .where(RepairRequests.room_id == resident.room_id)
            .order_by(RepairRequests.created_at.desc())
        ).all()

    return templates.TemplateResponse(request, "index.html", context)
