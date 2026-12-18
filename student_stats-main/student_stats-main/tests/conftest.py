import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient

from app.auth import get_current_user
from app.database import engine, Base, get_db
from app.models.users import Users


@pytest.fixture
def student_payload():
    return {"name": "Ваня", "ma_score": 100, "inf_score": 100, "history_score": 100}


@pytest.fixture
def app(monkeypatch):
    from app import seed

    monkeypatch.setattr(seed, 'init_db', lambda: None)
    from app.main import app as application

    return application


@pytest.fixture
def db_session(tmp_path):
    engine = create_engine(
        f"sqlite:////{tmp_path / 'test.db'}",
    )

    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)

    try:
        yield SessionLocal()
    finally:
        engine.dispose()


@pytest.fixture
def client(app, db_session):
    def override_get_db():
        return db_session

    pervious_overrides = app.dependency_overrides.copy()
    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(pervious_overrides)


@pytest.fixture
def admin_client(client, app):
    admin = Users(id=1, username='admin', password='12345', role='admin')
    app.dependency_overrides[get_current_user] = lambda: admin
    return client


