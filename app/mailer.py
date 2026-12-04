"""Envio de e-mails transacionais (hoje, só o link de redefinição de senha).

Nenhum provedor está configurado. Em desenvolvimento, o link aparece no log do servidor
para permitir testes locais. Em produção, sem provedor, o recurso fica indisponível e o
link nunca é registrado em log. Para ativar um provedor, implemente o envio em
``send_password_reset`` e faça ``available`` retornar True quando ele estiver configurado.
"""
import logging
import os

log = logging.getLogger("uvicorn.error")


def available():
    return os.getenv("APP_ENV") != "production"


def reset_link(token):
    origin = os.getenv("APP_ORIGIN", "http://127.0.0.1:8000").rstrip("/")
    # O token vai no fragmento (#): o navegador não o envia ao servidor, a logs de acesso nem no Referer.
    return f"{origin}/conta#redefinir={token}"


def send_password_reset(email, token):
    if not available():
        raise RuntimeError("Nenhum provedor de e-mail configurado.")
    # Só em desenvolvimento. O e-mail não é registrado, para não expor dados de clientes no log.
    log.warning("Redefinição de senha solicitada (desenvolvimento). Link: %s", reset_link(token))
