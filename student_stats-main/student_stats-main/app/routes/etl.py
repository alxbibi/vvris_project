from datetime import datetime
from pathlib import Path

from fastapi import APIRouter, UploadFile, Request, Form
from fastapi.params import Depends
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.responses import RedirectResponse, HTMLResponse

from app.database import BASE_DIR, get_db
from app.dependencies import require_role
from app.etl import list_sources, run_etl, resolve_source
from app.models.etl_run import EtlRun
from app.models.users import Users
from app.templates import templates

router = APIRouter()

DATA_DIR = BASE_DIR / "app" / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
SAMPLE_CSV = DATA_DIR / "sample" /"scores_upload.csv"

@router.get("/etl", response_class=HTMLResponse)
def etl_page(
        request: Request,
        db: Session = Depends(get_db),
        user: Users = Depends(require_role("admin")),
        msg: str | None = None,
        error: str | None = None,
        run_id: int | None = None,
):
    runs = db.scalars(select(EtlRun).order_by(EtlRun.id.desc()).limit(20)).all()
    return templates.TemplateResponse(
        request=request,
        name="etl.html",
        context={
            "runs": runs,
            "msg": msg,
            "error": error,
            "last_run_id": run_id,
            "user": user,
            "sources": list_sources(),
        }
    )

@router.post("/etl/upload", response_class=RedirectResponse)
def upload_file(file: UploadFile, user: Users = Depends(require_role("admin"))):
    if not file.filename:
        return RedirectResponse("/etl?error=nofile", status_code=302)
    if not file.filename.lower().endswith(".csv"):
        return RedirectResponse("/etl?error=notcsv", status_code=302)

    safe_name = Path(file.filename).name
    payload = file.file.read()
    if len(payload) > 2* 1024 * 1024:
        return RedirectResponse("/etl?error=big", status_code=302)

    stamp = datetime.now().strftime("Y%m%d-%H%M%S")
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    (UPLOAD_DIR / f"{stamp}_{safe_name}.csv").write_bytes(payload)
    return RedirectResponse("/etl?msg=uploaded", status_code=302)

@router.post("/etl/run", response_class=RedirectResponse)
def etl_run(
    db: Session = Depends(get_db),
    user: Users = Depends(require_role("admin")),
    source: str = Form("sample")
):
    run = run_etl(db, resolve_source(source), user.id)
    return RedirectResponse(f"/etl?msg={run.status}&run_id={run.id}", status_code=302)



