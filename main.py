import os
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app import auth, routes
from app.db import engine

FRONTEND = Path(__file__).resolve().parent / "frontend"
PRODUCTION = os.getenv("APP_ENV") == "production"
ORIGIN = os.getenv("APP_ORIGIN", "http://127.0.0.1:8000").rstrip("/")
if PRODUCTION and (urlsplit(ORIGIN).scheme != "https" or not urlsplit(ORIGIN).hostname):
    raise RuntimeError("Configure APP_ORIGIN com o endereço HTTPS da aplicação.")

app = FastAPI(title="Pomponios Barber", docs_url=None if PRODUCTION else "/docs",
              redoc_url=None, openapi_url=None if PRODUCTION else "/openapi.json")


@app.middleware("http")
async def security(request: Request, call_next):
    auth.diagnose_ip(request)
    if request.method not in {"GET", "HEAD", "OPTIONS"} and request.headers.get("origin") != ORIGIN:
        response = JSONResponse({"detail": "Origem da operação não autorizada."}, status_code=403)
    else:
        response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=(), payment=()"
    response.headers["Cross-Origin-Opener-Policy"] = "same-origin"
    if request.url.path != "/docs":
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; img-src 'self' https:; object-src 'none'; "
            "base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
        )
    if PRODUCTION:
        response.headers["Strict-Transport-Security"] = "max-age=31536000"
    # Páginas e API: nunca guardar. Arquivos do site: guardar, mas conferir com o servidor (ETag)
    # antes de usar, para que uma atualização apareça sem o visitante precisar apertar Ctrl+F5.
    response.headers["Cache-Control"] = "no-cache" if request.url.path.startswith("/assets/") else "no-store"
    return response


@app.exception_handler(RequestValidationError)
async def invalid_input(request, error):
    fields = [".".join(map(str, item["loc"][1:])) for item in error.errors()]
    return JSONResponse({"detail": "Revise os campos informados.", "fields": fields}, status_code=422)


@app.exception_handler(SQLAlchemyError)
async def database_error(request, error):
    return JSONResponse({"detail": "Banco de dados indisponível ou operação interrompida."}, status_code=503)


@app.get("/health/live")
def live():
    return {"status": "ok"}


@app.get("/health/ready")
def ready():
    try:
        with engine().connect() as connection:
            if connection.scalar(text("SELECT id FROM settings WHERE id = 1")):
                return {"status": "ready"}
    except (SQLAlchemyError, RuntimeError):
        pass
    return JSONResponse({"status": "unavailable"}, status_code=503)


for router in (routes.catalog, auth.router, routes.customer, routes.manage):
    app.include_router(router)

app.mount("/assets", StaticFiles(directory=FRONTEND / "assets"), name="assets")


@app.get("/privacidade", include_in_schema=False)
def privacy():
    return FileResponse(FRONTEND / "privacidade.html")


@app.get("/", include_in_schema=False)
@app.get("/conta", include_in_schema=False)
@app.get("/painel", include_in_schema=False)
def site():
    return FileResponse(FRONTEND / "index.html")
