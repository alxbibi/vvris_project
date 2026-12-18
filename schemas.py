from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator


class RegisterIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    email: EmailStr
    full_name: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=6, max_length=128)
    password_confirm: str

    @model_validator(mode="after")
    def check_passwords_match(self):
        if self.password != self.password_confirm:
            raise ValueError("Пароли не совпадают")
        return self


class RoomIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    room_number: str = Field(min_length=1, max_length=20)
    floor: int = Field(ge=1, le=100)
    capacity: int = Field(ge=1, le=20)
    status: Literal["available", "occupied", "repair"] = "available"


class RoomCsvRow(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    room_number: str = Field(min_length=1, max_length=20)
    floor: int = Field(ge=1, le=100)
    capacity: int = Field(ge=1, le=20)
    status: Literal["available", "occupied", "repair"]


class ResidentIn(BaseModel):
    user_id: int
    room_id: int
    faculty: str = Field(min_length=1, max_length=100)
    course: int = Field(ge=1, le=6)
    check_in_date: date


class RepairRequestIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    room_id: int
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1, max_length=2000)


class RequestStatusIn(BaseModel):
    status: Literal["new", "in_progress", "done"]


def format_validation_errors(exc) -> list[str]:
    messages = []
    for error in exc.errors():
        message = error.get("msg", "Ошибка валидации").replace("Value error, ", "")
        loc = error.get("loc", ())
        if loc:
            field = ".".join(str(part) for part in loc)
            messages.append(f"{field}: {message}")
        else:
            messages.append(message)
    return messages
