from fastapi import FastAPI, Request, HTTPException
from starlette.responses import RedirectResponse

from app.routes.auth import router as auth_router
from app.routes.students import router as student_router
from app.routes.etl import router as etl_router
from app.routes.api import router as api_router
from app.seed import init_db
from app.templates import templates

app = FastAPI()

init_db()
app.include_router(auth_router)
app.include_router(student_router)
app.include_router(etl_router)
app.include_router(api_router)


@app.exception_handler(401)
def not_logged_in(request: Request, exc: HTTPException):
    response = RedirectResponse("/login", status_code=302)
    response.delete_cookie("session_id")
    return response


@app.exception_handler(403)
def forbidden(request: Request, exc: HTTPException):
    return templates.TemplateResponse(
        request=request,
        name="403.html",
        context={"needed_role": exc.detail.get("needed_role")},
    )