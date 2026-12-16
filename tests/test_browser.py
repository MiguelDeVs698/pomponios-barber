import os
import re
import socket
from pathlib import Path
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
            def check_widths(page):
                for width in (320, 360, 390, 430, 768, 1024, 1440, 1920):
                    page.set_viewport_size({"width": width, "height": 844})
                    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), width

            check_widths(client)
            snapshot = os.getenv("BROWSER_SCREENSHOTS")
            if snapshot:
                Path(snapshot).mkdir(parents=True, exist_ok=True)

            def capture(page, name, full_page=False):
                if snapshot:
                    page.screenshot(path=Path(snapshot) / (name + ".png"), full_page=full_page, animations="disabled")

            for image in client.locator(".public-home img").all():
                image.scroll_into_view_if_needed()
                expect(image).to_be_visible()
                image.evaluate("img => img.decode()")
            for video in client.locator("video").all():
                assert video.get_attribute("preload") == "none"
                assert video.get_attribute("controls") is not None
                assert video.get_attribute("muted") is not None
                # Sem áudio obrigatório: mesmo que alguém tente ligar o som, ele volta a ficar mudo.
                assert video.evaluate("""video => new Promise(resolve => {
                    video.addEventListener("volumechange", () => setTimeout(() => resolve(video.muted)), { once: true });
                    video.muted = false;
                })""")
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
            expect(client.get_by_role("heading", name="Bem-vindo")).to_be_visible()
            check_widths(client)
            capture(client, "login-desktop")
            client.set_viewport_size({"width": 390, "height": 844})
            capture(client, "login-mobile")
            client.get_by_role("button", name="Quero criar uma conta").click()
            expect(client.get_by_role("heading", name="Crie sua conta")).to_be_visible()
            capture(client, "cadastro-mobile", full_page=True)
            client.get_by_label("Nome completo").fill("Cliente Navegador")
            client.get_by_label("WhatsApp com DDD").fill("(11) 90000-0003")
            client.get_by_label("E-mail", exact=True).last.fill("browser@example.com")
            password = client.get_by_label("Senha", exact=True)
            password.fill(PASSWORD)
            expect(client.get_by_label("WhatsApp com DDD")).to_have_value("(11) 90000-0003")
            client.get_by_role("button", name="Mostrar senha").click()
            expect(password).to_have_attribute("type", "text")
            client.get_by_role("button", name="Ocultar senha").click()
            expect(password).to_have_attribute("type", "password")
            client.locator(".auth-card form").get_by_role("button", name="Criar conta").click()
            expect(client.get_by_text("Conta criada.")).to_be_visible()
            client.get_by_label("Senha", exact=True).fill(PASSWORD)
            client.locator(".auth-card form").get_by_role("button", name="Entrar", exact=True).click()
            client.get_by_label("Corte de cabelo", exact=False).check()
            client.get_by_label("Sobrancelha", exact=False).check()
            tomorrow = (local_date() + timedelta(days=1)).isoformat()
            client.get_by_label("2. Escolha a data", exact=True).fill(tomorrow)
            client.get_by_role("button", name="Ver horários disponíveis").click()
            client.get_by_role("button", name="10:00", exact=True).click()
            expect(client.get_by_text("Corte de cabelo, Sobrancelha", exact=False)).to_be_visible()
            expect(client.get_by_text("O barbeiro precisa aprovar sua solicitação.")).to_be_visible()
            capture(client, "agendamento-mobile", full_page=True)
            client.set_viewport_size({"width": 1440, "height": 844})
            capture(client, "agendamento-desktop", full_page=True)
            client.set_viewport_size({"width": 390, "height": 844})
            client.get_by_role("button", name="Enviar solicitação").click()
            expect(client.get_by_text("Solicitação enviada.", exact=False)).to_be_visible()
            expect(client.locator(".reservation .status")).to_have_text("Pendente")
            assert client.evaluate("document.documentElement.scrollWidth <= window.innerWidth")

            admin.goto(origin + "/painel")
            expect(admin.get_by_role("heading", name="Painel administrativo")).to_be_visible()
            capture(admin, "login-admin-desktop")
            admin.get_by_label("E-mail", exact=True).fill("barbeiro@example.com")
            admin.get_by_label("Senha", exact=True).fill(PASSWORD)
            admin.get_by_role("button", name="Acessar painel", exact=True).click()
            expect(admin.get_by_role("heading", name="Visão geral")).to_be_visible()
            check_widths(admin)
            admin.set_viewport_size({"width": 1440, "height": 844})
            capture(admin, "painel-desktop")
            admin.set_viewport_size({"width": 390, "height": 844})
            capture(admin, "painel-mobile")
            assert admin.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
            admin.get_by_role("combobox", name="Seção do painel").select_option("agenda")
            admin.get_by_role("button", name="Consultar agenda").click()
            expect(admin.get_by_role("region", name="Resultados da agenda")).to_contain_text("Nenhum agendamento")
            admin.get_by_role("combobox", name="Seção do painel").select_option("pendentes")
            # Pedido pendente: o barbeiro só aprova ou recusa; "Cancelar" é para horários já aprovados.
            expect(admin.get_by_role("button", name="Recusar", exact=True)).to_be_visible()
            expect(admin.get_by_role("button", name="Cancelar", exact=True)).to_have_count(0)
            approve = admin.get_by_role("button", name="Aprovar", exact=True)
            approve.click()
            dialog = admin.get_by_role("dialog")
            expect(dialog.get_by_role("button", name="Voltar")).to_be_focused()
            dialog.press("Escape")
            expect(dialog).to_be_hidden()
            expect(approve).to_be_focused()
            approve.click()
            dialog.get_by_role("button", name="Aprovar", exact=True).click()
            expect(admin.get_by_text("Agendamento atualizado.")).to_be_visible()

            client.reload()
            expect(client.locator(".reservation .status")).to_have_text("Confirmado")
            check_widths(client)
            client.set_viewport_size({"width": 390, "height": 844})
            capture(client, "conta-mobile")
            client.set_viewport_size({"width": 1366, "height": 844})
            capture(client, "conta-desktop")
            client.set_viewport_size({"width": 320, "height": 844})
            notification = client.locator(".notifications summary").filter(has_text="Notificações (1 não lidas)")
            notification.click()
            expect(client.locator(".notification-panel")).to_be_visible()
            capture(client, "notificacoes-mobile")
            bounds = client.locator(".notification-panel").bounding_box()
            assert bounds["x"] >= 0 and bounds["x"] + bounds["width"] <= 320
            client.get_by_role("button", name="Fechar notificações").click()
            expect(notification).to_be_focused()
            notification.click()
            client.get_by_role("link", name="Ver agendamento #1").click()
            expect(client.get_by_role("heading", name="Detalhes do agendamento")).to_be_visible()
            client.goto(origin + "/conta")
            notification.click()
            client.get_by_role("button", name="Marcar como lida").click()
            # Marcada como lida, a notificação some da lista.
            expect(client.locator(".notification-item")).to_have_count(0)
            expect(client.locator(".notification-list")).to_contain_text("Nenhuma notificação nova")
            client.goto(origin + "/conta")
            client.locator("summary").filter(has_text="Solicitar reagendamento").click()
            client.get_by_label("Data", exact=True).fill(tomorrow)
            client.get_by_role("button", name="Ver horários disponíveis").click()
            client.get_by_role("button", name="11:00", exact=True).click()
            client.get_by_role("button", name="Solicitar reagendamento", exact=True).click()
            expect(client.get_by_text("Reagendamento solicitado.", exact=False)).to_be_visible()

            admin.reload()
            section = admin.get_by_role("combobox", name="Seção do painel")
            section.select_option("pendentes")
            expect(admin.get_by_text("Reagendamento", exact=True)).to_be_visible()
            admin.get_by_role("button", name="Recusar", exact=True).click()
            admin.get_by_role("dialog").get_by_role("button", name="Recusar", exact=True).click()
            expect(admin.get_by_text("Nenhum pedido aguardando análise")).to_be_visible()

            client.reload()
            client.get_by_role("button", name="Cancelar", exact=True).click()
            client.get_by_role("dialog").get_by_role("button", name="Cancelar", exact=True).click()
            expect(client.get_by_text("Você ainda não tem um horário marcado")).to_be_visible()
            client.get_by_role("button", name="Histórico", exact=True).click()
            client.get_by_label("Filtrar por status").select_option("cancelado")
            expect(client.locator(".reservation .status")).to_have_text("Cancelado")

            section.select_option("manual")
            admin.get_by_label("Busque o cliente pelo nome").fill("Cliente Navegador")
            admin.locator("select[name=customer_id]").select_option(label="Cliente Navegador · +5511900000003")
            admin.get_by_label("Corte de cabelo", exact=False).check()
            admin.get_by_label("Data", exact=True).fill(tomorrow)
            admin.get_by_label("Horário", exact=True).fill("14:00")
            admin.get_by_role("button", name="Confirmar agendamento").click()
            admin.get_by_role("dialog").get_by_role("button", name="Confirmar").click()
            expect(admin.get_by_text("Atendimento confirmado.", exact=True)).to_be_visible()

            section.select_option("servicos")
            new_service = admin.locator("details").filter(has=admin.get_by_text("Novo serviço", exact=True))
            new_service.locator("summary").click()
            new_service.get_by_label("Nome", exact=True).fill("Serviço de teste")
            new_service.get_by_label("Preço em reais").fill("19.00")
            new_service.get_by_label("Duração em minutos").fill("15")
            new_service.get_by_role("button", name="Cadastrar serviço").click()
            expect(admin.get_by_text("Serviço de teste", exact=True)).to_be_visible()
            service = admin.locator("details").filter(has=admin.get_by_text("Serviço de teste", exact=True))
            service.locator("summary").click()
            service.get_by_role("switch", name="Ativo").uncheck()
            service.get_by_role("button", name="Salvar serviço").click()
            expect(service.locator("summary")).to_contain_text("Inativo")

            section.select_option("horarios")
            monday = admin.locator("details").filter(has=admin.get_by_text("Segunda-feira", exact=True))
            monday.locator("summary").click()
            monday.get_by_label("Abertura").fill("09:30")
            monday.get_by_role("button", name="Salvar horário").click()
            expect(admin.get_by_text("Horário atualizado.", exact=True)).to_be_visible()
            expect(monday.locator("summary")).to_contain_text("09:30–21:00")

            section.select_option("bloqueios")
            admin.get_by_role("switch", name="Bloquear o dia inteiro").check()
            admin.get_by_label("Data inicial").fill((local_date() + timedelta(days=2)).isoformat())
            admin.get_by_role("button", name="Criar bloqueio").click()
            expect(admin.get_by_text("Dia inteiro", exact=True)).to_be_visible()
            admin.get_by_role("button", name="Remover bloqueio").click()
            admin.get_by_role("dialog").get_by_role("button", name="Remover bloqueio").click()
            expect(admin.get_by_text("Nenhum bloqueio futuro", exact=True)).to_be_visible()

            section.select_option("configuracoes")
            admin.get_by_label("Informações de contato").fill("Contato fictício de teste")
            admin.get_by_label("Usuário do Instagram (sem @)", exact=True).fill("pomponios_teste")
            admin.get_by_label("WhatsApp com código de país", exact=True).fill("+5511000000004")
            admin.get_by_role("button", name="Salvar configurações").click()
            expect(admin.get_by_text("Configurações atualizadas.", exact=True)).to_be_visible()
            public = browser.new_page()
            public.goto(origin + "/#horarios")
            contact = public.locator("#horarios")
            expect(contact.get_by_role("link", name="Instagram")).to_have_attribute(
                "href", "https://www.instagram.com/pomponios_teste/")
            expect(contact.get_by_role("link", name="WhatsApp")).to_have_attribute(
                "href", re.compile(r"^https://wa\.me/5511000000004\?text="))
            public.close()

            client.get_by_role("button", name="Perfil", exact=True).click()
            client.get_by_label("Nome completo").fill("Cliente Navegador Atualizado")
            client.get_by_role("button", name="Salvar dados").click()
            expect(client.get_by_text("Dados atualizados.", exact=True)).to_be_visible()
            client.get_by_label("Senha atual", exact=True).fill(PASSWORD)
            client.get_by_label("Nova senha (mínimo de 8 caracteres)", exact=True).fill(PASSWORD + " nova")
            client.get_by_role("button", name="Trocar senha").click()
            expect(client.get_by_text("Senha atualizada.", exact=False)).to_be_visible()
            client.get_by_label("E-mail", exact=True).fill("browser@example.com")
            client.get_by_label("Senha", exact=True).fill(PASSWORD + " nova")
            client.locator(".auth-card form").get_by_role("button", name="Entrar", exact=True).click()
            expect(client.get_by_role("heading", name="Minha conta")).to_be_visible()
            client.get_by_role("button", name="Menu").click()
            client.get_by_role("button", name="Sair", exact=True).click()
            expect(client.get_by_role("heading", name="Bem-vindo")).to_be_visible()

            admin.get_by_role("button", name="Menu").click()
            admin.get_by_role("button", name="Sair", exact=True).click()
            expect(admin.get_by_role("heading", name="Painel administrativo")).to_be_visible()
            assert not errors


@pytest.mark.skipif(os.getenv("RUN_BROWSER_TEST") != "1", reason="Teste de navegador opcional.")
def test_refusal_approved_reschedule_and_admin_notifications(request):
    """Cobre o que o teste anterior não cobre: recusa de um pedido novo, reagendamento
    aprovado, notificações do barbeiro e as larguras de celular nas telas de agendamento."""
    from datetime import timedelta

    from playwright.sync_api import expect, sync_playwright

    origin = request.getfixturevalue("browser_site")
    tomorrow = (local_date() + timedelta(days=1)).isoformat()
    with sync_playwright() as playwright:
        options = {"executable_path": os.environ["BROWSER_EXECUTABLE"]} if os.getenv("BROWSER_EXECUTABLE") else {}
        with playwright.chromium.launch(**options) as browser:
            client = browser.new_page(viewport={"width": 320, "height": 740}, is_mobile=True, has_touch=True)
            # Painel também no celular: o seletor "Seção do painel" é o menu do layout estreito.
            admin = browser.new_page(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True)
            errors = []

            def console_error(message):
                expected_auth = "/api/auth/me" in message.location.get("url", "") and "401" in message.text
                if message.type == "error" and not expected_auth:
                    errors.append(message.text)

            for page in (client, admin):
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.on("console", console_error)

            def phones(page, label):
                for width in (320, 360, 390, 430):
                    page.set_viewport_size({"width": width, "height": 740})
                    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth"), (label, width)
                page.set_viewport_size({"width": 320, "height": 740})

            def open_notifications(page):
                page.locator(".notifications summary").first.click()
                expect(page.locator(".notification-panel")).to_be_visible()
                return page.locator(".notification-panel")

            def request_slot(hour):
                client.get_by_label("Corte de cabelo", exact=False).check()
                client.get_by_label("2. Escolha a data", exact=True).fill(tomorrow)
                client.get_by_role("button", name="Ver horários disponíveis").click()
                slot = client.get_by_role("button", name=hour, exact=True)
                expect(slot).to_be_visible()
                phones(client, "horários disponíveis")
                slot.click()
                client.get_by_role("button", name="Enviar solicitação").click()
                expect(client.get_by_text("Solicitação enviada.", exact=False)).to_be_visible()

            def decide(caption):
                admin.reload()
                admin.get_by_role("combobox", name="Seção do painel").select_option("pendentes")
                admin.get_by_role("button", name=caption, exact=True).click()
                admin.get_by_role("dialog").get_by_role("button", name=caption, exact=True).click()
                expect(admin.get_by_text("Agendamento atualizado.")).to_be_visible()

            # Cliente cria a conta e pede um horário pelo celular (320 px).
            client.goto(origin + "/conta?agendar=1")  # mesmo destino do botão "Agendar meu horário" da home
            client.get_by_role("button", name="Quero criar uma conta").click()
            phones(client, "cadastro")
            client.get_by_label("Nome completo").fill("Cliente Recusa")
            client.get_by_label("WhatsApp com DDD").fill("(11) 90000-0005")
            client.get_by_label("E-mail", exact=True).last.fill("recusa@example.com")
            client.get_by_label("Senha", exact=True).fill(PASSWORD)
            client.locator(".auth-card form").get_by_role("button", name="Criar conta").click()
            expect(client.get_by_text("Conta criada.")).to_be_visible()
            client.get_by_label("Senha", exact=True).fill(PASSWORD)
            client.locator(".auth-card form").get_by_role("button", name="Entrar", exact=True).click()
            phones(client, "conta logada")
            request_slot("10:00")
            phones(client, "pedido enviado")

            # Barbeiro recebe a notificação do pedido novo e recusa.
            admin.goto(origin + "/painel")
            admin.get_by_label("E-mail", exact=True).fill("barbeiro@example.com")
            admin.get_by_label("Senha", exact=True).fill(PASSWORD)
            admin.get_by_role("button", name="Acessar painel", exact=True).click()
            expect(admin.get_by_role("heading", name="Visão geral")).to_be_visible()
            expect(open_notifications(admin)).to_contain_text("Novo pedido de horário.")
            decide("Recusar")
            expect(admin.get_by_text("Nenhum pedido aguardando análise")).to_be_visible()

            # Cliente vê a recusa na notificação e no histórico; o horário 10:00 volta a ficar livre.
            client.reload()
            expect(open_notifications(client)).to_contain_text("Seu horário foi recusado.")
            client.get_by_role("button", name="Fechar notificações").click()
            client.get_by_role("button", name="Histórico", exact=True).click()
            client.get_by_label("Filtrar por status").select_option("recusado")
            expect(client.locator(".reservation .status")).to_have_text("Recusado")
            phones(client, "histórico")
            client.get_by_role("button", name="Agendar horário", exact=True).click()
            request_slot("10:00")

            # Barbeiro aprova; cliente pede reagendamento para 11:00; barbeiro aprova o reagendamento.
            decide("Aprovar")
            client.reload()
            expect(client.locator(".reservation .status")).to_have_text("Confirmado")
            client.locator("summary").filter(has_text="Solicitar reagendamento").click()
            client.get_by_label("Data", exact=True).fill(tomorrow)
            client.get_by_role("button", name="Ver horários disponíveis").click()
            client.get_by_role("button", name="11:00", exact=True).click()
            phones(client, "reagendamento")
            client.get_by_role("button", name="Solicitar reagendamento", exact=True).click()
            expect(client.get_by_text("Reagendamento solicitado.", exact=False)).to_be_visible()

            admin.reload()
            expect(open_notifications(admin)).to_contain_text("Novo pedido de reagendamento.")
            decide("Aprovar")

            # Original cancelado, novo confirmado às 11:00, notificação ao cliente.
            client.reload()
            expect(open_notifications(client)).to_contain_text("Seu reagendamento foi aprovado.")
            client.get_by_role("button", name="Fechar notificações").click()
            current = client.locator(".reservation").filter(has_text="Confirmado")
            expect(current).to_contain_text("11:00")
            client.get_by_role("button", name="Histórico", exact=True).click()
            client.get_by_label("Filtrar por status").select_option("cancelado")
            expect(client.locator(".reservation .status")).to_have_text("Cancelado")
            phones(client, "histórico após reagendamento")

            # Painel do barbeiro no celular.
            phones(admin, "painel")
            assert not errors


@pytest.mark.skipif(os.getenv("RUN_BROWSER_TEST") != "1", reason="Teste de navegador opcional.")
def test_password_reset_in_browser(request, monkeypatch):
    from playwright.sync_api import expect, sync_playwright

    sent = []
    monkeypatch.setattr("app.mailer.send_password_reset", lambda email, token: sent.append(token))
    origin = request.getfixturevalue("browser_site")
    with sync_playwright() as playwright:
        options = {"executable_path": os.environ["BROWSER_EXECUTABLE"]} if os.getenv("BROWSER_EXECUTABLE") else {}
        with playwright.chromium.launch(**options) as browser:
            page = browser.new_page(viewport={"width": 320, "height": 740}, is_mobile=True, has_touch=True)
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            # 401 em /me (deslogado) e 400 no link já usado são respostas esperadas, não erros da página.
            page.on("console", lambda message: message.type == "error" and not any(
                path in message.location.get("url", "") for path in ("/api/auth/me", "/api/auth/reset"))
                and errors.append(message.text))
            assert page.request.post(origin + "/api/auth/register", headers={"Origin": origin}, data=dict(
                name="Cliente Esquecido", email="esquecido@example.com", phone="+5511900000006",
                password=PASSWORD)).status == 201

            page.goto(origin + "/conta")
            page.get_by_role("button", name="Esqueci minha senha").click()
            expect(page.get_by_role("heading", name="Recuperar senha")).to_be_visible()
            page.get_by_label("E-mail", exact=True).fill("esquecido@example.com")
            page.get_by_role("button", name="Enviar link").click()
            expect(page.get_by_text("Se esse e-mail estiver cadastrado", exact=False)).to_be_visible()
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
            [token] = sent

            page.goto(origin + "/conta#redefinir=" + token)
            expect(page.get_by_role("heading", name="Criar nova senha")).to_be_visible()
            assert "redefinir" not in page.url  # o token sai da barra de endereço e do histórico
            page.get_by_label("Nova senha", exact=True).fill(PASSWORD + " nova")
            page.get_by_role("button", name="Salvar nova senha").click()
            expect(page.get_by_text("Senha redefinida.", exact=False)).to_be_visible()
            assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")

            page.get_by_label("E-mail", exact=True).fill("esquecido@example.com")
            page.get_by_label("Senha", exact=True).fill(PASSWORD + " nova")
            page.locator(".auth-card form").get_by_role("button", name="Entrar", exact=True).click()
            expect(page.get_by_role("heading", name="Minha conta")).to_be_visible()

            page.goto(origin + "/conta#redefinir=" + token)  # link já usado
            page.get_by_label("Nova senha", exact=True).fill(PASSWORD + " outra")
            page.get_by_role("button", name="Salvar nova senha").click()
            expect(page.get_by_text("Este link é inválido ou expirou.", exact=False)).to_be_visible()
            assert not errors
