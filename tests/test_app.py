import pytest
from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from database import Base
from dependencies import get_current_user, require_commandant, require_user
from exceptions import NotAuthenticatedError, PermissionDeniedError
from models import Sessions, Users
from schemas import RegisterIn, RoomIn
from security import generate_session_token, hash_password, verify_password


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine)()
    yield session
    session.close()
    Base.metadata.drop_all(engine)


class FakeRequest:
    def __init__(self, token=None):
        self.cookies = {"session_token": token} if token else {}


def test_hash_and_verify_password():
    hashed = hash_password("secret123")
    assert hashed != "secret123"
    assert verify_password("secret123", hashed) is True
    assert verify_password("wrong-password", hashed) is False


def test_password_hash_is_salted():
    assert hash_password("same") != hash_password("same")


def test_verify_password_rejects_malformed_hash():
    assert verify_password("secret123", "not-a-valid-hash") is False


def test_generate_session_token_is_unique():
    first = generate_session_token()
    second = generate_session_token()
    assert len(first) > 30
    assert first != second


def test_register_rejects_password_mismatch():
    with pytest.raises(ValidationError):
        RegisterIn(
            email="student@dorm.ru",
            full_name="Иван",
            password="secret123",
            password_confirm="different",
        )


def test_room_in_rejects_zero_floor():
    with pytest.raises(ValidationError):
        RoomIn(room_number="101", floor=0, capacity=2, status="available")


def test_require_user_rejects_anonymous_and_returns_user():
    with pytest.raises(NotAuthenticatedError):
        require_user(user=None)

    user = Users(email="a@dorm.ru", full_name="A", password_hash="x", role="student")
    assert require_user(user=user) is user


def test_require_commandant_checks_role():
    student = Users(email="s@dorm.ru", full_name="S", password_hash="x", role="student")
    with pytest.raises(PermissionDeniedError):
        require_commandant(user=student)

    commandant = Users(email="c@dorm.ru", full_name="C", password_hash="x", role="commandant")
    assert require_commandant(user=commandant) is commandant


def test_get_current_user_returns_user_by_token(db):
    user = Users(email="u@dorm.ru", full_name="U", password_hash="x", role="student")
    db.add(user)
    db.commit()

    db.add(Sessions(token="token-123", user_id=user.id))
    db.commit()

    current = get_current_user(FakeRequest("token-123"), db=db)
    assert current is not None
    assert current.email == "u@dorm.ru"


def test_get_current_user_returns_none_without_cookie(db):
    assert get_current_user(FakeRequest(), db=db) is None
