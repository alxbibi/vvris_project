from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from database import get_db
from models import Sessions, Users
from schemas import RegisterIn, format_validation_errors
from security import generate_session_token, hash_password, verify_password
from templates import templates

router = APIRouter()


@router.get("/register", response_class=HTMLResponse)
def register_page(request: Request):
    return templates.TemplateResponse(request, "register.html", {"user": None, "form": {}})


@router.post("/register", response_class=HTMLResponse)
def register(
    request: Request,
    db: Session = Depends(get_db),
    email: str = Form(),
    full_name: str = Form(),
    password: str = Form(),
    password_confirm: str = Form(),
):
    form = {"email": email, "full_name": full_name}
    try:
        data = RegisterIn(
            email=email,
            full_name=full_name,
            password=password,
            password_confirm=password_confirm,
        )
    except ValidationError as exc:
        return templates.TemplateResponse(
            request,
            "register.html",
            {"user": None, "errors": format_validation_errors(exc), "form": form},
            status_code=400,
        )

    normalized_email = str(data.email).lower()
    if db.scalar(select(Users).where(Users.email == normalized_email)) is not None:
        return templates.TemplateResponse(
            request,
            "register.html",
            {"user": None, "errors": ["Пользователь с таким email уже зарегистрирован"], "form": form},
            status_code=400,
        )

    user = Users(
        email=normalized_email,
        full_name=data.full_name,
        password_hash=hash_password(data.password),
        role="student",
    )
    db.add(user)
    db.commit()

    return RedirectResponse("/login?msg=registered", status_code=302)


@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request, error: str | None = None, msg: str | None = None):
    error_text = "Неверный email или пароль" if error == "wrong" else None
    success_text = "Регистрация успешна. Теперь войдите." if msg == "registered" else None
    return templates.TemplateResponse(
        request,
        "login.html",
        {"user": None, "error": error_text, "msg": success_text},
    )


@router.post("/login", response_class=RedirectResponse)
def login(
    db: Session = Depends(get_db),
    email: str = Form(),
    password: str = Form(),
):
    user = db.scalar(select(Users).where(Users.email == email.strip().lower()))
    if user is None or not verify_password(password, user.password_hash):
        return RedirectResponse("/login?error=wrong", status_code=302)

    token = generate_session_token()
    db.add(Sessions(token=token, user_id=user.id))
    db.commit()

    response = RedirectResponse("/", status_code=302)
    response.set_cookie("session_token", token, httponly=True)
    return response


@router.post("/logout", response_class=RedirectResponse)
def logout(request: Request, db: Session = Depends(get_db)):
    token = request.cookies.get("session_token")
    if token:
        session = db.scalar(select(Sessions).where(Sessions.token == token))
        if session is not None:
            db.delete(session)
            db.commit()

    response = RedirectResponse("/login", status_code=302)
    response.delete_cookie("session_token")
    return response
