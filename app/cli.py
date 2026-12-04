import argparse
from datetime import time
from decimal import Decimal
from getpass import getpass

from sqlalchemy.dialects.postgresql import insert

from app.auth import passwords
from app.db import database, lock_agenda
from app.models import Hours, Service, Settings, User
from app.schemas import Account


def seed(db):
    lock_agenda(db)
    db.execute(insert(Settings).values(id=1, name="Pomponios Barber").on_conflict_do_nothing())
    for day in range(7):
        db.execute(insert(Hours).values(day=day, opens=time(9), closes=time(21), active=True)
                   .on_conflict_do_nothing())
    for key, name, price, duration in (
        ("hair", "Corte de cabelo", "25.00", 40),
        ("brow", "Sobrancelha", "5.00", 5),
        ("mustache", "Bigode e cavanhaque", "5.00", 5),
        ("beard", "Barba completa", "10.00", 7),
    ):
        db.execute(insert(Service).values(seed_key=key, name=name, price=Decimal(price),
                                          duration=duration).on_conflict_do_nothing())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("seed", "admin", "clean-sessions"))
    command = parser.parse_args().command
    account = None
    if command == "admin":
        name, email, phone = input("Nome: "), input("E-mail: "), input("WhatsApp: ")
        password = getpass("Senha: ")
        if password != getpass("Confirme a senha: "):
            parser.error("As senhas devem coincidir.")
        try:
            account = Account(name=name, email=email, phone=phone, password=password)
        except ValueError:
            parser.error("Revise os dados. A senha precisa ter entre 12 e 128 caracteres.")
    from contextlib import contextmanager
    from sqlalchemy import delete, select
    from app.db import now
    from app.models import LoginSession, LoginLimit, PasswordReset

    with contextmanager(database)() as db:
        if command == "seed":
            seed(db)
        elif account:
            lock_agenda(db)
            if db.scalar(select(User.id).where(User.admin | (User.email == account.email))):
                parser.error("Já existe administrador ou o e-mail está em uso.")
            db.add(User(**account.model_dump(exclude={"password"}),
                        password_hash=passwords.hash(account.password), admin=True))
        else:
            db.execute(delete(LoginSession).where(LoginSession.expires <= now()))
            db.execute(delete(LoginLimit).where(LoginLimit.expires <= now()))
            db.execute(delete(PasswordReset).where(PasswordReset.expires <= now()))


if __name__ == "__main__":
    main()
