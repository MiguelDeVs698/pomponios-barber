# Contexto do projeto

Resumo para retomar o trabalho entre sessões. Detalhes técnicos e regras ficam nos documentos de referência e não são repetidos aqui.

## Objetivo
Sistema profissional de agendamento e gestão para a **Pomponios Barber**, em João Pessoa, PB. Hoje há um barbeiro, que atende em um espaço preparado na própria residência. Um segundo profissional pode ser avaliado no futuro. O sistema atende **somente esta barbearia**. Uma expansão comercial só será discutida depois da validação com ela.

Divulgação atual: Instagram, WhatsApp e indicações. O barbeiro usa o WhatsApp pessoal.

## Histórico
| Fase | Responsável | Resultado |
|---|---|---|
| MVP (backend, regras, painel, área do cliente) | ChatGPT + Codex | Commits até `2fbce06` |
| Redesign de UI/UX | Codex | `001c55c`, validado em `5f58930` |
| Checkpoint de migração | Desenvolvedor | `54297ba` |
| Continuidade técnica | Claude Code | A partir de 03/12/2026 |

## Onde está cada coisa
- Arquitetura, concorrência e modelo de dados: [ARCHITECTURE.md](ARCHITECTURE.md)
- Catálogo, expediente, janela de reserva e estados: [BUSINESS_RULES.md](BUSINESS_RULES.md)
- Segurança e privacidade: [SECURITY.md](SECURITY.md)
- Implantação e backups: [DEPLOYMENT.md](DEPLOYMENT.md)
- Execução local: [README.md](README.md)
- Pendências e futuro: [ROADMAP.md](ROADMAP.md)

## Escopo do MVP
- **Site público:** apresentação, serviços, profissional, espaço, fotos e vídeos reais, contato, login e cadastro, menu responsivo.
- **Área do cliente:** conta, perfil, troca de senha, agendamento com vários serviços, resumo, próximos atendimentos, histórico, cancelamento, pedido de reagendamento e notificações internas.
- **Painel do barbeiro:** visão geral, agenda, pedidos pendentes, aprovação e recusa, agendamento manual, serviços e preços, expediente, bloqueios e folgas, configurações e notificações.

Fora do MVP: ver "Futuro" no [ROADMAP.md](ROADMAP.md).

## Identidade visual
- Preto, branco e tons neutros, com dourado **discreto**. Logotipo oficial.
- Apenas fotos e vídeos reais da barbearia. O mapeamento dos arquivos está na seção "Referência de mídias" do [ROADMAP.md](ROADMAP.md).
- Evitar: aparência de template, excesso de dourado, dados comerciais inventados, imagens fictícias e interfaces complexas.
- O redesign do Codex é a referência atual e deve ser preservado.

## Estado atual (03/12/2026)

### Verificado pelo Claude Code
- Projeto em `C:\dev\pomponios-barber` desde 03/12/2026 (migração na seção 6 do [ROADMAP.md](ROADMAP.md)). A pasta antiga no OneDrive não deve ser usada.
- **Home redesenhada** (`frontend/assets/public.js` e seção "Página inicial" do `site.css`): abertura com dados reais, serviços em formato de cardápio, "Como funciona", Sobre com fotos emolduradas, vídeos lado a lado, horários agrupados e chamada final. As demais páginas não mudaram. Uma versão alternativa (player único) está guardada em `git stash`.
- Auditorias de segurança e acessibilidade feitas em 03/12/2026 (ver ROADMAP itens 5 e 6).
- **38 testes aprovados**, incluindo o navegador ([TEST_REPORT.md](TEST_REPORT.md)). Permanece o aviso de depreciação do Starlette (TestClient com httpx).
- Restrições de sobreposição, status e expediente testadas funcionalmente em uma restauração isolada.
- Stack conforme `requirements.txt`: FastAPI, SQLAlchemy, Alembic, psycopg 3 e Argon2.
- A migração inicial cria a restrição GiST que impede reservas ativas sobrepostas.
- `app/db.py` usa um lock consultivo do PostgreSQL para serializar a disponibilidade.
- Cookies de sessão com `samesite="lax"` em `app/auth.py`.
- `.env` e `.local/` estão no `.gitignore`. Não existe `CLAUDE.md` anterior.
- Git limpo na `main` antes desta documentação.

### Relatado anteriormente (não reverificado)
- Validação visual de 320 a 1920 px feita pelo Codex.
- Expediente das 9h às 21h e janela do dia atual a D+14, com 2 horas de antecedência para o cliente (desde 17/12/2026), conforme [BUSINESS_RULES.md](BUSINESS_RULES.md). O código ainda não foi conferido.

### Ausente ou pendente
- Recuperação de senha por e-mail: implementada e testada em 04/12/2026 (migração `0002`), com envio pelo Resend implementado em 04/12/2026. Em produção fica indisponível até a conta do Resend ser criada e configurada (DEPLOYMENT, Etapa 5). A migração foi aplicada ao banco real em 04/12/2026, depois de backup (`%USERPROFILE%\Backups\pomponios-barber\20261204\pomponios-antes-0002.dump`) e de um ensaio numa cópia restaurada. As contagens de todas as tabelas ficaram idênticas.
- Contatos oficiais (WhatsApp comercial e Instagram) não configurados no banco local.
- Acessibilidade: auditoria automática (axe-core) e de teclado feitas; teste com leitor de tela pendente. Segurança revisada no código; LGPD depende da política de privacidade final com o proprietário.
- Não publicado. Hospedagem escolhida (Square Cloud + Registro.br + Resend; trocada da Render em 04/12/2026 pelo idioma e pela cobrança em reais), nada contratado. Backups locais e externos (OneDrive, criptografados) funcionando desde 04/12/2026.
- Fase 4 da migração em observação até pelo menos 10/12/2026. Original no OneDrive e backups preservados.

### Confirmado pelo desenvolvedor
- O repositório GitHub foi tornado **privado** em 03/12/2026. O Claude Code não verificou isso diretamente, porque o `gh` não está instalado.
