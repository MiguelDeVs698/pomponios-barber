# Relatório de testes

Validação executada em 2 de dezembro de 2026, no Windows, com Python 3.14, PostgreSQL 18.6, FastAPI 0.165.0 e SQLAlchemy 2.0.58.

## Resultado

**30 testes passaram**, sendo 12 unitários e de HTTP básico, 17 de integração no PostgreSQL e um fluxo ponta a ponta no Chrome com Playwright. A execução completa levou 15,85 segundos. No teste de concorrência, uma requisição criou a reserva e a outra recebeu HTTP 409. A tentativa de sobreposição direta no banco foi rejeitada pela restrição GiST.

## Reproduzir

Configure `TEST_DATABASE_URL` com um banco PostgreSQL dedicado. A suíte cria e remove um esquema próprio com nome aleatório. A migração roda antes dos testes de integração. O seed só insere registros ausentes.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -q
```

Para incluir o teste do navegador:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-browser.txt
.\.venv\Scripts\python.exe -m playwright install chromium
$env:RUN_BROWSER_TEST = '1'
.\.venv\Scripts\python.exe -m pytest -q
```

Também é possível definir `BROWSER_EXECUTABLE` com o caminho do Chrome instalado, dispensando o download do Chromium. O teste abre um servidor temporário apenas em loopback e usa dados fictícios.

## Cobertura

- Validação de dados, períodos, fuso America/Fortaleza, valores decimais e limites de intervalos.
- Cadastro, duplicidade, login, limitação de tentativas, sessão, edição de perfil, troca de senha e autorização.
- Catálogo, alterações administrativas, desativação e preservação de informações em reservas antigas.
- Reserva com múltiplos serviços, janelas de datas, limites do expediente, bloqueios, intervalo adicional, agendamento manual e transições.
- Reagendamento aprovado e recusado, isolamento entre clientes, notificações e leitura.
- Requisições simultâneas e proteção pela restrição de exclusão em gravação direta no PostgreSQL.
- Fluxo no navegador com tela de 390 px, do cadastro à confirmação pelo barbeiro e visualização pelo cliente.

## Defeitos encontrados durante a validação

O PostgreSQL encontrou dois erros de escrita no SQL da migração inicial. As palavras-chave de uma restrição de expediente e da restrição de sobreposição foram corrigidas. O navegador também detectou um parêntese ausente no módulo que renderiza o histórico de status. O arquivo foi corrigido e os módulos JavaScript passaram na verificação de sintaxe.

O TestClient informa depreciação do adaptador HTTPX na versão instalada do Starlette. A suíte também depende de infraestrutura HTTPS e backups para validação fora do ambiente local.
