from typing import Optional

from sqlalchemy import String, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.users import Users


class Students(Base):
    __tablename__ = "students"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    inf_score: Mapped[int] = mapped_column(default=0)
    ma_score: Mapped[int] = mapped_column(default=0)
    history_score: Mapped[int] = mapped_column(default=0)

    updated_by_id: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"))
    updated_by: Mapped[Optional[Users]] = relationship()
