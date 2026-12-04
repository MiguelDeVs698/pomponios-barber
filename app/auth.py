import hashlib
import ipaddress
import logging
import os
import secrets
from datetime import timedelta

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError

from app import mailer
from app.db import database, now
from app.models import LoginLimit, LoginSession, PasswordReset, User
from app.schemas import Account, Credentials, NewPassword, Password, Profile, ResetRequest

router = APIRouter(prefix="/api/auth")
passwords = PasswordHasher()
dummy = passwords.hash(secrets.token_urlsafe(32))
COOKIE = "pomponios_session"
SESSION_AGE = 8 * 3600
RESET_AGE = 30 * 60
RESET_SENT = "Se esse e-mail estiver cadastrado, enviamos um link para criar uma nova senha."


log = logging.getLogger("uvicorn.error")
_warned_missing_header = False
_diagnosed = False
FORWARDING_HEADERS = ("x-forwarded-for", "x-real-ip", "true-client-ip", "cf-connecting-ip",
                      "x-client-ip", "forwarded", "fastly-client-ip", "x-cluster-client-ip")


def diagnose_ip(request):
    """Com DIAGNOSTICO_IP=1, registra UMA vez os cabeçalhos de IP recebidos.

    Serve só para descobrir, no primeiro deploy, qual cabeçalho o proxy da hospedagem usa.
    O log contém IPs (dado pessoal): ligue apenas enquanto só você acessa o site e desligue em seguida.
    """
    global _diagnosed
    if _diagnosed or os.getenv("DIAGNOSTICO_IP") != "1":
        return
    _diagnosed = True
    found = {name: request.headers.get(name) for name in FORWARDING_HEADERS if request.headers.get(name)}
    log.warning("DIAGNOSTICO_IP: conexão de %s; cabeçalhos de IP recebidos: %s. Desligue DIAGNOSTICO_IP depois.",
                request.client.host if request.client else "desconhecida", found or "nenhum")


def client_ip(request):
    """IP usado nos limites de tentativas.

    Atrás de um proxy (Render), a conexão vem do proxy. CLIENT_IP_HEADER indica o cabeçalho em que o
    proxy grava o IP verdadeiro (ex.: True-Client-IP). O X-Forwarded-For não é usado porque o cliente
    pode forjar o início dele. Valores que não sejam um único IP válido são ignorados.
    """
    fallback = request.client.host if request.client else "local"
    header = os.getenv("CLIENT_IP_HEADER", "").strip()
    if not header:
        return fallback
    try:
        return str(ipaddress.ip_address(request.headers.get(header, "").strip()))
    except ValueError:
        global _warned_missing_header
        if not _warned_missing_header:
            # Uma vez por processo e sem IPs: serve para confirmar a configuração no primeiro deploy.
            _warned_missing_header = True
            log.warning("CLIENT_IP_HEADER=%s configurado, mas a requisição chegou sem um IP válido nele; "
                        "usando o IP da conexão. Confira a configuração do proxy.", header)
        return fallback


def digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def verify(encoded, password):
    try:
        return passwords.verify(encoded, password)
    except VerificationError:
        return False


def profile(user):
    return dict(id=user.id, name=user.name, email=user.email, phone=user.phone, admin=user.admin)


def current(request: Request, db=Depends(database, scope="function")):
    token = request.cookies.get(COOKIE)
    if token and len(token) == 43:
        user = db.scalar(select(User).join(LoginSession, LoginSession.user_id == User.id)
                         .where(LoginSession.digest == digest(token), LoginSession.expires > now()))
        if user:
            return user
    raise HTTPException(401, "Entre na sua conta para continuar.")


def admin(user=Depends(current)):
    if not user.admin:
        raise HTTPException(403, "Acesso exclusivo da administração.")
    return user


def save_profile(db):
    try:
        db.flush()
    except IntegrityError:
        raise HTTPException(409, "Não foi possível salvar os dados com esse e-mail.") from None


@router.post("/register", status_code=201)
def register(body: Account, request: Request, db=Depends(database, scope="function")):
    ip = client_ip(request)
    if not login_attempt(db, f"register:{ip}", 10):
        db.commit()
        raise HTTPException(429, "Muitos cadastros em pouco tempo. Tente novamente em alguns minutos.")
    user = User(**body.model_dump(exclude={"password"}), password_hash=passwords.hash(body.password))
    db.add(user)
    save_profile(db)
    return profile(user)


def login_attempt(db, key, limit):
    timestamp = now()
    query = insert(LoginLimit).values(key=digest(key), count=1, expires=timestamp + timedelta(minutes=15))
    row = query.on_conflict_do_update(
        index_elements=[LoginLimit.key],
        set_={"count": LoginLimit.count + 1},
        where=(LoginLimit.expires > timestamp) & (LoginLimit.count < limit),
    ).returning(LoginLimit.count)
    db.execute(delete(LoginLimit).where(LoginLimit.key == digest(key), LoginLimit.expires <= timestamp))
    return db.scalar(row) is not None


@router.post("/login")
def login(body: Credentials, request: Request, response: Response, db=Depends(database, scope="function")):
    email = body.email.lower()
    ip = client_ip(request)
    if not login_attempt(db, f"ip:{ip}", 40) or not login_attempt(db, f"account:{email}", 8):
        db.commit()
        raise HTTPException(429, "Muitas tentativas. Tente novamente em alguns minutos.")
    user = db.scalar(select(User).where(User.email == email).with_for_update())
    if not verify(user.password_hash if user else dummy, body.password) or user is None:
        db.commit()
        raise HTTPException(401, "E-mail ou senha inválidos.")
    if passwords.check_needs_rehash(user.password_hash):
        user.password_hash = passwords.hash(body.password)
    old = request.cookies.get(COOKIE)
    if old:
        db.execute(delete(LoginSession).where(LoginSession.digest == digest(old)))
    token = secrets.token_urlsafe(32)
    db.add(LoginSession(digest=digest(token), user_id=user.id,
                        expires=now() + timedelta(seconds=SESSION_AGE)))
    db.execute(delete(LoginLimit).where(LoginLimit.key == digest(f"account:{email}")))
    db.flush()
    response.set_cookie(COOKIE, token, httponly=True, secure=os.getenv("APP_ENV") == "production",
                        samesite="lax", max_age=SESSION_AGE)
    return profile(user)


@router.post("/logout", status_code=204)
def logout(request: Request, response: Response, db=Depends(database, scope="function")):
    if token := request.cookies.get(COOKIE):
        db.execute(delete(LoginSession).where(LoginSession.digest == digest(token)))
    response.delete_cookie(COOKIE, httponly=True, secure=os.getenv("APP_ENV") == "production",
                           samesite="lax")


@router.get("/me")
def me(user=Depends(current)):
    return profile(user)


@router.put("/me")
def update(body: Profile, user=Depends(current), db=Depends(database, scope="function")):
    for key, value in body.model_dump().items():
        setattr(user, key, value)
    save_profile(db)
    return profile(user)


@router.put("/password", status_code=204)
def change_password(body: Password, response: Response, user=Depends(current), db=Depends(database, scope="function")):
    db.refresh(user, with_for_update=True)
    if not verify(user.password_hash, body.current):
        raise HTTPException(400, "A senha atual está incorreta.")
    user.password_hash = passwords.hash(body.password)
    db.execute(delete(LoginSession).where(LoginSession.user_id == user.id))
    response.delete_cookie(COOKIE, httponly=True, secure=os.getenv("APP_ENV") == "production",
                           samesite="lax")


@router.post("/forgot", status_code=202)
def forgot_password(body: ResetRequest, request: Request, db=Depends(database, scope="function")):
    # A disponibilidade é verificada antes de procurar a conta: a resposta não pode depender
    # de o e-mail estar cadastrado, senão o formulário revelaria quem é cliente.
    if not mailer.available():
        raise HTTPException(503, "Recuperação de senha indisponível no momento. Fale com a barbearia.")
    email = body.email.lower()
    ip = client_ip(request)
    if not login_attempt(db, f"reset-ip:{ip}", 10) or not login_attempt(db, f"reset:{email}", 3):
        db.commit()
        raise HTTPException(429, "Muitos pedidos em pouco tempo. Tente novamente em alguns minutos.")
    user = db.scalar(select(User).where(User.email == email).with_for_update())
    if user:
        # Um pedido novo invalida os links anteriores; o banco guarda só o resumo do token.
        db.execute(delete(PasswordReset).where(PasswordReset.user_id == user.id))
        token = secrets.token_urlsafe(32)
        db.add(PasswordReset(digest=digest(token), user_id=user.id,
                             expires=now() + timedelta(seconds=RESET_AGE)))
        db.flush()
        try:
            mailer.send_password_reset(user.email, token)
        except Exception as error:  # noqa: BLE001
            # A resposta continua igual: um erro aqui revelaria que o e-mail está cadastrado.
            log.error("Falha ao enviar o e-mail de redefinição de senha (%s).", type(error).__name__)
    return {"message": RESET_SENT}


@router.post("/reset", status_code=204)
def reset_password(body: NewPassword, request: Request, response: Response,
                   db=Depends(database, scope="function")):
    ip = client_ip(request)
    if not login_attempt(db, f"reset-try:{ip}", 20):
        db.commit()
        raise HTTPException(429, "Muitas tentativas. Tente novamente em alguns minutos.")
    link = db.scalar(select(PasswordReset).where(PasswordReset.digest == digest(body.token),
                                                 PasswordReset.expires > now()).with_for_update())
    if link is None:
        db.commit()
        raise HTTPException(400, "Este link é inválido ou expirou. Peça um novo.")
    user = db.get(User, link.user_id, with_for_update=True)
    user.password_hash = passwords.hash(body.password)
    # Uso único, e quem estiver conectado na conta (talvez um invasor) é desconectado.
    db.execute(delete(PasswordReset).where(PasswordReset.user_id == user.id))
    db.execute(delete(LoginSession).where(LoginSession.user_id == user.id))
    db.execute(delete(LoginLimit).where(LoginLimit.key == digest(f"account:{user.email}")))
    response.delete_cookie(COOKIE, httponly=True, secure=os.getenv("APP_ENV") == "production",
                           samesite="lax")
