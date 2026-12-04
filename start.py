"""Início em produção (Square Cloud): migrações, dados iniciais e o servidor.

A Square Cloud não tem etapa de "pré-deploy": este arquivo (MAIN no squarecloud.app) roda a
cada início. As migrações e o seed são seguros de repetir. A plataforma define PORT=80 e HOST=0.0.0.0.
"""
import os
import subprocess
import sys

import uvicorn


def main():
    for args in (["-m", "alembic", "upgrade", "head"], ["-m", "app.cli", "seed"]):
        subprocess.run([sys.executable, *args], check=True)
    # proxy_headers=False: o IP do cliente vem só de CLIENT_IP_HEADER (ver app/auth.py), nunca de um
    # X-Forwarded-For que o visitante poderia forjar.
    uvicorn.run("main:app", host=os.getenv("HOST", "0.0.0.0"), port=int(os.getenv("PORT", "80")),
                proxy_headers=False, access_log=False)


if __name__ == "__main__":
    main()
