from fastapi import Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from database import get_db
from exceptions import NotAuthenticatedError, PermissionDeniedError
from models import Sessions, Users


def get_current_user(request: Request, db: Session = Depends(get_db)) -> Users | None:
    token = request.cookies.get("session_token")
    if not token:
        return None

    session = db.scalar(select(Sessions).where(Sessions.token == token))
    if session is None:
        return None

    return session.user


def require_user(user: Users | None = Depends(get_current_user)) -> Users:
    if user is None:
        raise NotAuthenticatedError()
    return user


def require_commandant(user: Users = Depends(require_user)) -> Users:
    if user.role != "commandant":
        raise PermissionDeniedError()
    return user
