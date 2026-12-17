from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.agenda import local_date
from main import ORIGIN, app
from tests.conftest import PASSWORD, enter, register


def day(offset=1):
    return (local_date() + timedelta(days=offset)).isoformat()


def reservation(client, start="10:00", offset=1, ids=(1, 2)):
    return client.post("/api/bookings", json=dict(day=day(offset), start=start, service_ids=ids))


def status(client, booking_id, target):
    return client.patch(f"/api/bookings/{booking_id}/status", json={"status": target})


def test_auth_and_permissions(clients):
    client, admin = clients
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/bookings").status_code == 401
    assert client.post("/api/auth/register", json={"password": "tiny"}).status_code == 422
    assert client.post("/api/auth/login", json=dict(email="fake@example.com", password=PASSWORD)).status_code == 401
    enter(client)
    assert register(client, "CLIENTE@example.com").status_code == 409
    assert client.get("/api/admin/dashboard").status_code == 403
    assert client.post("/servicos", json={"nome": "Teste", "preco": "5.00", "duracao": 5}).status_code == 403
    response = client.put("/api/auth/me", json=dict(name="Outro Nome", email="novo@example.com",
                                                     phone="+5511000000000"))
    assert response.json()["name"] == "Outro Nome"
    assert client.put("/api/auth/password", json={"current": PASSWORD, "password": PASSWORD + " nova"}).status_code == 204
    assert client.get("/api/auth/me").status_code == 401
    response = client.post("/api/auth/login", json=dict(email="novo@example.com", password=PASSWORD + " nova"))
    assert response.status_code == 200 and "HttpOnly" in response.headers["set-cookie"]
    assert client.post("/api/auth/logout").status_code == 204
    assert admin.get("/api/admin/dashboard").status_code == 200


def test_login_limit_persists_after_unsuccessful_response(clients):
    client, _ = clients
    body = dict(email="limite@example.com", password=PASSWORD)
    for _ in range(8):
        assert client.post("/api/auth/login", json=body).status_code == 401
    assert client.post("/api/auth/login", json=body).status_code == 429


def test_registration_limit_per_address(clients):
    client, _ = clients
    for index in range(10):
        assert register(client, f"cadastro{index}@example.com").status_code == 201
    assert register(client, "cadastro-extra@example.com").status_code == 429


def test_booking_and_notifications(clients):
    client, admin = clients
    enter(client)
    assert client.get("/servicos/1").status_code == 200
    assert client.get("/servicos/999").status_code == 404
    assert len(client.get("/servicos").json()) == 4
    options = client.post(f"/api/availability/{day()}", json={"service_ids": [1, 2]}).json()
    assert options["total"] == "30.00" and options["duration"] == 45
    assert "20:15" in options["slots"] and "20:20" not in options["slots"]
    response = reservation(client)
    assert response.status_code == 201
    booking = response.json()
    key = booking["id"]
    assert (booking["status"], booking["total"], booking["duration"]) == ("pendente", "30.00", 45)
    assert reservation(client, "10:15").status_code == 409
    alert = admin.get("/api/notifications").json()[0]
    assert alert["booking_id"] == key and not alert["read"]
    assert client.patch(f"/api/notifications/{alert['id']}").status_code == 404
    assert admin.patch(f"/api/notifications/{alert['id']}").status_code == 204
    # Lida deixa de ser listada (para o cliente e para o barbeiro), mas não é apagada.
    assert alert["id"] not in [row["id"] for row in admin.get("/api/notifications").json()]
    assert status(client, key, "confirmado").status_code == 403
    assert status(admin, key, "confirmado").status_code == 200
    assert reservation(client, "10:15").status_code == 409
    assert reservation(client, "10:45").status_code == 201
    assert client.get(f"/api/bookings/{key}").json()["status"] == "confirmado"
    assert "aprovado" in client.get("/api/notifications").json()[0]["message"]
    with TestClient(app, headers={"Origin": ORIGIN}) as other:
        enter(other, "outro@example.com")
        assert other.get(f"/api/bookings/{key}").status_code == 404
        assert status(other, key, "cancelado").status_code == 404
    assert status(client, key, "cancelado").status_code == 200
    assert reservation(client).status_code == 201


@pytest.mark.parametrize("start,offset,expected", [
    ("10:00", -1, 422), ("10:00", 15, 422), ("08:55", 1, 409),
    ("20:20", 1, 409), ("10:03", 1, 422),
])
def test_booking_window(clients, start, offset, expected):
    client, _ = clients
    enter(client)
    assert reservation(client, start, offset).status_code == expected


def test_services_and_snapshots(clients):
    client, admin = clients
    enter(client)
    original = reservation(client).json()
    item = {"nome": "Teste", "preco": "12.50", "duracao": 7}
    assert admin.post("/servicos", json=item).status_code == 201
    for changes in ({"preco": "-1"}, {"duracao": 0}):
        assert admin.post("/api/admin/services", json={**item, **changes}).status_code == 422
    assert admin.put("/api/admin/services/1", json={**item, "ativo": False}).status_code == 200
    assert reservation(client, "13:00").status_code == 422
    existing = client.get(f"/api/bookings/{original['id']}").json()
    assert existing["items"] == original["items"]
    assert existing["total"] == "30.00" and existing["duration"] == 45


def block(admin, start, end):
    return admin.post("/api/admin/blocks", json={
        "start": dict(day=day(), start=start), "end": dict(day=day(), start=end), "reason": "Teste"
    })


def test_blocks_and_availability_conflicts(clients):
    client, admin = clients
    enter(client)
    key = reservation(client).json()["id"]
    assert status(admin, key, "confirmado").status_code == 200
    assert block(admin, "10:30", "11:00").status_code == 409
    week = (local_date() + timedelta(days=1)).weekday()
    assert admin.put(f"/api/admin/hours/{week}", json=dict(opens="09:00", closes="21:00",
                                                          active=False)).status_code == 409
    response = block(admin, "11:00", "12:00")
    assert response.status_code == 201
    assert reservation(client, "11:30").status_code == 409
    assert admin.delete(f"/api/admin/blocks/{response.json()['id']}").status_code == 204
    assert reservation(client, "11:30").status_code == 201


@pytest.mark.parametrize("decision", ["confirmado", "recusado"])
def test_reschedule(clients, decision):
    client, admin = clients
    enter(client)
    original = reservation(client).json()["id"]
    assert status(admin, original, "confirmado").status_code == 200
    endpoint = f"/api/bookings/{original}/reschedule"
    move = client.post(endpoint, json=dict(day=day(), start="11:00"))
    assert move.status_code == 201
    alternative = move.json()["id"]
    assert client.post(endpoint, json=dict(day=day(), start="12:00")).status_code == 409
    assert reservation(client).status_code == 409
    assert reservation(client, "11:00").status_code == 409
    assert status(admin, alternative, decision).status_code == 200
    assert reservation(client, "10:00" if decision == "confirmado" else "11:00").status_code == 201
    assert reservation(client, "11:00" if decision == "confirmado" else "10:00").status_code == 409


def test_manual_and_gap(clients):
    client, admin = clients
    enter(client)
    me = client.get("/api/auth/me").json()["id"]
    response = admin.post("/api/admin/bookings", json=dict(day=day(), start="10:01",
                                                           service_ids=[4], customer_id=me))
    assert response.status_code == 201 and response.json()["status"] == "confirmado"
    shop = admin.get("/api/shop").json()
    settings = {key: shop[key] for key in ("name", "contact", "instagram", "whatsapp", "logo", "step")}
    assert admin.put("/api/admin/shop", json={**settings, "gap": 5}).status_code == 200
    assert reservation(client, "10:10").status_code == 409
    assert reservation(client, "10:15").status_code == 201
    assert admin.put("/api/admin/shop", json={**settings, "gap": 10}).status_code == 409


def test_simultaneous_overlapping_requests(clients):
    client, _ = clients
    enter(client)
    barrier = Barrier(2)

    def attempt(start):
        with TestClient(app, headers={"Origin": ORIGIN}, cookies=dict(client.cookies)) as copy:
            barrier.wait(timeout=10)
            return reservation(copy, start).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(attempt, ["10:00", "10:15"])) == [201, 409]
    assert len(client.get("/api/bookings").json()) == 1


def test_database_constraint_guards_writes_outside_api(clients, db):
    client, _ = clients
    enter(client)
    key = reservation(client).json()["id"]
    with pytest.raises(IntegrityError) as error, db.begin() as connection:
        connection.execute(text("""
            INSERT INTO bookings (user_id, starts, ends, occupied_until, status)
            SELECT user_id, starts, ends, occupied_until, 'confirmado' FROM bookings WHERE id=:id
        """), {"id": key})
    assert error.value.orig.sqlstate == "23P01"



def test_same_day_admin_and_cleanup_after_completion(clients, monkeypatch):
    from datetime import datetime, time

    from app import agenda

    client, admin = clients
    enter(client)
    me = client.get("/api/auth/me").json()["id"]
    today = local_date()
    clock = [datetime.combine(today, time(9), agenda.LOCAL)]
    monkeypatch.setattr(agenda, "now", lambda: clock[0])
    shop = admin.get("/api/shop").json()
    settings = {key: shop[key] for key in ("name", "contact", "instagram", "whatsapp", "logo", "step")}
    assert admin.put("/api/admin/shop", json={**settings, "gap": 5}).status_code == 200
    manual = dict(day=today.isoformat(), start="10:00", service_ids=[4], customer_id=me)
    booking = admin.post("/api/admin/bookings", json=manual)
    assert booking.status_code == 201
    assert status(admin, booking.json()["id"], "concluido").status_code == 409
    clock[0] = datetime.combine(today, time(10, 8), agenda.LOCAL)
    assert status(admin, booking.json()["id"], "concluido").status_code == 200
    assert admin.post("/api/admin/bookings", json={**manual, "start": "10:10"}).status_code == 409
    assert admin.post("/api/admin/bookings", json={**manual, "start": "10:12"}).status_code == 201


def test_same_day_customer_needs_two_hours_notice(clients, monkeypatch):
    from datetime import datetime, time

    from app import agenda

    client, admin = clients
    enter(client)
    today = local_date()
    monkeypatch.setattr(agenda, "now", lambda: datetime.combine(today, time(10), agenda.LOCAL))
    slots = client.post(f"/api/availability/{today.isoformat()}", json={"service_ids": [4]}).json()["slots"]
    assert slots[0] == "12:00" and "11:55" not in slots
    request = dict(day=today.isoformat(), service_ids=[4])
    assert client.post("/api/bookings", json={**request, "start": "11:55"}).status_code == 409
    assert client.post("/api/bookings", json={**request, "start": "12:00"}).status_code == 201
    me = client.get("/api/auth/me").json()["id"]
    manual = dict(day=today.isoformat(), start="10:30", service_ids=[4], customer_id=me)
    assert admin.post("/api/admin/bookings", json=manual).status_code == 201


def test_refusal_releases_slot(clients):
    client, admin = clients
    enter(client)
    key = reservation(client).json()["id"]
    assert status(admin, key, "recusado").status_code == 200
    assert status(admin, key, "confirmado").status_code == 409
    assert reservation(client).status_code == 201
    assert "recusado" in client.get("/api/notifications").json()[0]["message"]


@pytest.fixture
def outbox(monkeypatch):
    """Captura os links de redefinição em vez de enviá-los (fronteira externa: e-mail)."""
    sent = []
    monkeypatch.setattr("app.mailer.send_password_reset", lambda email, token: sent.append((email, token)))
    return sent


def forgot(client, email="cliente@example.com"):
    return client.post("/api/auth/forgot", json={"email": email})


def reset(client, token, password=PASSWORD + " nova"):
    return client.post("/api/auth/reset", json={"token": token, "password": password})


def test_password_reset_changes_password_and_ends_sessions(clients, outbox):
    client, _ = clients
    enter(client)
    assert forgot(client, "CLIENTE@example.com").status_code == 202
    [(email, token)] = outbox
    assert email == "cliente@example.com"
    assert reset(client, token).status_code == 204
    assert client.get("/api/auth/me").status_code == 401
    assert client.post("/api/auth/login", json=dict(email=email, password=PASSWORD)).status_code == 401
    assert client.post("/api/auth/login", json=dict(email=email, password=PASSWORD + " nova")).status_code == 200


def test_password_reset_token_is_single_use(clients, outbox):
    client, _ = clients
    enter(client)
    forgot(client)
    [(_, token)] = outbox
    assert reset(client, token).status_code == 204
    assert reset(client, token, PASSWORD + " outra").status_code == 400


def test_password_reset_does_not_reveal_unknown_email(clients, outbox):
    client, _ = clients
    enter(client)
    known, unknown = forgot(client), forgot(client, "ninguem@example.com")
    assert known.status_code == unknown.status_code == 202
    assert known.json() == unknown.json()
    assert [email for email, _ in outbox] == ["cliente@example.com"]


def test_new_password_reset_request_invalidates_previous_link(clients, outbox):
    client, _ = clients
    enter(client)
    forgot(client)
    forgot(client)
    (_, first), (_, second) = outbox
    assert reset(client, first).status_code == 400
    assert reset(client, second).status_code == 204


def test_expired_password_reset_link_is_rejected(clients, outbox, db):
    client, _ = clients
    enter(client)
    forgot(client)
    [(_, token)] = outbox
    with db.begin() as connection:
        connection.execute(text("UPDATE password_resets SET expires = now() - interval '1 second'"))
    assert reset(client, token).status_code == 400


def test_password_reset_requests_are_limited_per_email(clients, outbox):
    client, _ = clients
    for _ in range(3):
        assert forgot(client, "alvo@example.com").status_code == 202
    assert forgot(client, "alvo@example.com").status_code == 429


def test_password_reset_send_failure_does_not_reveal_account(clients, monkeypatch):
    client, _ = clients
    enter(client)

    def broken(email, token):
        raise OSError("Resend fora do ar")

    monkeypatch.setattr("app.mailer.send_password_reset", broken)
    known, unknown = forgot(client), forgot(client, "ninguem@example.com")
    assert known.status_code == unknown.status_code == 202
    assert known.json() == unknown.json()


def test_password_reset_unavailable_in_production_without_provider(clients, monkeypatch):
    client, _ = clients
    enter(client)
    monkeypatch.delenv("RESEND_API_KEY", raising=False)
    monkeypatch.setenv("APP_ENV", "production")
    known, unknown = forgot(client), forgot(client, "ninguem@example.com")
    assert known.status_code == unknown.status_code == 503
    assert known.json() == unknown.json()
