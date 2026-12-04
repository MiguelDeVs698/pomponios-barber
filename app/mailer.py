"""Envio de e-mails transacionais (hoje, só o link de redefinição de senha).

Com RESEND_API_KEY e MAIL_FROM configurados, o e-mail é enviado pela API do Resend.
Sem eles: em desenvolvimento, o link aparece no log do servidor para testes locais; em
produção, o recurso fica indisponível e o link nunca é registrado em log.
"""
import json
import logging
import os
from urllib.request import Request, urlopen

log = logging.getLogger("uvicorn.error")
RESEND_URL = "https://api.resend.com/emails"


def _provider():
    key, sender = os.getenv("RESEND_API_KEY", "").strip(), os.getenv("MAIL_FROM", "").strip()
    return (key, sender) if key and sender else None


def available():
    return os.getenv("APP_ENV") != "production" or _provider() is not None


def reset_link(token):
    origin = os.getenv("APP_ORIGIN", "http://127.0.0.1:8000").rstrip("/")
    # O token vai no fragmento (#): o navegador não o envia ao servidor, a logs de acesso nem no Referer.
    return f"{origin}/conta#redefinir={token}"


def send_password_reset(email, token):
    link = reset_link(token)
    provider = _provider()
    if provider:
        key, sender = provider
        body = {
            "from": sender,
            "to": [email],
            "subject": "Crie uma nova senha - Pomponios Barber",
            "text": ("Recebemos um pedido para criar uma nova senha na sua conta da Pomponios Barber.\n\n"
                     f"Abra este link em até 30 minutos:\n{link}\n\n"
                     "Se não foi você, ignore este e-mail. Sua senha atual continua valendo."),
        }
        request = Request(RESEND_URL, data=json.dumps(body).encode(), method="POST", headers={
            "Authorization": f"Bearer {key}", "Content-Type": "application/json",
            "User-Agent": "pomponios-barber/1.0"})
        with urlopen(request, timeout=10) as response:
            if not 200 <= response.status < 300:
                raise RuntimeError(f"Resend respondeu {response.status}.")
        return
    if not available():
        raise RuntimeError("Nenhum provedor de e-mail configurado.")
    # Só em desenvolvimento. O e-mail não é registrado, para não expor dados de clientes no log.
    log.warning("Redefinição de senha solicitada (desenvolvimento). Link: %s", link)
