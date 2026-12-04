"""Backup do PostgreSQL com cópia local e cópia externa criptografada.

Uso (na raiz do projeto, com o banco ligado):
    python -m app.backup criar               # pg_dump + cópia criptografada + rotação
    python -m app.backup verificar [ARQUIVO] # restaura numa cópia temporária e mostra as contagens

Configuração (no .env ou no ambiente):
    DATABASE_URL        banco de origem (o mesmo do site)
    BACKUP_PASSPHRASE   senha dos backups externos (obrigatória para a cópia externa)
    BACKUP_DIR          cópia local, sem criptografia   (padrão: ~/Backups/pomponios-barber/auto)
    BACKUP_OFFSITE_DIR  cópia externa, criptografada    (padrão: ~/OneDrive/Backups/pomponios-barber)
    PG_BIN              pasta do pg_dump/pg_restore     (padrão: .local/pgsql/bin, se existir; senão o PATH)
"""
import base64
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.pool import NullPool

ROOT = Path(__file__).resolve().parent.parent
MAGIC = b"PBKP1"
SALT = 16
NAME = re.compile(r"^pomponios-\d{8}-\d{6}\.dump(\.enc)?$")
KEEP_LOCAL, KEEP_OFFSITE = 14, 30


def _key(passphrase, salt):
    # scrypt é lento e usa memória de propósito: dificulta adivinhar a senha por força bruta.
    raw = Scrypt(salt=salt, length=32, n=2**15, r=8, p=1).derive(passphrase.encode())
    return base64.urlsafe_b64encode(raw)


def encrypt(data, passphrase):
    salt = secrets.token_bytes(SALT)
    return MAGIC + salt + Fernet(_key(passphrase, salt)).encrypt(data)


def decrypt(blob, passphrase):
    if not blob.startswith(MAGIC):
        raise ValueError("O arquivo não é um backup criptografado da Pomponios.")
    salt = blob[len(MAGIC):len(MAGIC) + SALT]
    try:
        return Fernet(_key(passphrase, salt)).decrypt(blob[len(MAGIC) + SALT:])
    except InvalidToken:
        raise ValueError("Senha de backup incorreta ou arquivo corrompido.") from None


def rotate(folder, suffix, keep):
    """Apaga os backups automáticos mais antigos da pasta. Arquivos fora do padrão nunca são tocados."""
    ours = sorted(path for path in Path(folder).iterdir()
                  if path.is_file() and NAME.match(path.name) and path.name.endswith(suffix)
                  and (suffix == ".dump.enc" or not path.name.endswith(".enc")))
    removed = ours[:-keep] if keep > 0 else ours
    for path in removed:
        path.unlink()
    return removed


def _bin(tool):
    folder = os.getenv("PG_BIN") or (ROOT / ".local" / "pgsql" / "bin")
    candidate = Path(folder) / (tool + (".exe" if os.name == "nt" else ""))
    return str(candidate) if candidate.exists() else tool


def _run(args, env=None, quiet=False):
    # Sem pipes para o servidor (pg_ctl): ele herdaria o canal e o processo pai ficaria esperando.
    output = subprocess.DEVNULL if quiet else subprocess.PIPE
    result = subprocess.run([str(item) for item in args], env=env, stdout=output, stderr=output, text=True)
    if result.returncode != 0:
        detail = "" if quiet else (result.stderr or "").strip()[-500:]
        raise RuntimeError(f"{Path(str(args[0])).name} falhou (código {result.returncode}). {detail}".strip())


def create(database_url, local_dir, offsite_dir, passphrase):
    url = make_url(database_url)
    local_dir, offsite_dir = Path(local_dir), Path(offsite_dir)
    local_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    dump = local_dir / f"pomponios-{stamp}.dump"
    partial = dump.with_suffix(".dump.partial")
    env = {**os.environ, "PGPASSWORD": url.password or ""}
    _run([_bin("pg_dump"), "-h", url.host or "127.0.0.1", "-p", url.port or 5432, "-U", url.username,
          "-d", url.database, "-Fc", "-f", partial], env=env)
    _run([_bin("pg_restore"), "--list", partial])  # o arquivo precisa ser legível antes de valer como backup
    partial.replace(dump)
    rotate(local_dir, ".dump", KEEP_LOCAL)
    if not passphrase:
        raise RuntimeError(f"Backup local feito ({dump}), mas BACKUP_PASSPHRASE não está configurada: "
                           "a cópia externa NÃO foi feita.")
    offsite_dir.mkdir(parents=True, exist_ok=True)
    sealed = offsite_dir / (dump.name + ".enc")
    partial = sealed.with_suffix(".enc.partial")
    partial.write_bytes(encrypt(dump.read_bytes(), passphrase))
    partial.replace(sealed)
    rotate(offsite_dir, ".dump.enc", KEEP_OFFSITE)
    return dump, sealed


def _free_port():
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def verify(path, passphrase=None):
    """Restaura o backup num PostgreSQL temporário e devolve as contagens por tabela.

    A cópia temporária contém dados reais: ela é desligada e apagada ao final, mesmo em caso de erro.
    """
    path = Path(path)
    work = Path(tempfile.mkdtemp(prefix="pomponios-verifica-"))
    data, port = work / "data", _free_port()
    started = False
    try:
        dump = path
        if path.name.endswith(".enc"):
            if not passphrase:
                raise RuntimeError("Informe BACKUP_PASSPHRASE para abrir um backup criptografado.")
            dump = work / "backup.dump"
            dump.write_bytes(decrypt(path.read_bytes(), passphrase))
        _run([_bin("initdb"), "-D", data, "-U", "verifica", "--auth=trust", "-E", "UTF8", "--no-locale"], quiet=True)
        _run([_bin("pg_ctl"), "-D", data, "-l", work / "pg.log", "-o", f"-h 127.0.0.1 -p {port}", "-w", "start"],
             quiet=True)
        started = True
        _run([_bin("createdb"), "-h", "127.0.0.1", "-p", port, "-U", "verifica", "restaurado"])
        _run([_bin("pg_restore"), "-h", "127.0.0.1", "-p", port, "-U", "verifica", "-d", "restaurado",
              "--no-owner", "--no-acl", "--exit-on-error", dump])
        engine = create_engine(f"postgresql+psycopg://verifica@127.0.0.1:{port}/restaurado", poolclass=NullPool)
        with engine.connect() as connection:
            tables = connection.execute(text(
                "SELECT schemaname, tablename FROM pg_tables "
                "WHERE schemaname NOT IN ('pg_catalog', 'information_schema') ORDER BY 1, 2")).all()
            counts = {f"{schema}.{table}": connection.scalar(text(f'SELECT count(*) FROM "{schema}"."{table}"'))
                      for schema, table in tables}
        engine.dispose()
        return counts
    finally:
        if started:
            _run([_bin("pg_ctl"), "-D", data, "-m", "fast", "-w", "stop"], quiet=True)
        shutil.rmtree(work, ignore_errors=True)


def main(argv):
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env")
    home = Path.home()
    offsite = Path(os.getenv("BACKUP_OFFSITE_DIR") or home / "OneDrive" / "Backups" / "pomponios-barber")
    passphrase = os.getenv("BACKUP_PASSPHRASE", "")
    command = argv[0] if argv else ""
    try:
        if command == "criar":
            local = Path(os.getenv("BACKUP_DIR") or home / "Backups" / "pomponios-barber" / "auto")
            dump, sealed = create(os.environ["DATABASE_URL"], local, offsite, passphrase)
            print(f"Backup local:   {dump}\nCópia externa:  {sealed}")
        elif command == "verificar":
            target = Path(argv[1]) if len(argv) > 1 else max(offsite.glob("pomponios-*.dump.enc"), default=None)
            if target is None:
                raise RuntimeError(f"Nenhum backup criptografado em {offsite}.")
            counts = verify(target, passphrase)
            print(f"Restauração OK: {target}")
            for table, total in counts.items():
                print(f"  {table}: {total}")
        else:
            print(__doc__)
            return 2
    except (RuntimeError, ValueError, OSError) as error:
        print(f"ERRO: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
