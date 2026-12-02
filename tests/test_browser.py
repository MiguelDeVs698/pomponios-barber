import os
from pathlib import Path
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
            admin = browser.new_page(viewport={"width": 1366, "height": 844})
            errors = []
            client.on("pageerror", lambda error: errors.append(str(error)))
            admin.on("pageerror", lambda error: errors.append(str(error)))

            def console_error(message):
                expected_auth = "/api/auth/me" in message.location.get("url", "") and "401" in message.text
                if message.type == "error" and not expected_auth:
                    errors.append(message.text)

            client.on("console", console_error)
            admin.on("console", console_error)
            client.goto(origin)
            expect(client.get_by_role("heading", name="Estilo em cada detalhe.")).to_be_visible()
            for width in (360, 390, 430, 768, 1366, 1920):
                client.set_viewport_size({"width": width, "height": 844})
                assert client.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
            snapshot = os.getenv("BROWSER_SCREENSHOTS")
            if snapshot:
                Path(snapshot).mkdir(parents=True, exist_ok=True)

            def capture(page, name, full_page=False):
                if snapshot:
                    page.screenshot(path=Path(snapshot) / (name + ".png"), full_page=full_page)

            for image in client.locator(".public-home img").all():
                image.scroll_into_view_if_needed()
                expect(image).to_be_visible()
                image.evaluate("img => img.decode()")
            for video in client.locator("video").all():
                assert video.get_attribute("preload") == "none"
                assert video.get_attribute("controls") is not None
                assert client.request.get(origin + video.get_attribute("poster")).ok
                assert video.evaluate("""video => new Promise((resolve, reject) => {
                    video.onloadeddata = () => resolve(video.videoHeight > video.videoWidth);
                    video.onerror = reject;
                    video.preload = "auto";
                    video.load();
                })""")
            client.evaluate("scrollTo(0, 0)")
            capture(client, "site-desktop", full_page=True)
            client.set_viewport_size({"width": 390, "height": 844})
            capture(client, "site-mobile", full_page=True)
            menu = client.get_by_role("button", name="Menu")
            menu.click()
            expect(client.get_by_role("navigation", name="Navegação principal")).to_be_visible()
            menu.press("Enter")
            expect(client.get_by_role("navigation", name="Navegação principal")).to_be_hidden()
            client.locator(".hero").get_by_role("link", name="Agendar meu horário").click()
            expect(client.get_by_role("heading", name="Criar conta")).to_be_visible()
            capture(client, "cadastro-mobile", full_page=True)
            client.get_by_label("Nome completo").fill("Cliente Navegador")
            client.get_by_label("WhatsApp com DDD").fill("(11) 90000-0003")
            client.get_by_label("E-mail", exact=True).last.fill("browser@example.com")
            client.get_by_label("Senha (mínimo de 12 caracteres)", exact=True).fill(PASSWORD)
            client.get_by_role("button", name="Criar conta").click()
            expect(client.get_by_text("Conta criada.")).to_be_visible()
            client.get_by_label("Senha", exact=True).fill(PASSWORD)
            client.get_by_role("button", name="Entrar", exact=True).click()
            client.get_by_label("Corte de cabelo", exact=False).check()
            client.get_by_label("Sobrancelha", exact=False).check()
            client.get_by_label("2. Escolha a data", exact=True).fill((local_date() + timedelta(days=1)).isoformat())
            client.get_by_role("button", name="Ver horários disponíveis").click()
            client.get_by_role("button", name="10:00", exact=True).click()
            expect(client.get_by_text("Corte de cabelo, Sobrancelha", exact=False)).to_be_visible()
            expect(client.get_by_text("O barbeiro precisa aprovar sua solicitação.")).to_be_visible()
            capture(client, "agendamento-mobile")
            client.get_by_role("button", name="Enviar solicitação").click()
            expect(client.get_by_text("Solicitação enviada.", exact=False)).to_be_visible()
            expect(client.get_by_role("heading", name="#1 · Pendente")).to_be_visible()
            assert client.evaluate("document.documentElement.scrollWidth <= window.innerWidth")

            admin.goto(origin + "/painel")
            admin.get_by_label("E-mail", exact=True).fill("barbeiro@example.com")
            admin.get_by_label("Senha", exact=True).fill(PASSWORD)
            admin.get_by_role("button", name="Entrar", exact=True).click()
            expect(admin.get_by_role("heading", name="Visão geral")).to_be_visible()
            capture(admin, "painel-desktop")
            admin.set_viewport_size({"width": 390, "height": 844})
            capture(admin, "painel-mobile")
            assert admin.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
            admin.get_by_role("combobox", name="Seção do painel").select_option("agenda")
            admin.get_by_role("button", name="Consultar agenda").click()
            expect(admin.get_by_role("region", name="Resultados da agenda")).to_contain_text("Nenhum agendamento")
            admin.get_by_role("combobox", name="Seção do painel").select_option("pendentes")
            admin.once("dialog", lambda dialog: dialog.accept())
            admin.get_by_role("button", name="Aprovar", exact=True).click()
            expect(admin.get_by_text("Agendamento atualizado.")).to_be_visible()

            client.reload()
            expect(client.get_by_role("heading", name="#1 · Confirmado")).to_be_visible()
            capture(client, "conta-mobile")
            client.set_viewport_size({"width": 1366, "height": 844})
            capture(client, "conta-desktop")
            client.locator(".notifications summary").filter(has_text="Notificações (1 não lidas)").click()
            client.get_by_role("link", name="Ver agendamento #1").click()
            expect(client.get_by_role("heading", name="Detalhes do agendamento")).to_be_visible()
            assert not errors
