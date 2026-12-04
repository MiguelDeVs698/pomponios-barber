import os
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session
from sqlalchemy.pool import NullPool

from app.auth import passwords
from app.cli import seed
from app.db import engine
from app.models import User
from main import ORIGIN, app

PASSWORD = "uma frase de teste longa"


@pytest.fixture(scope="session")
def postgres():
    value = os.getenv("TEST_DATABASE_URL")
    if not value:
        pytest.skip("Configure TEST_DATABASE_URL para rodar a integração PostgreSQL.")
    url = make_url(value)
    if url.drivername != "postgresql+psycopg":
        pytest.fail("O teste exige PostgreSQL com o driver psycopg.")
    base = create_engine(url, poolclass=NullPool)
    schema = "test_pomponios_" + uuid4().hex
    # Banco dedicado aos testes, com um esquema isolado por execução.
    with base.begin() as connection:
        connection.execute(text(f"CREATE SCHEMA {schema}"))
    test_url = url.update_query_dict({"options": f"-csearch_path={schema}"})
    try:
        with pytest.MonkeyPatch.context() as monkeypatch:
            monkeypatch.setenv("DATABASE_URL", test_url.render_as_string(hide_password=False))
            engine.cache_clear()
            command.upgrade(Config("alembic.ini"), "head")
            active_engine = engine()
            try:
                yield active_engine
            finally:
                active_engine.dispose()
                engine.cache_clear()
    finally:
        with base.begin() as connection:
            connection.execute(text(f"DROP SCHEMA {schema} CASCADE"))
        base.dispose()


@pytest.fixture
def db(postgres):
    with postgres.begin() as connection:
        connection.execute(text("TRUNCATE users, bookings, booking_items, booking_history, notifications, "
                                "login_sessions, login_limits, password_resets, settings, services, hours, blocks RESTART IDENTITY"))
    with Session(postgres) as session, session.begin():
        seed(session)
        seed(session)
        session.add(User(name="Barbeiro Teste", email="barbeiro@example.com", phone="+5511000000000",
                         password_hash=passwords.hash(PASSWORD), admin=True))
    return postgres


@pytest.fixture
def clients(db):
    with TestClient(app, headers={"Origin": ORIGIN}) as client, TestClient(
        app, headers={"Origin": ORIGIN}
    ) as admin:
        assert admin.post("/api/auth/login", json={"email": "barbeiro@example.com", "password": PASSWORD}).status_code == 200
        yield client, admin


def register(client, email="cliente@example.com"):
    return client.post("/api/auth/register", json=dict(name="Cliente Teste", email=email,
                       phone="+5511000000001", password=PASSWORD))


def enter(client, email="cliente@example.com"):
    assert register(client, email).status_code == 201
    assert client.post("/api/auth/login", json=dict(email=email, password=PASSWORD)).status_code == 200
