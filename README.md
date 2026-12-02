# Pomponios Barber

Aplicação web de agendamento para uma barbearia em João Pessoa, PB. O cliente solicita horários e o barbeiro decide no painel. O painel também gerencia serviços, expediente, folgas e reservas manuais.

## Estrutura

| Caminho | Responsabilidade |
|---|---|
| `main.py` | Aplicação FastAPI, páginas, cabeçalhos e saúde |
| `app/` | Autenticação, schemas Pydantic, regras de agenda, API e modelos SQLAlchemy |
| `migrations/` | Migrações Alembic do PostgreSQL |
| `frontend/` | Páginas HTML, CSS e módulos JavaScript |
| `tests/` | Suíte Pytest e teste de navegador opcional |

## Executar no Windows

Use PowerShell na raiz do projeto, com Python 3.12 ou superior. O ambiente da entrega usa Python 3.14.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
```

Instale o [PostgreSQL para Windows](https://www.postgresql.org/download/windows/) e inicie o serviço local. Abra o SQL Shell (psql) ou o pgAdmin com o usuário de instalação. No SQL Shell, execute:

```sql
CREATE ROLE pomponios LOGIN;
\password pomponios
CREATE DATABASE pomponios OWNER pomponios;
CREATE DATABASE pomponios_test OWNER pomponios;
```

O comando `\password` é do psql e solicita a senha no terminal. As duas instruções `CREATE DATABASE` devem rodar separadamente, fora de uma transação. Use o Query Tool para os comandos SQL caso prefira pgAdmin e defina a senha pela interface.

Preencha `.env` com suas próprias credenciais. Substitua `SENHA_CODIFICADA` pela senha codificada para URL se ela tiver caracteres como `@` ou `#`.

```dotenv
DATABASE_URL=postgresql+psycopg://pomponios:SENHA_CODIFICADA@127.0.0.1:5432/pomponios
TEST_DATABASE_URL=postgresql+psycopg://pomponios:SENHA_CODIFICADA@127.0.0.1:5432/pomponios_test
APP_ORIGIN=http://127.0.0.1:8000
APP_ENV=development
```

```powershell
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m app.cli seed
.\.venv\Scripts\python.exe -m app.cli admin
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
```

O comando `admin` solicita nome completo, e-mail, WhatsApp internacional e uma senha com pelo menos 12 caracteres. Execute-o antes de compartilhar o sistema com clientes. O seed pode ser executado novamente e preserva as edições feitas no painel.

| Página | Endereço |
|---|---|
| Site | http://127.0.0.1:8000/ |
| Conta | http://127.0.0.1:8000/conta |
| Painel | http://127.0.0.1:8000/painel |
| Documentação local | http://127.0.0.1:8000/docs |
| Saúde | http://127.0.0.1:8000/health/ready |

Abra sempre o endereço definido em `APP_ORIGIN`. Para testar métodos de escrita por um cliente de API, envie esse valor no cabeçalho `Origin`.

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

A suíte usa o PostgreSQL configurado em `TEST_DATABASE_URL`. Sem essa variável, os testes de integração são pulados. Consulte [TEST_REPORT.md](TEST_REPORT.md) para teste no navegador e resultados.

## Manutenção e publicação

- [Arquitetura e diagrama do banco](ARCHITECTURE.md)
- [Regras de negócio](BUSINESS_RULES.md)
- [Implantação, backups, atualização e custos](DEPLOYMENT.md)
- [Segurança e privacidade](SECURITY.md)
- [Funcionalidades futuras](ROADMAP.md)
