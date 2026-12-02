# Funcionalidades futuras

## Estado atual e próxima etapa

O MVP está funcional localmente. A suíte completa da entrega passou com 30 testes, incluindo integração com PostgreSQL e o fluxo de agendamento e aprovação no navegador. Na etapa de testes manuais, o cadastro foi ajustado para aceitar WhatsApp com DDD, com ou sem +55. Após o ajuste, 19 testes unitários passaram e a validação foi conferida no servidor local.

A próxima etapa será o refinamento visual do site público, da área do cliente e do painel administrativo, após recebermos do proprietário as cores, a logo e as fotografias oficiais. Até lá, a aplicação usa a identidade tipográfica provisória.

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
