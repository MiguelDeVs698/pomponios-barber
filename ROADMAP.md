# Funcionalidades futuras

## Estado atual e próxima etapa

O redesign da Fase 2 aplica a identidade oficial em preto, branco, marfim e detalhes dourados ao site público, ao cadastro, à área do cliente e ao painel do barbeiro. A página usa as três fotografias e os dois vídeos da barbearia. Os originais foram preservados. Os retratos, a marca e as capas dos vídeos têm versões WebP para uso no site.

A numeração dos arquivos difere das descrições do briefing. O retrato frontal com a tesoura está em `barbeiro3.jpeg` e aparece na abertura. O retrato de braços cruzados está em `barbeiro2.jpeg` e aparece em “Conheça seu barbeiro”. O perfil com a tesoura está em `barbeiro1.jpeg` e aparece em “Cuidado no acabamento”. Os dois vídeos usam a extensão original `.mp4.mp4` e são carregados sob demanda.

A validação final passou com 37 testes, incluindo PostgreSQL e Chrome. No navegador, foram conferidos o fluxo de cadastro e aprovação, a agenda administrativa sem filtro de status, as mídias e a largura da página pública de 360 a 1920 px.

O backend, as APIs e as regras de agendamento do MVP continuam a fornecer serviços, horários, autenticação e reservas. A próxima etapa é a validação do visual pelo proprietário e a configuração dos contatos oficiais. O banco local ainda não tem número comercial de WhatsApp, perfil do Instagram ou texto de contato para exibição.

## WhatsApp Cloud API

O MVP tem notificações persistentes, links `wa.me` com mensagem preenchida e um contrato Python para um adaptador oficial. Para habilitar envio automático, configurar uma conta empresarial compatível, número autorizado, consentimento, templates aprovados quando exigidos, webhooks autenticados e segredos de ambiente. Avaliar cobranças e implementar fila durável com tentativas, idempotência e monitoramento de entrega. Lembretes devem ser programados aproximadamente duas horas antes do atendimento confirmado e descartados se a reserva for cancelada ou alterada.

## Recuperação de senha

Selecionar um provedor de e-mail e configurar tokens de uso único, expiração, limites e auditoria. Na versão atual, o cliente autenticado pode alterar a senha pelo perfil.

## Planos mensais da barbearia

| Plano | Valor mensal |
|---|---:|
| Corte | R$ 74,90 |
| Corte + sobrancelha | R$ 89,90 |
| Corte + bigode e cavanhaque | R$ 89,90 |
| Corte + barba completa | R$ 84,90 |
| Corte + bigode e cavanhaque + sobrancelha | R$ 104,90 |
| Corte + barba completa + sobrancelha | R$ 119,90 |

Requisitos levantados para avaliar após o piloto: validade de um mês, uso inicialmente sem limite, pagamento em Pix, dinheiro ou cartão e renovação manual. Limites configuráveis ficam para avaliação futura. O MVP trabalha com agendamentos avulsos.
