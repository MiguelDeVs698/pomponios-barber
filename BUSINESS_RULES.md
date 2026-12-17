# Regras de negócio

## Catálogo e expediente

| Serviço | Preço | Duração |
|---|---:|---:|
| Corte de cabelo | R$ 25,00 | 40 min |
| Sobrancelha | R$ 5,00 | 5 min |
| Bigode e cavanhaque | R$ 5,00 | 5 min |
| Barba completa | R$ 10,00 | 7 min |

O expediente inicial é diário, das 09h às 21h. A primeira opção é a abertura e as demais avançam de cinco em cinco minutos. A duração real é a soma dos itens. O intervalo adicional começa em zero. Quando configurado, ele ocupa tempo após o atendimento, inclusive para verificar bloqueios e a separação entre reservas. O expediente limita o atendimento. Uma pausa de limpeza pode terminar depois do fechamento.

## Reserva e disponibilidade

Clientes podem solicitar do dia atual até D+14 inclusive, sempre com pelo menos 2 horas de antecedência do início (mudança pedida pelo barbeiro em 17/12/2026; antes era de amanhã até D+14). O barbeiro pode registrar atendimentos confirmados para um cliente cadastrado em qualquer horário futuro dentro do expediente, inclusive no dia atual. A criação manual tolera horários fora da grade. A API recalcula os totais com o catálogo ativo e verifica o intervalo inteiro, do início incluído ao término excluído. Bloqueios e alterações de expediente que conflitam com pedidos ou atendimentos futuros retornam os identificadores para resolução explícita no painel.

| Estado | Destinos permitidos |
|---|---|
| Pendente | Confirmado, recusado, cancelado |
| Confirmado | Cancelado, concluído, não compareceu |
| Recusado, cancelado, concluído, não compareceu | Estados finais |

A criação comum é pendente e reserva o horário imediatamente, sem expiração automática. A recusa e o cancelamento liberam o horário. Clientes só podem cancelar reservas próprias e futuras. Aprovações são anteriores ao início. Conclusão e ausência são registradas pelo barbeiro após o término previsto.

## Reagendamento

O novo pedido preserva serviços, preços e durações do original. Enquanto o pedido está pendente, os dois horários ocupam a agenda. O novo intervalo precisa estar livre, incluindo o intervalo original como indisponível. Aprovar cancela o original e confirma o novo em uma única transação. Recusar libera o novo intervalo. Encerrar o original também encerra um pedido de mudança ainda pendente. A auditoria registra o autor e os estados de cada alteração.

O piloto de sete dias é um acordo operacional. O acesso continua funcionando normalmente após esse período.
