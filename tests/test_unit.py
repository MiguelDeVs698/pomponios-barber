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
    agenda.check_day(today)
    agenda.check_day(today + timedelta(days=14))
    for day in (today - timedelta(days=1), today + timedelta(days=15)):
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


def test_admin_whatsapp_message_uses_booking_time():
    starts = agenda.local_datetime(date(2030, 1, 17), time(14, 30))
    row = SimpleNamespace(id=1, starts=starts, ends=starts + timedelta(minutes=40), status="confirmado",
                          previous_id=None, items=[], user=SimpleNamespace(name="Cliente", phone="+5583000000000"))
    expected = ("Seu horário já foi confirmado com sucesso por Pomponios barber!!\n"
                "17/01/2030 às 14:30\n"
                "Local 📍: Rua João Batista maia 107\n"
                "Obrigado 🙏 🤝☺️")
    assert agenda.booking_data(row, admin=True)["whatsapp"] == whatsapp_link("+5583000000000", expected)


@pytest.mark.parametrize("status", ["pendente", "recusado", "cancelado", "concluido", "ausente"])
def test_admin_whatsapp_only_for_confirmed(status):
    # A mensagem diz "já foi confirmado": o botão só aparece em agendamentos confirmados.
    starts = agenda.local_datetime(date(2030, 1, 17), time(14, 30))
    row = SimpleNamespace(id=1, starts=starts, ends=starts + timedelta(minutes=40), status=status,
                          previous_id=None, items=[], user=SimpleNamespace(name="Cliente", phone="+5583000000000"))
    data = agenda.booking_data(row, admin=True)
    assert data["whatsapp"] is None
    assert data["customer"]["phone"] == "+5583000000000"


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


PEM = "-----BEGIN CERTIFICATE-----\nABC\n-----END CERTIFICATE-----\n"


def test_database_ssl_is_off_without_certificate(monkeypatch):
    from app.db import ssl_args

    monkeypatch.delenv("DATABASE_CERT", raising=False)
    assert ssl_args() == {}


@pytest.mark.parametrize("value", [
    PEM,
    PEM.replace("\n", "\\n"),  # painéis que guardam a variável numa linha só
    __import__("base64").b64encode(PEM.encode()).decode(),
])
def test_database_certificate_from_environment_is_written_privately(monkeypatch, tmp_path, value):
    import os
    import stat

    from app import db

    monkeypatch.setenv("DATABASE_CERT", value)
    monkeypatch.delenv("DATABASE_SSLMODE", raising=False)
    monkeypatch.setattr(db, "CERT_PATH", tmp_path / "db-cert.pem")
    args = db.ssl_args()
    path = tmp_path / "db-cert.pem"
    assert args == {"sslmode": "verify-ca", "sslcert": str(path), "sslkey": str(path), "sslrootcert": str(path)}
    assert path.read_text() == PEM
    if os.name != "nt":
        assert stat.S_IMODE(path.stat().st_mode) == 0o600  # a libpq recusa chave legível por outros


def test_database_certificate_rejects_garbage(monkeypatch, tmp_path):
    from app import db

    monkeypatch.setenv("DATABASE_CERT", "isto não é um certificado")
    monkeypatch.setattr(db, "CERT_PATH", tmp_path / "db-cert.pem")
    with pytest.raises(RuntimeError):
        db.ssl_args()


def test_start_runs_migrations_seed_then_server_on_platform_port(monkeypatch):
    import start

    calls = []
    monkeypatch.setenv("PORT", "80")
    monkeypatch.setattr(start.subprocess, "run", lambda args, check: calls.append(("run", args[1:])))
    monkeypatch.setattr(start.uvicorn, "run", lambda app, **options: calls.append(("server", app, options)))
    start.main()
    assert calls[0] == ("run", ["-m", "alembic", "upgrade", "head"])
    assert calls[1] == ("run", ["-m", "app.cli", "seed"])
    assert calls[2][:2] == ("server", "main:app")
    assert calls[2][2]["host"] == "0.0.0.0" and calls[2][2]["port"] == 80
    assert calls[2][2]["proxy_headers"] is False  # o IP do cliente vem só de CLIENT_IP_HEADER


def test_ip_diagnostic_logs_forwarding_headers_once(monkeypatch, caplog):
    from app import auth

    monkeypatch.setenv("DIAGNOSTICO_IP", "1")
    monkeypatch.setattr(auth, "_diagnosed", False)
    request = request_from("10.0.0.1", **{"x-forwarded-for": "203.0.113.7", "x-real-ip": "203.0.113.7"})
    with caplog.at_level("WARNING", logger="uvicorn.error"):
        auth.diagnose_ip(request)
        auth.diagnose_ip(request)
    messages = [record.getMessage() for record in caplog.records if "DIAGNOSTICO_IP" in record.getMessage()]
    assert len(messages) == 1
    assert "x-forwarded-for" in messages[0] and "x-real-ip" in messages[0] and "10.0.0.1" in messages[0]


def test_ip_diagnostic_is_silent_when_off(monkeypatch, caplog):
    from app import auth

    monkeypatch.delenv("DIAGNOSTICO_IP", raising=False)
    monkeypatch.setattr(auth, "_diagnosed", False)
    with caplog.at_level("WARNING", logger="uvicorn.error"):
        auth.diagnose_ip(request_from("10.0.0.1", **{"x-forwarded-for": "203.0.113.7"}))
    assert not [record for record in caplog.records if "DIAGNOSTICO_IP" in record.getMessage()]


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


@pytest.mark.parametrize("schema, extra", [
    ("Password", {"current": "antiga"}),
    ("NewPassword", {"token": "a" * 43}),
])
def test_new_password_minimum_is_8_characters(schema, extra):
    from pydantic import ValidationError

    from app import schemas

    model = getattr(schemas, schema)
    assert model(password="12345678", **extra).password == "12345678"
    with pytest.raises(ValidationError):
        model(password="1234567", **extra)


def test_account_password_minimum_is_8_characters():
    from pydantic import ValidationError

    from app.schemas import Account

    data = {"name": "Cliente Teste", "email": "c@example.com", "phone": "+5583999999999"}
    assert Account(password="12345678", **data).password == "12345678"
    with pytest.raises(ValidationError):
        Account(password="1234567", **data)


def test_assets_are_revalidated_so_updates_show_up():
    from fastapi.testclient import TestClient

    from main import app

    client = TestClient(app)
    first = client.get("/assets/public.js")
    assert first.status_code == 200
    assert first.headers["Cache-Control"] == "no-cache"  # guarda a cópia, mas confere antes de usar
    again = client.get("/assets/public.js", headers={"If-None-Match": first.headers["ETag"]})
    assert again.status_code == 304  # sem mudança: resposta vazia, barata


# O proxy da Square Cloud troca o Cache-Control dos arquivos por 31 dias e guarda à parte a cópia
# pedida com "Origin" (todo import de módulo). Só um endereço novo por versão faz a atualização chegar.
@pytest.mark.parametrize("page", ["/", "/conta", "/painel"])
def test_pages_load_scripts_and_styles_from_a_versioned_address(page):
    from fastapi.testclient import TestClient

    from main import ASSET_VERSION, app

    client = TestClient(app)
    html = client.get(page).text
    assert f'src="/assets/{ASSET_VERSION}/site.js"' in html
    assert f'href="/assets/{ASSET_VERSION}/site.css"' in html
    assert 'src="/assets/site.js"' not in html
    for name in ("site.js", "booking.js", "site.css"):  # os imports relativos do site.js seguem a versão
        versioned = client.get(f"/assets/{ASSET_VERSION}/{name}")
        assert versioned.status_code == 200
        assert versioned.content == client.get(f"/assets/{name}").content


def test_privacy_page_loads_styles_from_the_versioned_address():
    from fastapi.testclient import TestClient

    from main import ASSET_VERSION, app

    html = TestClient(app).get("/privacidade").text
    assert f'href="/assets/{ASSET_VERSION}/site.css"' in html


def test_asset_version_changes_when_any_file_changes(tmp_path):
    from main import asset_version

    (tmp_path / "images").mkdir()
    (tmp_path / "site.js").write_text("console.log(1)")
    (tmp_path / "images" / "marca.webp").write_bytes(b"\x00\x01")
    first = asset_version(tmp_path)
    assert first == asset_version(tmp_path)  # mesmo conteúdo, mesma versão
    (tmp_path / "images" / "marca.webp").write_bytes(b"\x00\x02")
    assert asset_version(tmp_path) != first
