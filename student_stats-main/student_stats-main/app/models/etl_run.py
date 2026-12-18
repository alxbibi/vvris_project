from datetime import datetime
from typing import Optional

from sqlalchemy import String, Text, ForeignKey
from sqlalchemy.orm import mapped_column, Mapped, relationship

from app.database import Base
from app.models.users import Users


class EtlRun(Base):
    __tablename__ = "etl_run"
    id: Mapped[int] = mapped_column(primary_key=True)
    mode: Mapped[str] = mapped_column(String(10))
    source_filename: Mapped[str] = mapped_column(String(200))
    started_at: Mapped[datetime] = mapped_column(default=datetime.now)
    finished_at: Mapped[Optional[datetime]] = mapped_column(default=None)
    status: Mapped[str] = mapped_column(default="running")
    rows_extracted: Mapped[int] = mapped_column(default=0)
    rows_rejected: Mapped[int] = mapped_column(default=0)

    error: Mapped[Optional[str]] = mapped_column(Text, default=None)
    started_by_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"))
    started_by: Mapped[Optional[Users]] = relationship()
