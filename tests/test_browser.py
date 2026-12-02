import os
import socket
from threading import Thread
from time import monotonic, sleep

import pytest
import uvicorn

from app.agenda import local_date
from main import app
from tests.conftest import PASSWORD


@pytest.fixture
def browser_site(db, monkeypatch):
    import main

    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        port = listener.getsockname()[1]
        origin = f"http://127.0.0.1:{port}"
        monkeypatch.setattr(main, "ORIGIN", origin)
        server = uvicorn.Server(uvicorn.Config(app, log_level="warning", lifespan="off"))
        thread = Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
        thread.start()
        try:
            deadline = monotonic() + 10
            while not server.started and thread.is_alive() and monotonic() < deadline:
                sleep(.05)
            assert server.started
            yield origin
        finally:
            server.should_exit = True
            thread.join(timeout=10)


@pytest.mark.skipif(os.getenv("RUN_BROWSER_TEST") != "1", reason="Teste de navegador opcional.")
def test_mobile_booking_and_approval(request):
    from datetime import timedelta

    from playwright.sync_api import expect, sync_playwright

    origin = request.getfixturevalue("browser_site")
    with sync_playwright() as playwright:
        options = {"executable_path": os.environ["BROWSER_EXECUTABLE"]} if os.getenv("BROWSER_EXECUTABLE") else {}
        with playwright.chromium.launch(**options) as browser:
            client = browser.new_page(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
            admin = browser.new_page()
            errors = []
            client.on("pageerror", lambda error: errors.append(str(error)))
            admin.on("pageerror", lambda error: errors.append(str(error)))
            client.goto(origin)
            expect(client.get_by_role("heading", name="Pomponios Barber")).to_be_visible()
            client.get_by_role("link", name="Agendar horário").click()
            client.get_by_label("Nome completo").fill("Cliente Navegador")
            client.get_by_label("WhatsApp com código de país").fill("+5511000000003")
            client.get_by_label("E-mail", exact=True).last.fill("browser@example.com")
            client.get_by_label("Senha (mínimo de 12 caracteres)", exact=True).fill(PASSWORD)
            client.get_by_role("button", name="Criar conta").click()
            expect(client.get_by_text("Conta criada.")).to_be_visible()
            client.get_by_label("Senha", exact=True).fill(PASSWORD)
            client.get_by_role("button", name="Entrar", exact=True).click()
            client.get_by_label("Corte de cabelo", exact=False).check()
            client.get_by_label("Sobrancelha", exact=False).check()
            client.get_by_label("Data", exact=True).fill((local_date() + timedelta(days=1)).isoformat())
            client.get_by_role("button", name="Ver horários disponíveis").click()
            client.get_by_role("button", name="10:00", exact=True).click()
            expect(client.get_by_text("Corte de cabelo, Sobrancelha", exact=False)).to_be_visible()
            client.get_by_role("button", name="Enviar solicitação").click()
            expect(client.get_by_text("Solicitação enviada.", exact=False)).to_be_visible()
            expect(client.get_by_role("heading", name="#1 · Pendente")).to_be_visible()
            assert client.evaluate("document.documentElement.scrollWidth <= window.innerWidth")

            admin.goto(origin + "/painel")
            admin.get_by_label("E-mail", exact=True).fill("barbeiro@example.com")
            admin.get_by_label("Senha", exact=True).fill(PASSWORD)
            admin.get_by_role("button", name="Entrar", exact=True).click()
            admin.get_by_text("Solicitações pendentes", exact=True).click()
            admin.once("dialog", lambda dialog: dialog.accept())
            admin.get_by_role("button", name="Aprovar", exact=True).click()
            expect(admin.get_by_text("Agendamento atualizado.")).to_be_visible()

            client.reload()
            expect(client.get_by_role("heading", name="#1 · Confirmado")).to_be_visible()
            client.get_by_text("Notificações (1 não lidas)", exact=True).click()
            client.get_by_role("link", name="Ver agendamento #1").click()
            expect(client.get_by_role("heading", name="Detalhes do agendamento")).to_be_visible()
            assert not errors
