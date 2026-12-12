# Relatório de testes

## Arquivos do site com a versão no endereço (12 de dezembro de 2026, Claude Code)

- **85 testes passaram** em 80,59 s, nenhum pulado, em PostgreSQL temporário (porta 55499), incluindo os dois de navegador, que agora carregam o site pelo endereço versionado.
- Novos de unidade, que falharam antes do código: `/`, `/conta` e `/painel` apontam para `/assets/<versão>/site.js` e `site.css`, e esse endereço serve o mesmo conteúdo (inclusive `booking.js`, importado de forma relativa); `/privacidade` usa o CSS versionado; a versão muda quando qualquer arquivo de `frontend/assets/` muda.
- Motivo, verificado no site no ar: com o cabeçalho `Origin` (enviado em todo import de módulo), o proxy da Square Cloud servia o `booking.js` de 11/12; sem ele, o de 12/12. Um Chrome limpo montava o cartão pendente com 3 botões.

## Botões do pedido pendente e notificações lidas (Claude Code)

- **80 testes passaram** em 76,78 s, nenhum pulado, em PostgreSQL temporário (porta 55499), incluindo os dois de navegador (Chrome instalado, via `BROWSER_EXECUTABLE`).
- Alterados antes do código, e falharam com ele: integração (notificação marcada como lida deixa de ser listada em `/api/notifications`) e navegador (pedido pendente no painel mostra Aprovar e Recusar, sem Cancelar; ao marcar como lida, a notificação some e aparece "Nenhuma notificação nova").
- As notificações lidas continuam no banco; só deixam de ser listadas. O servidor continua aceitando "pendente → cancelado", usado pelo cliente para desistir do pedido.

## Preparação para produção, Etapa 1 (4 de dezembro de 2026, Claude Code)

- **68 testes passaram** em 41,41 s, em PostgreSQL temporário (porta 55499).
- Novos de unidade (falharam antes do código): IP do cliente (padrão ignora cabeçalhos; cabeçalho configurado com IPv4 e IPv6; valores inválidos, vazios ou listas recusados; aviso único no log sem IPs), envio pelo Resend com a chamada HTTP simulada (endereço, método, autorização, destinatário, remetente e link), sem chamada quando não há provedor, disponibilidade em produção com o Resend, e conversão do `DATABASE_URL` no formato da Render.
- Novo de integração: falha no envio do e-mail mantém a mesma resposta para conta existente e inexistente. Este não foi executado antes da implementação.
- Troca para a Square Cloud (04/12/2026), 8 novos de unidade que falharam antes do código: certificado do banco lido de `DATABASE_CERT` (PEM, PEM numa linha e base64) e gravado com permissão 600, texto inválido recusado, sem certificado nenhum parâmetro TLS; `start.py` roda migração, seed e o servidor na porta da plataforma sem `proxy_headers`; diagnóstico de IP registra uma única vez e fica mudo desligado. Suíte completa em banco temporário: **76 passaram**.
- Não verificado: envio real pelo Resend, conexão TLS com o certificado real, versão do Python e cabeçalho de IP na Square Cloud (dependem da contratação; ver DEPLOYMENT, Etapa 3).

## Backup automático (4 de dezembro de 2026, Claude Code)

- **54 testes passaram** em 38,84 s, em PostgreSQL temporário (porta 55499).
- Novos em `tests/test_backup.py` (falharam antes do código): ida e volta da criptografia, sal novo a cada arquivo, senha errada rejeitada, rotação que preserva arquivos fora do padrão e backup + restauração ponta a ponta (dump, cópia criptografada sem texto legível, restauração com contagens iguais).
- Conferido: a verificação não deixa pastas `pomponios-verifica-*` nem processos do PostgreSQL.
- `desligar.ps1` executado no banco real: backup local e cópia criptografada no OneDrive criados, banco desligado normalmente. `python -m app.backup verificar` restaurou a cópia do OneDrive com as mesmas contagens do banco (3 usuários, 3 reservas, 13 tabelas) e apagou a cópia temporária.

## Recuperação de senha (4 de dezembro de 2026, Claude Code)

- **49 testes passaram** em 31,24 s, em PostgreSQL temporário (porta 55499), com a migração `0002`.
- Novos: 7 de integração (troca de senha e fim das sessões, uso único, mesma resposta para e-mail inexistente, pedido novo invalida o anterior, expiração, limite por e-mail, 503 em produção sem provedor), 2 de unidade (link com `APP_ORIGIN` e token após `#`; disponibilidade) e 1 de navegador em 320 px.
- Escritos antes do código (falharam primeiro). O teste de navegador encontrou um defeito na primeira versão: com `/conta` já aberta, abrir o link só alterava o `#` e o token não era lido. Corrigido com o evento `hashchange`.
- Não verificado: o envio real de e-mail (sem provedor).
- **Acessibilidade (4/12, depois):** axe-core 4.10.3 (integridade SHA-512 conferida com o registro do npm; regras WCAG 2.0/2.1/2.2 A e AA), injetado pelo Playwright no Chrome com a CSP ignorada só na página de teste: **nenhuma violação** no login, em "Recuperar senha", em "Criar nova senha" (inclusive com a mensagem de erro) e na recuperação pelo painel, em 1366 e 390 px. Teclado: Enter abre a recuperação com o foco no campo de e-mail, e "Voltar para o login" devolve o foco ao botão "Esqueci minha senha". A mensagem de link inválido fica numa região `role="status"`. Leitor de tela **não** testado.

## Fluxos completos e celular (4 de dezembro de 2026, Claude Code)

- **39 testes passaram** em 30,55 s, em um PostgreSQL temporário na porta 55499. O banco real (porta 55434) ficou desligado o tempo todo.
- Teste novo `test_refusal_approved_reschedule_and_admin_notifications` (Chrome, cliente e barbeiro no celular): recusa de um pedido novo com liberação do horário, reagendamento aprovado (original cancelado e novo confirmado), notificações do barbeiro ("Novo pedido de horário.", "Novo pedido de reagendamento.") e do cliente ("Seu horário foi recusado.", "Seu reagendamento foi aprovado.").
- Sem rolagem horizontal em 320, 360, 390 e 430 px no cadastro, na conta, nos horários disponíveis, no reagendamento, no histórico e no painel. Nenhum erro no console.
- Com o teste anterior, todos os fluxos do item 3 do ROADMAP estão cobertos no navegador: cadastro, agendamento, aprovação, recusa, cancelamento, reagendamento (aprovado e recusado) e notificações.
- Ainda não verificado: avaliação visual por uma pessoa e teste com leitor de tela.

## Home nova, segurança e acessibilidade (3 de dezembro de 2026, noite)

- **38 testes passaram** (um novo: limite de cadastros por endereço; o teste de cabeçalhos agora também verifica `Permissions-Policy` e `Cross-Origin-Opener-Policy`).
- Página inicial sem rolagem horizontal em 320, 390, 768, 1024, 1440 e 1920 px e sem erros de console.
- **axe-core 4.10.3** (regras WCAG 2.0/2.1/2.2 A e AA), executado pelo Playwright no Chrome: nenhuma violação em `/`, `/conta`, `/painel` (deslogado e logado) e `/privacidade`, em 1366 e 390 px. Corrigido: contraste dos números decorativos de "Como funciona" (1,4:1).
- Teclado na home: o link "Ir para o conteúdo" é o primeiro foco e funciona; todos os elementos focáveis mostram contorno (os vídeos ganharam contorno próprio). Leitor de tela **não** testado.
- `pip-audit` nas dependências instaladas: nenhuma vulnerabilidade conhecida.
- **Cuidado:** se a saída de um script que executa `pg_ctl start` for canalizada (`| Select-Object` etc.), o PowerShell espera o processo do PostgreSQL e a execução parece travada.


## Revalidação de 3 de dezembro de 2026 (Claude Code, após migração para `C:\dev`)

Ambiente: Windows 11, Python 3.14.10, PostgreSQL 18.6 (portátil, `.local\pgsql`), FastAPI 0.165.1, Starlette 1.10.0, SQLAlchemy 2.0.58, psycopg 3.3.9, pytest 9.2.0, Playwright 1.65.3 com o Chrome instalado (`BROWSER_EXECUTABLE`).

**37 testes passaram, 0 pulados, em 19,01 s**, incluindo integração PostgreSQL e o fluxo no Chrome (`RUN_BROWSER_TEST=1`). Isso confirma o número relatado pelo Codex. O registro de 30 testes abaixo é anterior ao redesign.

- **Isolamento:** `TEST_DATABASE_URL` e `DATABASE_URL` apontaram, só no processo de teste, para um PostgreSQL temporário na porta 55499, criado e desligado ao final. O banco real (porta 55434) manteve as mesmas contagens antes e depois.
- **Aviso:** `StarletteDeprecationWarning: Using httpx with starlette.testclient is deprecated; install httpx2 instead`. Afeta apenas o TestClient e não quebra nada hoje.
- **Fumaça manual:** com o servidor em `127.0.0.1:8000`, `/health/ready`, `/`, `/conta`, `/painel`, `/privacidade`, CSS, JS e imagens retornaram 200, sem erros no log.
- **Backup:** o `pg_dump` do banco real foi restaurado duas vezes em um cluster isolado, com contagens e estrutura idênticas. Testes funcionais confirmaram as restrições `bookings_no_overlap`, `bookings_status_check` e `hours_check`.

## Validação anterior (2 de dezembro de 2026, Codex)

Executada no Windows com Python 3.14, PostgreSQL 18.6, FastAPI 0.165.0 e SQLAlchemy 2.0.58.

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
