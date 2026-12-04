# CLAUDE.md — Pomponios Barber

**LEMBRAR DE USAR SEMPRE A SKILL NO PROJETO.**

Use as skills do plugin Agent Skills (Addy Osmani) pertinentes a cada tarefa. Carregue só as necessárias, nunca todas de uma vez.
Exemplos: `context-engineering` (início de sessão), `documentation-and-adrs` (documentos), `incremental-implementation` e `test-driven-development` (código), `debugging-and-error-recovery` (falhas), `security-and-hardening` (auth, dados pessoais), `browser-testing-with-devtools` e `accessibility-engineering` (interface), `shipping-and-launch` (publicação), `git-workflow-and-versioning` (commits).

## Projeto
Sistema de agendamento e gestão **exclusivo da Pomponios Barber**. Não transformar em SaaS multiempresa.
Contexto, estado e histórico: [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md). Pendências e prioridades: [ROADMAP.md](ROADMAP.md).

## Stack e comandos (Windows, PowerShell, raiz do projeto)
FastAPI · SQLAlchemy 2 · Alembic · PostgreSQL · HTML/CSS/JS sem framework · Pytest.

| Ação | Comando |
|---|---|
| Testes | `.\.venv\Scripts\python.exe -m pytest -q` |
| Teste de navegador | `$env:RUN_BROWSER_TEST = '1'` antes do pytest |
| Migrações | `.\.venv\Scripts\python.exe -m alembic upgrade head` |
| Servidor local | `.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000` |

Instalação completa e como ligar/desligar o banco e o site: [README.md](README.md) (seção "Operação diária").
Diretório de trabalho: **somente `C:\dev\pomponios-barber`**. A pasta antiga no OneDrive não deve ser usada.
Testes: use um banco isolado em `TEST_DATABASE_URL` e também em `DATABASE_URL` no processo de teste, nunca o banco real (porta 55434).

## Aprovação manual obrigatória
- Nada de commit, push, deploy ou contratação de serviço pago sem autorização explícita.
- Nada de mudança irreversível, técnica ou comercial, sem autorização.
- Apresentar um plano e aguardar aprovação antes de mudanças significativas.
- Não alterar banco, dependências ou configurações operacionais fora do escopo autorizado.
- Não excluir `.local/`, pastas temporárias ou dados sem autorização.

## Segurança e privacidade
- Nunca ler nem expor `.env`, senhas, tokens, credenciais ou dados reais de clientes.
- O repositório GitHub é **privado** desde 03/12/2026, segundo confirmação do desenvolvedor. Mesmo assim, nada de segredos ou dados reais versionados.
- Informações comerciais internas ficam **fora do repositório** (`BUSINESS_PLAN.md` na pasta local acima do projeto; nunca versionar).
- Nada de automação não oficial de WhatsApp. Integrações só com soluções oficiais e autorização.

## Qualidade e método
- Trabalhar por etapas: entender → escolher skill → ler o necessário → planejar → implementar em fatias pequenas → testar → relatar → atualizar docs.
- Preservar a arquitetura, as regras de negócio ([BUSINESS_RULES.md](BUSINESS_RULES.md)) e o redesign visual atual.
- Divergência entre docs e código: sinalizar e perguntar, não "corrigir" sozinho.
- Sem refatorações extensas nem mudanças fora da tarefa pedida.
- Não inventar informações comerciais nem usar fotos fictícias como reais.
- Relatar resultados com fidelidade: distinguir "verificado por mim" de "relatado antes".

## Economia de tokens
- Ler só os arquivos necessários e usar buscas direcionadas (Grep/Glob).
- Não varrer o repositório a cada pedido. Ignorar `.venv/`, `.local/`, `__pycache__/`, mídias e binários.
- Testes direcionados em mudanças pequenas e suíte completa para validar etapas.
- Respostas objetivas, sem repetir o que já está documentado. Agentes paralelos só com necessidade real.
- Não sacrificar segurança ou qualidade para economizar tokens.

## Comunicação
Português brasileiro, didático e direto. O desenvolvedor é estudante e quer aprender: explicar o *porquê* das decisões importantes.

## Conversa com o barbeiro
Quando o desenvolvedor disser **"iniciar a sessão de conversa"**, conduzir o [ROTEIRO_BARBEIRO.md](ROTEIRO_BARBEIRO.md): uma pergunta por vez, com a explicação simples de cada uma. Salvar as respostas só em `C:\dev\respostas-barbeiro-AAAA-MM-DD.md` (fora do repositório) e não alterar o sistema sem autorização.
Quando disser **"iniciar o dia do lançamento"**, conduzir o [DIA_DO_LANCAMENTO.md](DIA_DO_LANCAMENTO.md), parte por parte, dizendo quando o barbeiro precisa estar ao lado. Cada mudança no código ou envio ao servidor continua exigindo autorização na hora.

## Documentos
| Arquivo | Conteúdo |
|---|---|
| [DIA_DO_LANCAMENTO.md](DIA_DO_LANCAMENTO.md) | Plano do dia único na barbearia: conversa, contratação, publicação e treinamento |
| [ROTEIRO_BARBEIRO.md](ROTEIRO_BARBEIRO.md) | Perguntas para o barbeiro (contatos, catálogo, horários, regras, privacidade, publicação) |
| [PROJECT_CONTEXT.md](PROJECT_CONTEXT.md) | Histórico, escopo do MVP, identidade visual, estado verificado |
| [ROADMAP.md](ROADMAP.md) | Etapas, pendências, prioridades, futuro |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Módulos, concorrência, modelo de dados |
| [BUSINESS_RULES.md](BUSINESS_RULES.md) | Catálogo, expediente, reservas, estados |
| [SECURITY.md](SECURITY.md) · [DEPLOYMENT.md](DEPLOYMENT.md) | Segurança, implantação, backups |
| [TEST_REPORT.md](TEST_REPORT.md) | Último relatório de testes |
