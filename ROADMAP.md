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
| 6 | 🟡 Auditoria de segurança e LGPD | 03/12/2026: código revisado e corrigido (ver [SECURITY.md](SECURITY.md)). **Pendente:** finalizar a política de privacidade com o proprietário (contato público e retenção) |
| 7 | ✅ Migração segura para fora do OneDrive (`C:\dev\pomponios-barber`) | Concluída em 03/12/2026 (fases 0 a 3). A Fase 4 é um período de observação, ver seção 6 |
| 8 | ⏳ Limpeza segura de arquivos temporários (`.local/`) | Só depois da Fase 4 e com autorização. Inventário do que será removido. Banco ativo e capturas preservados |
| 9 | ⏳ Configurar os contatos oficiais | WhatsApp comercial, Instagram e texto de contato, informados pelo barbeiro e exibidos no site |
| 10 | 🟡 Recuperação de senha | 04/12/2026: fluxo implementado e testado (token de uso único, 30 min, limites). Migração `0002` aplicada ao banco real com backup e ensaio prévio. Envio pelo Resend implementado. **Pendente:** criar a conta no Resend e configurar as variáveis (junto do item 12) |
| 11 | 🟡 Backups e teste de restauração | 04/12/2026: `app/backup.py` e `desligar.ps1` implementados e testados (cópia local + OneDrive criptografado, rotação, verificação por restauração). Primeiro backup real feito com `desligar.ps1` e restaurado a partir do OneDrive com as contagens idênticas às do banco. **Pendente:** em produção, agendar e somar ao backup do provedor |
| 12 | 🟡 Preparação para produção | 04/12/2026: escolhidos Square Cloud + Registro.br + Resend (a Render foi trocada pelo idioma e pela cobrança em reais), **nada contratado**; passo a passo em [DEPLOYMENT.md](DEPLOYMENT.md). Etapa 1 (código) concluída: IP do cliente via `CLIENT_IP_HEADER` com diagnóstico `DIAGNOSTICO_IP`, banco com certificado via `DATABASE_CERT`, `start.py` + `squarecloud.app` + `squarecloud.ignore`, envio pelo Resend. **A confirmar no primeiro envio:** versão do Python da Square Cloud e o cabeçalho do IP. **Pendente:** decisões com o dono (domínio, titular das contas), contratação e as etapas 2 a 6 |
| 13 | ⏳ Período experimental de sete dias | Sistema em produção com o barbeiro. Ao fim do período, feedback registrado e decisão de continuidade tomada |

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

## 4. Recuperação de senha (pendente antes da produção)

O fluxo está pronto (ver [SECURITY.md](SECURITY.md)), com envio pelo Resend implementado em `app/mailer.py`. Falta criar a conta no Resend, verificar o domínio e configurar `RESEND_API_KEY` e `MAIL_FROM` (DEPLOYMENT, Etapa 5).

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
