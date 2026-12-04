import os
from pathlib import Path

import pytest
from sqlalchemy import text

from app import backup


def test_encryption_round_trip():
    data = b"dados do pg_dump"
    sealed = backup.encrypt(data, "senha de teste")
    assert data not in sealed
    assert backup.decrypt(sealed, "senha de teste") == data


def test_each_encryption_uses_a_new_salt():
    assert backup.encrypt(b"x", "senha") != backup.encrypt(b"x", "senha")


def test_wrong_passphrase_is_rejected():
    sealed = backup.encrypt(b"x", "certa")
    with pytest.raises(ValueError):
        backup.decrypt(sealed, "errada")


def test_rotation_keeps_newest_and_ignores_other_files(tmp_path):
    names = [f"pomponios-2026120{day}-100000.dump" for day in range(1, 6)]
    for name in names + ["anotacoes.txt", "pomponios-antes-0002.dump"]:
        (tmp_path / name).write_bytes(b"x")
    removed = backup.rotate(tmp_path, ".dump", keep=2)
    assert sorted(path.name for path in removed) == names[:3]
    assert sorted(path.name for path in tmp_path.iterdir()) == sorted(
        names[3:] + ["anotacoes.txt", "pomponios-antes-0002.dump"])


def test_create_and_verify_restore(db, tmp_path):
    with db.connect() as connection:
        schema = connection.scalar(text("SELECT current_schema()"))
        users = connection.scalar(text("SELECT count(*) FROM users"))
    local, offsite = tmp_path / "local", tmp_path / "nuvem"
    dump, sealed = backup.create(os.environ["DATABASE_URL"], local, offsite, "senha de teste")
    assert dump.parent == local and sealed.parent == offsite
    assert b"barbeiro@example.com" not in sealed.read_bytes()
    counts = backup.verify(sealed, "senha de teste")
    assert counts[f"{schema}.users"] == users > 0
    assert not list(Path(tmp_path).glob("**/*.partial"))
