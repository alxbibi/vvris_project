import csv
from datetime import datetime
from pathlib import Path

import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import BASE_DIR
from app.models.etl_run import EtlRun
from app.models.students import Students

DATA_DIR = BASE_DIR / "app" / "data"
UPLOAD_DIR = DATA_DIR / "uploads"
SAMPLE_CSV = DATA_DIR / "sample" /"scores_upload.csv"


def extract_csv(path: Path):
    with path.open(encoding='utf-8') as f:
        return list(csv.DictReader(f))

def parse_score(v):
    s = str(v).strip() if v is not None else ""
    if not s.isdigit():
        return None
    if 0 <= int(s) <= 100:
        return int(s)
    return None

def transform_dataframe(raw: pd.DataFrame):
    df = raw.copy()

    df["name"] = df["name"].astype(str).str.strip().str.upper()
    for col in ["inf_score", "ma_score", "history_score"]:
        df[col] = pd.Series([parse_score(v) for v in df[col]])

    valid = df["name"].ne("")
    for col in ["inf_score", "ma_score", "history_score"]:
        valid &= df[col].notna()

    rejected = df[~valid]
    ok = df[valid]

    clean = ok.groupby("name", as_index=False)[["inf_score", "ma_score", "history_score"]].max()
    return clean, rejected

def load_students(db: Session, students: pd.DataFrame, user_id: int):
    existing = {n.strip().upper() for n in db.scalars(select(Students.name))}
    new = students[~students["name"].isin(existing)]

    db.add_all(
        [
            Students(
                name=row.name,
                inf_score=int(row.inf_score),
                ma_score=int(row.ma_score),
                history_score=int(row.history_score),
                updated_by_id=user_id,
            )
            for row in new.itertuples(index=False)
        ]
    )
    db.commit()
    return len(new)

def create_run(db: Session, mode: str, path: str, user_id: int):
    run = EtlRun(source_filename=path, started_by_id=user_id, mode=mode)
    db.add(run)
    db.commit()
    return run

def fail_run(db: Session, run: EtlRun, error: Exception):
    db.rollback()
    run.error = str(error)
    run.status = "failed"
    run.finished_at = datetime.now()
    db.commit()

def finish_run(
        db: Session,
        run: EtlRun,
        extracted: int,
        rejected: int
):
    run.finished_at = datetime.now()
    run.status = "finished"
    run.rows_extracted = extracted
    run.rows_rejected = rejected
    db.commit()

def run_etl(db: Session, path: Path, user_id: int):
    run = create_run(db, "etl", path.name, user_id)
    try:
        rows = extract_csv(path)
        clean, rejected = transform_dataframe(
            pd.DataFrame(
                rows,
                columns=["name", "inf_score", "ma_score", "history_score"]
            )
        )
        load_students(db, clean, user_id)
        finish_run(db, run, len(rows), len(rejected))
    except Exception as e:
        fail_run(db, run, e)
    return run


def list_sources():
    sources = ["sample"]
    if UPLOAD_DIR.exists():
        sources += sorted(p.name for p in UPLOAD_DIR.iterdir() if p.is_file())
    return sources

def resolve_source(name: str):
    if name:
        candidate = UPLOAD_DIR / Path(name).name
        if candidate.exists():
            return candidate
    return SAMPLE_CSV


