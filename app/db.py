import base64
import binascii
import os
import tempfile
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

load_dotenv()
LOCAL = ZoneInfo("America/Fortaleza")
CERT_PATH = Path(tempfile.gettempdir()) / "pomponios-db-cert.pem"


def _certificate(value):
    value = value.strip()
    if "-----BEGIN" not in value:
        try:
            value = base64.b64decode(value, validate=True).decode()
        except (binascii.Error, ValueError):  # ValueError cobre texto não ASCII e UnicodeDecodeError
            raise RuntimeError("DATABASE_CERT não é um certificado PEM nem um PEM em base64.") from None
    value = value.replace("\\n", "\n").strip() + "\n"
    if "-----BEGIN" not in value:
        raise RuntimeError("DATABASE_CERT não é um certificado PEM nem um PEM em base64.")
    return value


def ssl_args():
    """Conexão TLS com certificado de cliente (exigida pelo PostgreSQL da Square Cloud).

    O certificado vem da variável DATABASE_CERT (texto PEM, PEM numa linha só com \\n, ou base64),
    nunca de um arquivo versionado. Ele é gravado com permissão 600, porque a libpq recusa
    uma chave legível por outros usuários. O mesmo arquivo serve de certificado, chave e CA.
    """
    value = os.getenv("DATABASE_CERT", "")
    if not value.strip():
        return {}
    content = _certificate(value)
    descriptor = os.open(CERT_PATH, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(descriptor, "w", newline="\n") as handle:
        handle.write(content)
    os.chmod(CERT_PATH, 0o600)
    path = str(CERT_PATH)
    return {"sslmode": os.getenv("DATABASE_SSLMODE", "verify-ca"),
            "sslcert": path, "sslkey": path, "sslrootcert": path}


def now():
    return datetime.now(timezone.utc)


def database_url(value):
    # Provedores como a Render entregam "postgresql://" ou "postgres://"; o SQLAlchemy precisa do driver psycopg.
    for prefix in ("postgres://", "postgresql://"):
        if value.startswith(prefix):
            return "postgresql+psycopg://" + value[len(prefix):]
    return value


@lru_cache
def engine():
    url = database_url(os.environ.get("DATABASE_URL", ""))
    if not url.startswith("postgresql+psycopg://"):
        raise RuntimeError("Configure DATABASE_URL com postgresql+psycopg://")
    return create_engine(url, pool_pre_ping=True, isolation_level="READ COMMITTED", connect_args=ssl_args())


def database():
    with Session(engine(), expire_on_commit=False) as session:
        with session.begin():
            yield session


def lock_agenda(db):
    db.execute(text("SELECT pg_advisory_xact_lock(70185421)"))
