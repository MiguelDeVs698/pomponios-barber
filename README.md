# Pomponios Barber

Aplicação web de agendamento para uma barbearia em João Pessoa, PB. O cliente solicita horários e o barbeiro decide no painel. O painel também gerencia serviços, expediente, folgas e reservas manuais.

## Guia rápido (uso diário no computador local)

Por enquanto o site roda **só neste computador**. Todos os comandos são executados no PowerShell, dentro de `C:\dev\pomponios-barber` (`cd C:\dev\pomponios-barber`).

| Quando | O que fazer |
|---|---|
| **Para usar o site** | 1. Ligar o banco: `.\.local\pgsql\bin\pg_ctl.exe -D .local\manual-postgres -l .local\manual-postgres.log -o "-h 127.0.0.1 -p 55434" -w start` (tem que aparecer `server started`)<br>2. Ligar o site: `.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000` (não feche a janela)<br>3. Abrir http://127.0.0.1:8000 (cliente) ou http://127.0.0.1:8000/painel (barbeiro) |
| **Ao terminar e sempre antes de desligar ou reiniciar o Windows** | 1. Ctrl+C na janela do site<br>2. `powershell -ExecutionPolicy Bypass -File .\desligar.ps1` (faz o backup e desliga o banco; tem que aparecer `Cópia externa: ...` e `server stopped`) |
| **Todo dia 1º do mês** | `.\.venv\Scripts\python.exe -m app.backup verificar` (com o banco desligado; tem que aparecer `Restauração OK`) |

**Ordem importa:** primeiro o banco, depois o site. O site precisa do banco.

**Se algo der errado:**
- **Bloco vermelho "o backup FALHOU" no `desligar.ps1`:** o banco foi desligado normalmente e nada foi perdido. Guarde a mensagem de erro e resolva antes da próxima sessão.
- **O site não abre:** confira o banco com `.\.local\pgsql\bin\pg_ctl.exe -D .local\manual-postgres status`. Se aparecer `no server running`, ligue o banco de novo.
- **O Windows desligou com o banco ligado:** ligue o banco normalmente, que ele se recupera sozinho. Nunca apague o `postmaster.pid`.
- **Testar "Esqueci minha senha":** o link aparece na janela do site, numa linha que começa com `Redefinição de senha solicitada`. Ainda não há envio de e-mail.

**Regras fixas:**
- Guarde a `BACKUP_PASSPHRASE` do `.env` num gerenciador de senhas. Sem ela, a cópia do OneDrive não pode ser aberta.
- Use só `C:\dev\pomponios-barber`, nunca a pasta antiga do OneDrive.
- Não apague `.local\` nem `%USERPROFILE%\Backups\`.
- Os backups antigos são apagados sozinhos: ficam os 14 mais recentes no computador e os 30 mais recentes no OneDrive.

Detalhes em [Operação diária](#operação-diária-postgresql-portátil-em-local).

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

## Operação diária (PostgreSQL portátil em `.local`)

A instalação atual em `C:\dev\pomponios-barber` usa o PostgreSQL portátil de `.local\pgsql`, com dados em `.local\manual-postgres`, na porta 55434. Depois de reiniciar o computador, rode no PowerShell a partir da raiz do projeto:

```powershell
# 1. Ligar o banco
.\.local\pgsql\bin\pg_ctl.exe -D .local\manual-postgres -l .local\manual-postgres.log -o "-h 127.0.0.1 -p 55434" -w start

# 2. Ligar o site (deixe o terminal aberto; Ctrl+C encerra)
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Para desligar, encerre o site com Ctrl+C e depois rode o script que **faz o backup e desliga o banco**:

```powershell
powershell -ExecutionPolicy Bypass -File .\desligar.ps1
```

O `-ExecutionPolicy Bypass` libera só esta execução, porque o Windows bloqueia scripts `.ps1` por padrão. O script guarda uma cópia local em `%USERPROFILE%\Backups\pomponios-barber\auto` (14 mais recentes) e uma cópia **criptografada** no OneDrive em `OneDrive\Backups\pomponios-barber` (30 mais recentes). Se o backup falhar, o banco é desligado mesmo assim e aparece um aviso em vermelho. A senha dos backups fica em `BACKUP_PASSPHRASE` no `.env`; guarde-a também num gerenciador de senhas, pois sem ela a cópia do OneDrive não pode ser aberta.

Para testar a restauração do backup mais recente do OneDrive (numa cópia temporária, apagada ao final): `.\.venv\Scripts\python.exe -m app.backup verificar`. Faça isso pelo menos uma vez por mês.

Para desligar **sem** backup: `.\.local\pgsql\bin\pg_ctl.exe -D .local\manual-postgres -m fast -w stop`.

Para conferir o estado: `.\.local\pgsql\bin\pg_ctl.exe -D .local\manual-postgres status`.

**Desligue sempre o banco antes de desligar ou reiniciar o Windows.** Um desligamento abrupto obriga o PostgreSQL a fazer uma recuperação automática na próxima vez que for ligado. Nunca apague o `postmaster.pid` manualmente.

## Manutenção e publicação

- [Arquitetura e diagrama do banco](ARCHITECTURE.md)
- [Regras de negócio](BUSINESS_RULES.md)
- [Implantação, backups, atualização e custos](DEPLOYMENT.md)
- [Segurança e privacidade](SECURITY.md)
- [Funcionalidades futuras](ROADMAP.md)
