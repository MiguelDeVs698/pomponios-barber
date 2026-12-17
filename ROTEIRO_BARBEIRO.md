# Roteiro da conversa com o barbeiro

Usado quando o desenvolvedor disser **"iniciar a sessão de conversa"**. O desenvolvedor está na frente do barbeiro e lê as perguntas para ele.

## Como o Claude conduz

1. Fazer **uma pergunta por vez**, na ordem abaixo, e esperar a resposta antes de seguir.
2. Mostrar junto de cada pergunta:
   - **O que está no sistema hoje** (quando houver).
   - **"Se ele ficar confuso"**: uma explicação curta, em linguagem do dia a dia, sem termos técnicos, que o desenvolvedor pode ler em voz alta.
3. Se a resposta for vaga, pedir um exemplo ou oferecer as opções da pergunta. Se ele não souber na hora, marcar **"pendente"** e seguir.
4. Não sugerir valores comerciais (preços, prazos) como se fossem fatos: só registrar o que ele decidir. Recomendações aparecem como sugestão, identificadas como tal.
5. A cada bloco concluído, salvar as respostas no arquivo local `C:\dev\respostas-barbeiro-AAAA-MM-DD.md`, **fora do repositório** (tem dados pessoais e comerciais; nunca versionar).
6. No fim: ler o resumo de todas as respostas para ele confirmar, listar as pendências e só então propor as mudanças no sistema e nos documentos. **Nada é alterado no sistema sem autorização do desenvolvedor.**
7. Nunca pedir senhas. A senha do painel é criada por ele, sozinho, no dia da publicação.

Antes da primeira pergunta, o Claude confere em [BUSINESS_RULES.md](BUSINESS_RULES.md) se os valores "hoje" abaixo continuam iguais.

---

## Abertura (o desenvolvedor lê para ele)

> "Vou te fazer umas perguntas para deixar o site com as suas informações e do seu jeito. Leva uns 20 a 30 minutos. Se não souber alguma, a gente marca para depois. Nada vai para o ar sem você aprovar."

---

## Bloco A. Contatos que aparecem no site

**A1. Qual é o número do WhatsApp da barbearia, com DDD?**
- Hoje: não configurado.
- Se ele ficar confuso: "É o número que vai aparecer no botão 'Falar no WhatsApp' do site. O cliente toca e abre uma conversa com você."

**A2. Qual é o @ do Instagram da barbearia?**
- Hoje: não configurado.
- Se ele ficar confuso: "O site vai ter um botão que leva direto para o seu Instagram, para o cliente ver seus trabalhos."

**A3. Que frase de contato você quer no rodapé do site?** (ex.: "Atendimento com hora marcada, no bairro X")
- Hoje: não configurado.
- Se ele ficar confuso: "É um texto curto que fica no final da página, com o jeito de falar com você."

**A4. O endereço completo deve aparecer no site?**
- Opções: (a) só o bairro no site, e o endereço exato você manda pelo WhatsApp depois de confirmar o horário; (b) endereço completo no site.
- Sugestão: (a), porque o atendimento é na sua casa e qualquer pessoa na internet veria o endereço.
- Se ele ficar confuso: "O site é público, qualquer um vê. Mostrar só o bairro protege a sua casa; o cliente confirmado recebe o endereço por mensagem."

---

## Bloco B. Serviços, preços e durações

**B1. Esses serviços, preços e tempos estão certos?**

| Serviço | Preço hoje | Duração hoje |
|---|---:|---:|
| Corte de cabelo | R$ 25,00 | 40 min |
| Sobrancelha | R$ 5,00 | 5 min |
| Bigode e cavanhaque | R$ 5,00 | 5 min |
| Barba completa | R$ 10,00 | 7 min |

- Se ele ficar confuso: "O tempo de cada serviço é o que o site usa para encaixar os horários. Se o corte leva 40 minutos, o próximo cliente só pode marcar 40 minutos depois. Se o tempo estiver menor que o real, você vai atrasar; se estiver maior, vai sobrar buraco na agenda."

**B2. Falta algum serviço ou tem algum que você não faz mais?**
- Se ele ficar confuso: "Por exemplo: pigmentação, luzes, corte infantil, sobrancelha na navalha. Tudo que o cliente pode escolher na hora de marcar."

---

## Bloco C. Horário de atendimento

**C1. Em quais dias da semana você atende, e em qual horário em cada dia?**
- Hoje: todos os dias, das 9h às 21h.
- Se ele ficar confuso: "O site só oferece horários dentro desse período. Se você não atende domingo, por exemplo, o domingo some da agenda."

**C2. Você tem horário fixo de almoço ou pausa?** Se sim, em quais dias e horários?
- Hoje: nenhuma pausa.
- Se ele ficar confuso: "Se você almoça todo dia do meio-dia à uma, a gente bloqueia esse horário e o site deixa de oferecê-lo para os clientes."
- Atenção: o sistema ainda **não tem pausa fixa por dia da semana**. O almoço é feito com bloqueios na agenda, criados dia a dia pelo painel ou em lote por script (ver ROADMAP).

**C3. Quer um intervalo entre um cliente e outro (para limpar, descansar)?** Quantos minutos?
- Hoje: zero (um cliente logo depois do outro).
- Se ele ficar confuso: "Com 10 minutos, por exemplo, se um corte termina às 10h, o próximo só pode começar às 10h10."

---

## Bloco D. Regras de agendamento

**D1. O cliente pode marcar com quanta antecedência?**
- Hoje (desde 17/12/2026): do dia atual até 14 dias para frente, com pelo menos 2 horas de antecedência.
- Se ele ficar confuso: "Hoje o cliente escolhe um dia entre hoje e daqui a duas semanas, sempre pelo menos 2 horas antes do horário. Você prefere assim, ou quer mudar a antecedência ou abrir mais dias?"

**D2. Você quer aprovar cada pedido antes de confirmar?**
- Hoje: sim. Todo pedido chega como "pendente" e só vira "confirmado" quando você aprova no painel. Enquanto isso, o horário fica reservado e o pedido não vence sozinho.
- Se ele ficar confuso: "É como receber um pedido de horário por mensagem e responder 'pode vir'. Ninguém marca direto sem você ver."

**D3. O cliente pode cancelar até quando?**
- Hoje: a qualquer momento antes do horário, sem prazo mínimo.
- Se ele ficar confuso: "Você quer exigir que o cliente cancele com algumas horas de antecedência, ou pode cancelar até em cima da hora?"

---

## Bloco E. Como você vai ficar sabendo dos pedidos

**E1. Você topa abrir o painel algumas vezes por dia para ver os pedidos novos?**
- Hoje: o site **não avisa no seu celular** quando chega um pedido. Os pedidos aparecem no painel; os avisos para o cliente aparecem no site, e você pode mandar mensagem pelo botão de WhatsApp de cada reserva.
- Se ele ficar confuso: "O aviso automático no WhatsApp existe, mas é um serviço pago do próprio WhatsApp e ficou para depois do teste. Por enquanto, é como checar uma caixa de pedidos: você entra no painel e vê quem pediu horário."

**E2. Em que horários do dia você consegue olhar o painel?** (para combinar com os clientes quanto tempo eles esperam a resposta)

---

## Bloco F. Privacidade dos clientes (exigido por lei, a LGPD)

**F1. Quem fica como responsável pelos dados dos clientes?** O Kauã tem 17 anos, então precisa ser um maior de idade ou uma empresa. Opções:
- **o desenvolvedor** (já é o titular do domínio): os pedidos dos clientes sobre os dados chegam a ele, e ele responde por eles;
- **o pai do Kauã** (nome completo): fica responsável e recebe esses pedidos;
- **um CNPJ da barbearia**, se existir (nome e CNPJ).
- O nome escolhido aparece na página de privacidade do site.
- Se ele ficar confuso: "A lei de proteção de dados obriga o site a dizer quem cuida das informações dos clientes, como nome, telefone e e-mail. Como você ainda tem 17 anos, precisa ser um adulto ou uma empresa."

**F2. Qual contato o cliente usa para pedir para ver, corrigir ou apagar os dados dele?** (WhatsApp ou e-mail)
- Se ele ficar confuso: "Se um cliente quiser que você apague o cadastro dele, para onde ele manda o pedido?"

**F3. Por quanto tempo guardar o cadastro de quem parou de usar o site?**
- Sugestão para discutir (decisão dele): apagar contas sem uso há 2 anos.
- Se ele ficar confuso: "A lei pede que a gente não guarde dados para sempre sem motivo. Se alguém não marca nada há muito tempo, depois de quanto tempo o cadastro pode ser apagado?"

**F4. E o histórico de atendimentos (quem cortou, quando, quanto pagou), guardar por quanto tempo?**
- Se ele ficar confuso: "É o registro dos atendimentos. Pode servir para você controlar o movimento; quanto tempo você quer manter?"

**F5. Você concorda com estes avisos na política de privacidade?**
- Os dados ficam guardados num servidor da **Square Cloud** (empresa brasileira; o país dos servidores será confirmado com ela antes de publicar).
- O e-mail de recuperação de senha é enviado por uma empresa de e-mails (Resend).
- O pedido de exclusão do cadastro é feito pelo contato e você (ou o desenvolvedor) apaga manualmente.
- Se ele ficar confuso: "É só ser transparente com o cliente sobre onde os dados ficam e quem ajuda a enviar os e-mails."

---

## Bloco G. Fotos, vídeos e visual

**G0. A sua história no site.** Ler para ele o texto que já está em "Conheça seu barbeiro" (com nome e idade). Perguntar:
- Você e seu pai estão de acordo em mostrar seu nome e sua idade no site?
- Quer manter "tenho 17 anos" (vai precisar trocar no seu aniversário) ou prefere só "comecei aos 14 anos"?
- Se ele ficar confuso: "O site é público, qualquer pessoa lê. Como você é menor de idade, é bom o seu pai concordar também."

**G1. Você autoriza usar no site as fotos e os vídeos seus e do seu espaço que já estão lá?**
- Se ele ficar confuso: "Como aparece o seu rosto, preciso da sua autorização para deixar público na internet."

**G2. (Mostrar o site no computador.) O que você quer mudar no visual ou nos textos?**
- Anotar cada pedido de mudança separadamente.

---

## Bloco H. Publicação e custos

**H1. Qual nome você quer para o endereço do site?** (ex.: `pomponiosbarber.com.br`)
- Se ele ficar confuso: "É o endereço que o cliente digita ou que você coloca na bio do Instagram. Precisa estar livre; a gente confere no registro.br."
- Anotar 2 ou 3 opções, em ordem de preferência.

**H2. Explicar (já decidido):** o endereço do site e as contas ficam **no nome do desenvolvedor**, porque o Kauã tem 17 anos e não pode fechar esses contratos sozinho. Quando ele fizer 18 anos (ou se a barbearia tiver um CNPJ), o endereço pode ser **transferido para ele** pelo processo de transferência do Registro.br.
- **Combinar por escrito**, numa mensagem de WhatsApp do desenvolvedor para o Kauã (e o pai, se possível), algo como: *"O domínio [endereço] é da Pomponios Barber. Ele está no meu nome só porque você ainda é menor de idade. Quando você pedir, depois dos 18 anos, eu transfiro para você."* Ele responde confirmando.
- Se ele ficar confuso: "O endereço é seu, da barbearia. Só fica no meu nome por enquanto porque a lei pede um adulto para assinar. Quando você fizer 18, eu passo para você, e deixo isso escrito para você ficar tranquilo."

**H3. Combinar o pagamento.** O desenvolvedor paga o teste de 7 dias (cerca de R$ 85, contando o endereço do site por 1 ano). Se ele decidir continuar depois do teste, quem paga a mensalidade (R$ 44,99 por mês, em reais, por Pix) e a renovação anual do endereço (cerca de R$ 40)? Confirmar os preços no dia.
- Se ele ficar confuso: "O teste é por minha conta. Se você gostar e quiser continuar, o site tem um custo mensal, como um aluguel do computador que deixa o site ligado o dia todo, e um anual pelo nome do endereço."

**H4. A barbearia tem um e-mail?** (as contas de serviço ficam no e-mail do desenvolvedor; este e-mail pode servir de contato para os clientes, ver F2)

---

## Bloco I. A conta dele no painel

**I1. Qual e-mail e qual WhatsApp você vai usar para entrar no painel?**
- Se ele ficar confuso: "O painel é a sua área para aprovar horários. Você entra com esse e-mail."

**I2. Combinar:** no dia da publicação, **ele mesmo cria a senha**, com pelo menos 8 caracteres, e não conta para ninguém (nem para o desenvolvedor).

---

## Bloco J. O teste de 7 dias

**J1. Quando você quer começar o teste com os clientes?**

**J2. Como vai avisar os clientes que agora dá para marcar pelo site?** (status do WhatsApp, Instagram, pessoalmente)

**J3. Como você vai me contar o que achou no fim dos 7 dias?** (combinar dia e forma)
- Se ele ficar confuso: "No fim da semana, a gente vê o que funcionou, o que atrapalhou e decide se continua."

---

## Encerramento

1. Ler para ele o resumo de todas as respostas e corrigir o que ele apontar.
2. Listar o que ficou **pendente** e combinar quando ele responde.
3. Agradecer e dizer o próximo passo: "Vou colocar suas informações no site e te mostro antes de publicar."
