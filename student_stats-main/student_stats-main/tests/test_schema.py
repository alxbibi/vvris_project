import pytest
from fastapi.exceptions import ValidationException
from pydantic import ValidationError

from app.schemas import StudentsIn


def test_students_crete_strips_name(student_payload):
    student_payload["name"] = "   Ваня    "

    student = StudentsIn(**student_payload)

    assert student.name == "Ваня"
    assert student.ma_score == 100


@pytest.mark.parametrize(
    "field, value",
    [
        ("ma_score", -1),
        ("ma_score", 101,),
        ("ma_score", 1000000,),
        ("inf_score", -1),
        ("inf_score", 101,),
        ("inf_score", 1000000,),
        ("history_score", -1),
        ("history_score", 101,),
        ("history_score", 1000000,),
    ]
)
def test_students_create_rejects_invalid_scores(field, value, student_payload):
    student_payload[field] = value

    with pytest.raises(ValidationError) as exc_info:
        StudentsIn(**student_payload)

    assert exc_info.value.errors()[0]["loc"] == (field,)