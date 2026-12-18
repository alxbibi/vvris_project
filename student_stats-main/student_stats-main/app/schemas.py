from pydantic import BaseModel, ConfigDict, Field


class StudentsIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=100)
    inf_score: int = Field(ge=0, le=100)
    ma_score: int = Field(ge=0, le=100)
    history_score: int = Field(ge=0, le=100)


class StudentsOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    inf_score: int
    ma_score: int
    history_score: int