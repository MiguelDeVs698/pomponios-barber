from datetime import date, datetime, time, timedelta
from decimal import Decimal
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app import agenda
from app.notifications import whatsapp_link
from app.schemas import Account, BookingInput, ServiceInput, WeeklyHours
from main import app


def test_money_and_adjacent_intervals():
    items = [SimpleNamespace(price=Decimal("25.00"), duration=40),
             SimpleNamespace(price=Decimal("5.00"), duration=5)]
    assert agenda.totals(items) == {"total": "30.00", "duration": 45}
    day = date(2030, 1, 1)
    start = agenda.local_datetime(day, time(10))
    end = start + timedelta(minutes=40)
    assert not agenda.overlap(start, end, end, end + timedelta(minutes=7))
    assert agenda.overlap(start, end, end - timedelta(minutes=1), end)


def test_fortaleza_day_and_booking_window(monkeypatch):
    monkeypatch.setattr(agenda, "now", lambda: datetime.fromisoformat("2030-01-02T01:00:00+00:00"))
    today = date(2030, 1, 1)
    assert agenda.local_date() == today
    agenda.check_day(today, manual=True)
    agenda.check_day(today + timedelta(days=14))
    for day in (today, today + timedelta(days=15)):
        with pytest.raises(HTTPException):
            agenda.check_day(day)


@pytest.mark.parametrize("schema,data", [
    (Account, dict(name="Cliente Teste", email="inválido", phone="+5511000000000", password="longa o bastante")),
    (Account, dict(name="Cliente Teste", email="cliente@example.com", phone="+5511000000000",
                   password="longa o bastante", admin=True)),
    (ServiceInput, dict(nome="Corte", preco="1.005", duracao=40)),
    (ServiceInput, dict(nome="Corte", preco="-1.00", duracao=40)),
    (ServiceInput, dict(nome="Corte", preco="1.00", duracao=0)),
    (BookingInput, dict(day="2030-01-01", start="10:00", service_ids=[1, 1])),
    (BookingInput, dict(day="2030-01-01", start="10:00Z", service_ids=[1])),
    (WeeklyHours, dict(opens="21:00", closes="09:00", active=True)),
])
def test_invalid_schema(schema, data):
    with pytest.raises(ValidationError):
        schema.model_validate(data)


def test_whatsapp_link_encodes_message():
    assert whatsapp_link("+5511000000000", "Olá & tudo?") == (
        "https://wa.me/5511000000000?text=Ol%C3%A1%20%26%20tudo%3F"
    )
    assert whatsapp_link("") is None


def test_password_reset_link_uses_configured_origin_and_fragment(monkeypatch):
    from app import mailer

    monkeypatch.setenv("APP_ORIGIN", "https://barbearia.example/")
    # O token vai depois do "#": o navegador não envia essa parte ao servidor nem no Referer.
    assert mailer.reset_link("abc") == "https://barbearia.example/conta#redefinir=abc"


def test_password_reset_mail_is_unavailable_in_production_without_provider(monkeypatch):
    from app import mailer

    monkeypatch.setenv("APP_ENV", "production")
    assert not mailer.available()
    monkeypatch.setenv("APP_ENV", "development")
    assert mailer.available()


def test_public_shell_and_security():
    with TestClient(app) as client:
        for route in ("/", "/conta", "/painel", "/privacidade", "/assets/site.js", "/health/live"):
            response = client.get(route)
            assert response.status_code == 200
            assert "frame-ancestors 'none'" in response.headers["content-security-policy"]
            assert "camera=()" in response.headers["permissions-policy"]
            assert response.headers["cross-origin-opener-policy"] == "same-origin"
        assert client.post("/api/auth/login", headers={"Origin": "https://example.com"}).status_code == 403


@pytest.mark.parametrize("phone", ["(83) 90000-0000", "83900000000", "5583900000000", "+55 (83) 90000-0000"])
def test_profile_normalizes_brazilian_whatsapp(phone):
    account = Account(name="Cliente Teste", email="cliente@example.com", phone=phone,
                      password="longa o bastante")
    assert account.phone == "+5583900000000"


@pytest.mark.parametrize("phone", ["90000-0000", "83abc900000000", ""])
def test_profile_rejects_invalid_whatsapp(phone):
    with pytest.raises(ValidationError):
        Account(name="Cliente Teste", email="cliente@example.com", phone=phone,
                password="longa o bastante")
