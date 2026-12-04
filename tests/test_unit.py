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

    monkeypatch.delenv("RESEND_API_KEY", raising=False)
    monkeypatch.delenv("MAIL_FROM", raising=False)
    monkeypatch.setenv("APP_ENV", "production")
    assert not mailer.available()
    monkeypatch.setenv("APP_ENV", "development")
    assert mailer.available()


def test_password_reset_mail_is_available_in_production_with_resend(monkeypatch):
    from app import mailer

    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("RESEND_API_KEY", "re_teste")
    monkeypatch.setenv("MAIL_FROM", "Pomponios Barber <nao-responda@barbearia.example>")
    assert mailer.available()


def test_password_reset_mail_is_sent_through_resend_api(monkeypatch):
    import json

    from app import mailer

    sent = []

    class Response:
        status = 200

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    monkeypatch.setenv("APP_ORIGIN", "https://barbearia.example")
    monkeypatch.setenv("RESEND_API_KEY", "re_teste")
    monkeypatch.setenv("MAIL_FROM", "Pomponios Barber <nao-responda@barbearia.example>")
    monkeypatch.setattr(mailer, "urlopen", lambda request, timeout: sent.append(request) or Response())
    mailer.send_password_reset("cliente@example.com", "abc")
    [request] = sent
    body = json.loads(request.data)
    assert request.full_url == "https://api.resend.com/emails" and request.get_method() == "POST"
    assert request.get_header("Authorization") == "Bearer re_teste"
    assert body["to"] == ["cliente@example.com"]
    assert body["from"] == "Pomponios Barber <nao-responda@barbearia.example>"
    assert "https://barbearia.example/conta#redefinir=abc" in body["text"]


def test_password_reset_mail_without_provider_does_not_call_resend(monkeypatch):
    from app import mailer

    monkeypatch.delenv("RESEND_API_KEY", raising=False)
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setattr(mailer, "urlopen", lambda *args, **kwargs: pytest.fail("não deveria chamar o Resend"))
    mailer.send_password_reset("cliente@example.com", "abc")


def request_from(host, **headers):
    from starlette.datastructures import Headers

    return SimpleNamespace(client=host and SimpleNamespace(host=host), headers=Headers(headers=headers))


def test_client_ip_ignores_forwarded_headers_by_default(monkeypatch):
    from app.auth import client_ip

    monkeypatch.delenv("CLIENT_IP_HEADER", raising=False)
    assert client_ip(request_from("10.0.0.1", **{"true-client-ip": "203.0.113.7"})) == "10.0.0.1"
    assert client_ip(request_from(None)) == "local"


def test_client_ip_uses_configured_header(monkeypatch):
    from app.auth import client_ip

    monkeypatch.setenv("CLIENT_IP_HEADER", "True-Client-IP")
    assert client_ip(request_from("10.0.0.1", **{"true-client-ip": "203.0.113.7"})) == "203.0.113.7"
    assert client_ip(request_from("10.0.0.1", **{"true-client-ip": "2001:db8::1"})) == "2001:db8::1"


@pytest.mark.parametrize("value", ["", "abc", "203.0.113.7, 198.51.100.2", "999.1.1.1"])
def test_client_ip_rejects_invalid_header_values(monkeypatch, value):
    from app.auth import client_ip

    monkeypatch.setenv("CLIENT_IP_HEADER", "True-Client-IP")
    assert client_ip(request_from("10.0.0.1", **{"true-client-ip": value})) == "10.0.0.1"


def test_client_ip_warns_when_configured_header_is_missing(monkeypatch, caplog):
    from app import auth

    monkeypatch.setenv("CLIENT_IP_HEADER", "True-Client-IP")
    monkeypatch.setattr(auth, "_warned_missing_header", False)
    with caplog.at_level("WARNING", logger="uvicorn.error"):
        auth.client_ip(request_from("10.0.0.1"))
        auth.client_ip(request_from("10.0.0.1"))
    warnings = [record for record in caplog.records if "True-Client-IP" in record.getMessage()]
    assert len(warnings) == 1  # avisa uma vez por processo, sem registrar IPs
    assert "10.0.0.1" not in warnings[0].getMessage()


@pytest.mark.parametrize("value", ["postgres://u:s@h:5432/b", "postgresql://u:s@h:5432/b",
                                   "postgresql+psycopg://u:s@h:5432/b"])
def test_database_url_accepts_render_format(value):
    from app.db import database_url

    assert database_url(value) == "postgresql+psycopg://u:s@h:5432/b"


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
