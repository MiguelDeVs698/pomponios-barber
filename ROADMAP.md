# Roadmap

Legenda de status:
- **✅ Verificado:** confirmado pelo Claude Code no repositório ou em testes que ele mesmo executou, ou confirmado explicitamente pelo desenvolvedor (indicado no item).
- **📋 Relatado:** informado em fases anteriores (Codex/ChatGPT), ainda não reverificado.
- **⏳ Pendente:** precisa ser feito antes do piloto ou da produção.
- **🔮 Futuro:** fora do MVP. Não implementar sem decisão explícita.

## 1. Concluído

| Item | Status |
|---|---|
| Backend FastAPI + PostgreSQL com migração Alembic | ✅ Estrutura confirmada |
| Proteção contra reservas sobrepostas (restrição GiST + lock consultivo) | ✅ Presente no código |
| Senhas com Argon2 e cookies de sessão `samesite=lax` | ✅ Presente no código |
| Regras de reserva, aprovação, cancelamento e reagendamento | 📋 Documentadas em [BUSINESS_RULES.md](BUSINESS_RULES.md) |
| Notificações internas e links `wa.me` com mensagem preenchida | 📋 Relatado |
| Redesign da Fase 2 (site, conta, painel) | 📋 Relatado, commit `001c55c` |
| Suíte de testes: 39 aprovados, incluindo o navegador ([TEST_REPORT.md](TEST_REPORT.md)) | ✅ 04/12/2026 |
| Redesign da página inicial (Claude Code) | ✅ 03/12/2026, validado em 320–1920 px |
| Restrições do banco (sobreposição, status, expediente) testadas em restauração isolada | ✅ 03/12/2026 |
| Documentação permanente (`CLAUDE.md`, `PROJECT_CONTEXT.md`, este roadmap) | ✅ 03/12/2026 |
| Migração para `C:\dev\pomponios-barber` (fases 0 a 3) | ✅ 03/12/2026, ver seção 6 |

## 2. Pendências em ordem de prioridade

| # | Item | Critério de conclusão |
|---|---|---|
| 1 | ✅ Verificar a visibilidade do repositório no GitHub | Concluído em 03/12/2026: o desenvolvedor tornou o repositório privado. O histórico já enviado pode ter sido visto enquanto estava público |
| 2 | ✅ Revalidar os testes | Concluído em 03/12/2026: 37 aprovados após a migração e 38 após o redesign da home. Reconfirmado em 04/12/2026: 38 aprovados, incluindo o navegador, em banco temporário isolado. Aviso do Starlette registrado no TEST_REPORT |
| 3 | ✅ Validar o redesign por completo | 04/12/2026: todos os fluxos cobertos por testes automatizados no Chrome, sem erros no console ([TEST_REPORT.md](TEST_REPORT.md)). **Pendente:** avaliação visual pelo proprietário |
| 4 | ✅ Validação mobile | 04/12/2026: fluxos de cliente e barbeiro em 320, 360, 390 e 430 px, sem rolagem horizontal (teste automatizado) |
| 5 | ✅ Auditoria de acessibilidade (automática e teclado) | 03/12/2026: axe-core 4.10.3 (WCAG 2.2 AA) sem violações em todas as páginas, em 1366 e 390 px; teclado verificado na home. **Pendente:** teste com leitor de tela (NVDA) |
| 6 | ✅ Auditoria de segurança e LGPD | 03/12/2026: código revisado e corrigido (ver [SECURITY.md](SECURITY.md)). 11/12/2026: política de privacidade com responsável, contato e prazos (commit `6cab588`), combinada com o proprietário |
| 7 | ✅ Migração segura para fora do OneDrive (`C:\dev\pomponios-barber`) | Concluída em 03/12/2026 (fases 0 a 3). A Fase 4 é um período de observação, ver seção 6 |
| 8 | ⏳ Limpeza segura de arquivos temporários (`.local/`) | Só depois da Fase 4 e com autorização. Inventário do que será removido. Banco ativo e capturas preservados |
| 9 | ✅ Configurar os contatos oficiais | 11/12/2026: contatos, catálogo e expediente (seg–sáb, 10h–21h) aplicados em produção e conferidos em `/api/shop` e `/servicos` |
| 10 | ✅ Recuperação de senha | 04/12/2026: fluxo implementado e testado (token de uso único, 30 min, limites). 12/12/2026: Resend verificado e variáveis configuradas; e-mail de teste chegou na caixa de entrada (relatado pelo desenvolvedor) |
| 11 | 🟡 Backups e teste de restauração | 04/12/2026: `app/backup.py` e `desligar.ps1` implementados e testados (cópia local + OneDrive criptografado, rotação, verificação por restauração). Primeiro backup real feito com `desligar.ps1` e restaurado a partir do OneDrive com as contagens idênticas às do banco. **Pendente:** em produção, agendar e somar ao backup do provedor |
| 12 | ✅ Publicação | 11–12/12/2026: site no ar em `https://pomponios.com.br` (Square Cloud Standard; domínio no Registro.br; DNS na Cloudflare; Resend). `CLIENT_IP_HEADER=CF-Connecting-IP`; `APP_ORIGIN` conferido; teste ponta a ponta pelo domínio feito pelo desenvolvedor. Passo a passo em [DEPLOYMENT.md](DEPLOYMENT.md) |
| 13 | ⏳ Período experimental de sete dias | Sistema em produção com o barbeiro desde 12/12/2026. Ao fim do período, feedback registrado e decisão de continuidade tomada |
| 14 | ⏳ Pausa fixa por dia da semana (almoço) | Hoje o almoço (12h30–13h00, seg–sáb) é feito com bloqueios: criados até 30/01/2027 por script em 12/12/2026 (12h30–13h30) e encurtados para 13h00 em 16/12/2026, a pedido do barbeiro (`C:\dev\almoco_13h.py`, fora do repositório). O script do próximo lote (`C:\dev\bloqueios_almoco.py`) já usa 13h00. **Prazo:** até ~16/01/2027, implementar a pausa fixa no expediente ou rodar um novo lote de bloqueios |
| 15 | ⏳ Exclusão automática de dados antigos | Apagar contas e histórico sem uso depois de 1 ano, como prometido na política de privacidade |

Nenhuma contratação, publicação ou exclusão de dados acontece sem autorização explícita.

## 3. Estado do redesign e próxima validação (relatado pelo Codex)

O redesign da Fase 2 aplica a identidade oficial em preto, branco, marfim e detalhes dourados ao site público, ao cadastro, à área do cliente e ao painel do barbeiro. A página usa as três fotografias e os dois vídeos da barbearia. Os originais foram preservados. Os retratos, a marca e as capas dos vídeos têm versões WebP para uso no site.

A validação relatada passou com 37 testes, incluindo PostgreSQL e Chrome. No navegador, foram conferidos o fluxo de cadastro e aprovação, a agenda administrativa sem filtro de status, as mídias e a largura da página pública de 360 a 1920 px.

A próxima etapa é a validação do visual pelo proprietário e a configuração dos contatos oficiais. O banco local ainda não tem número comercial de WhatsApp, perfil do Instagram ou texto de contato para exibição.

### Referência de mídias
A numeração dos arquivos difere das descrições do briefing:
- O retrato frontal com a tesoura está em `barbeiro3.jpeg` e aparece na abertura.
- O retrato de braços cruzados está em `barbeiro2.jpeg` e aparece em "Conheça seu barbeiro".
- O perfil com a tesoura está em `barbeiro1.jpeg` e aparece em "Cuidado no acabamento".
- Os dois vídeos usam a extensão original `.mp4.mp4` e são carregados sob demanda.

## 4. Recuperação de senha

O fluxo está pronto (ver [SECURITY.md](SECURITY.md)), com envio pelo Resend em `app/mailer.py`. Em produção desde 12/12/2026 (DEPLOYMENT, Etapa 5).

## 5. Futuro (fora do MVP)

### 🔮 WhatsApp Cloud API
O MVP tem notificações persistentes, links `wa.me` com mensagem preenchida e um contrato Python para um adaptador oficial. Para habilitar envio automático, configurar uma conta empresarial compatível, número autorizado, consentimento, templates aprovados quando exigidos, webhooks autenticados e segredos de ambiente. Avaliar cobranças e implementar fila durável com tentativas, idempotência e monitoramento de entrega. Lembretes devem ser programados aproximadamente duas horas antes do atendimento confirmado e descartados se a reserva for cancelada ou alterada. Nada de automação não oficial.

### 🔮 Planos mensais da barbearia
| Plano | Valor mensal |
|---|---:|
| Corte | R$ 74,90 |
| Corte + sobrancelha | R$ 89,90 |
| Corte + bigode e cavanhaque | R$ 89,90 |
| Corte + barba completa | R$ 84,90 |
| Corte + bigode e cavanhaque + sobrancelha | R$ 104,90 |
| Corte + barba completa + sobrancelha | R$ 119,90 |

Requisitos levantados para avaliar após o piloto: validade de um mês, uso inicialmente sem limite, pagamento em Pix, dinheiro ou cartão e renovação manual. Limites configuráveis ficam para avaliação futura. O MVP trabalha com agendamentos avulsos.

### 🔮 Outras funcionalidades
- Notificações automáticas ao barbeiro, confirmações e lembretes aos clientes (depende da API oficial).
- Pagamentos online.
- Relatórios financeiros.
- Programa de fidelidade.
- Múltiplos profissionais.

## 6. Migração para fora do OneDrive (03/12/2026)

| Fase | Resultado |
|---|---|
| 0. Preparação | ✅ O banco estava desligado de forma abrupta. Recuperação automática limpa, com cópia bruta dos dados feita antes |
| 1. Backups | ✅ Git bundle, `pg_dump` (restaurado e validado 2 vezes), globais e cópia integral da pasta (45.569 arquivos, hash idêntico) |
| 2. Cópia para `C:\dev` | ✅ 40.031 arquivos com hash idêntico, sem `.venv` e `.pytest_cache`. Acesso restrito ao usuário, ao SYSTEM e aos administradores |
| 3. Validação | ✅ `.venv` recriado, banco ligado a partir de `C:\dev`, migração `0001 (head)`, contagens iguais ao backup, 37 testes aprovados, sistema respondendo |
| 4. Observação | ⏳ Até pelo menos 10/12/2026 |

**Fase 4 (observação):** o desenvolvimento continua somente em `C:\dev\pomponios-barber`. Não usar a pasta do OneDrive para rodar o sistema, para evitar dois bancos divergentes. Preservar a pasta original no OneDrive e os backups em `%USERPROFILE%\Backups\pomponios-barber\20261203` por no mínimo 7 dias. Ao final, decidir com autorização sobre o arquivamento ou a remoção do original e sobre a limpeza de `.local/` (item 8).

Observação: o `.pytest_cache` da pasta original não pode ser lido pelo usuário do Windows (provavelmente criado no ambiente isolado do Codex). Ele não tem dados do projeto e não foi copiado.
