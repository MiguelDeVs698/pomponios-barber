# Dia do lançamento: tudo num dia só, ao lado do barbeiro

Plano para fazer, **num único dia na barbearia**, a conversa, a contratação, a publicação e o treinamento. O desenvolvedor diz **"iniciar o dia do lançamento"** e o Claude Code conduz as partes abaixo, na ordem, uma de cada vez, avisando sempre o que precisa do barbeiro e o que o desenvolvedor faz sozinho.

O passo a passo técnico de cada parte está no [DEPLOYMENT.md](DEPLOYMENT.md). Este documento diz **a ordem do dia** e **quando o barbeiro precisa estar do lado**.

> Duração estimada: **5 a 6 horas**. Reserve uma manhã ou uma tarde inteira num dia de pouco movimento. O barbeiro só precisa parar de verdade nas partes marcadas com 🧔 (cerca de 2 horas no total: conversa, conta no painel e treinamento). No resto, ele pode atender enquanto o desenvolvedor trabalha.

## Antes de sair de casa (na véspera)

- [ ] `git push` feito: tudo enviado ao GitHub.
- [ ] Testes passando (o Claude roda a suíte num banco temporário).
- [ ] Notebook carregado, com o carregador.
- [ ] Celular com dados móveis (4G/5G): serve de internet reserva (roteador) e é **necessário** para descobrir o cabeçalho do IP.
- [ ] **R$ 85** disponíveis no Pix: R$ 44,99 da Square Cloud + cerca de R$ 40 do domínio.
- [ ] **Seu** documento com CPF e **seu** celular (códigos de confirmação): o domínio e as contas ficam no seu nome (ver "O que explicar ao Kauã").
- [ ] Combinado com o Kauã: ele traz o **celular dele** (para entrar no painel) e, se possível, o **pai** dele vem ou fica disponível por telefone (responsável pelos dados e autorização do texto com nome e idade).
- [ ] Se a barbearia não tiver Wi-Fi bom, conte com o roteador do celular.

## O que explicar ao Kauã (ler para ele no início da conversa)

Decisões de 04/12/2026, porque o Kauã tem 17 anos. O desenvolvedor tem 18 e assume a titularidade. (Não é orientação jurídica; em dúvida, consultar alguém da área.)

1. **O endereço do site (domínio) e as contas ficam no nome do desenvolvedor.** Menor de idade não pode fechar esses contratos sozinho. O endereço continua sendo **da barbearia**.
2. **Transferência depois:** quando o Kauã fizer 18 anos (ou se a barbearia tiver CNPJ), o domínio pode ser transferido para ele pelo processo do Registro.br.
3. **Combinado por escrito:** no mesmo dia, o desenvolvedor manda pelo WhatsApp (texto pronto no roteiro, pergunta H2) e o Kauã responde confirmando. Isso protege os dois.
4. **Responsável pelos dados dos clientes (LGPD):** escolher entre o desenvolvedor, o pai do Kauã ou um CNPJ (pergunta F1). Quem for escolhido recebe os pedidos dos clientes para ver, corrigir ou apagar os dados, responde por eles e aparece na página de privacidade.
5. **Nome e idade no site:** a história dele já está no site com "tenho 17 anos". Confirmar que ele **e o pai** concordam, e se prefere trocar por "comecei aos 14 anos" (a idade fica desatualizada no aniversário).
6. **Custos:** o teste de 7 dias é por conta do desenvolvedor (cerca de R$ 85). Se continuar: R$ 44,99/mês + cerca de R$ 40/ano (pergunta H3).

## Parte 1. 🧔 Conversa (cerca de 1 hora)

O Claude conduz o [ROTEIRO_BARBEIRO.md](ROTEIRO_BARBEIRO.md), blocos A a J, uma pergunta por vez. As respostas ficam em `C:\dev\respostas-barbeiro-AAAA-MM-DD.md`, fora do repositório.

**Comece pelo Bloco H** (nome do domínio, CPF ou CNPJ, e-mail das contas): o domínio demora algumas horas para funcionar, então quanto antes for registrado, melhor. Depois volte ao Bloco A e siga a ordem.

## Parte 2. Domínio no seu nome (cerca de 15 minutos, logo depois do Bloco H)

[DEPLOYMENT.md](DEPLOYMENT.md), Etapa 2. **No nome do desenvolvedor**, com o seu CPF, o seu e-mail e a verificação em duas etapas no **seu** celular. O Kauã só precisa ter escolhido o nome (H1). Pague por Pix e mande a mensagem do "combinado por escrito" (H2). O registro pode levar de minutos a algumas horas para ficar ativo: siga a conversa enquanto isso.

## Parte 3. Square Cloud (cerca de 1h30, o desenvolvedor sozinho)

[DEPLOYMENT.md](DEPLOYMENT.md), Etapa 3, passos 1 a 9. A conta da Square Cloud pode ficar no nome do desenvolvedor, que paga o teste.

1. Criar a conta, contratar o Standard (Pix), criar o banco e copiar o certificado.
2. **Aplicar as respostas da conversa no site** (contatos, rodapé, **responsável pelos dados na página de privacidade** (F1), prazos de guarda (F3, F4), idade na história (G0), ajustes de visual pedidos no Bloco G). O Claude mostra o que vai mudar, **o desenvolvedor autoriza na hora**, o Claude altera, roda os testes e faz o commit.
3. Gerar o pacote com `git archive`, enviar e configurar as variáveis.
4. Conferir `/health/ready`.
5. Descobrir o cabeçalho do IP com o celular **fora do Wi-Fi**, configurar `CLIENT_IP_HEADER` e desligar `DIAGNOSTICO_IP`. **Se isso não funcionar, o site não abre para clientes hoje** (ver "Se algo der errado").

## Parte 4. 🧔 Conta dele no painel e dados da barbearia (cerca de 30 minutos)

1. [DEPLOYMENT.md](DEPLOYMENT.md), Etapa 3, passo 10: o desenvolvedor roda o comando e **o barbeiro digita a própria senha** (12 caracteres ou mais; ninguém mais fica sabendo).
2. Ele entra no painel pelo celular dele. Juntos, conferem e ajustam **serviços, preços, durações e horários** com as respostas dos Blocos B e C.

## Parte 5. Ligar o domínio e o e-mail (cerca de 45 minutos + espera, o desenvolvedor sozinho)

[DEPLOYMENT.md](DEPLOYMENT.md), Etapas 4 e 5. Os registros de DNS são criados **na sua conta do Registro.br** (o Kauã não precisa participar).

Depois é esperar a propagação (minutos a algumas horas). Enquanto isso, siga para a Parte 6 pelo endereço `squareweb.app`.

## Parte 6. 🧔 Treinamento e teste completo (cerca de 30 minutos)

Com o celular do desenvolvedor como "cliente" e o do barbeiro no painel:

1. Cliente cria conta e pede um horário.
2. Barbeiro vê o pedido no painel e **aprova**. Faça também uma **recusa** e um **reagendamento**.
3. Cliente vê a notificação. Teste o cancelamento.
4. Mostre ao barbeiro onde ficam os pedidos novos e combine os horários em que ele vai olhar o painel (Bloco E).
5. Apague os agendamentos de teste.

## Parte 7. Lançamento

**Se o domínio já estiver funcionando** (abre com cadeado no navegador):
1. Trocar `APP_ORIGIN` para o domínio e reiniciar (Etapa 4, passo 4).
2. Testar "Esqueci minha senha" com o e-mail do desenvolvedor (Etapa 5, passo 5).
3. Abrir o site pelo domínio no celular e fazer um agendamento de ponta a ponta.
4. 🧔 O barbeiro divulga o link (status do WhatsApp, Instagram), como combinado no Bloco J.

**Se o domínio ainda não estiver funcionando**: tudo que precisa do barbeiro já está feito. **Não divulgue o endereço `squareweb.app`** (ele mudaria depois). Em casa, quando o domínio funcionar, o desenvolvedor faz os passos 1 a 3 sozinho e manda o link para o barbeiro divulgar.

## Se algo der errado

| Problema | O que fazer |
|---|---|
| Sem internet boa na barbearia | Use o roteador do celular. |
| Nome de domínio indisponível | Escolha outro com ele na hora (tenha 2 ou 3 opções da conversa). |
| Site não liga na Square Cloud | O Claude lê os logs. Se for a versão do Python ou a conexão com o banco, ele corrige, testa e você reenvia o pacote. |
| Nenhum cabeçalho traz o IP certo | **Não abra para clientes.** Faça todo o resto, pergunte ao suporte da Square Cloud (DEPLOYMENT, Etapa 3, passo 9) e lance quando houver resposta. |
| Domínio demora mais de um dia | Normal em casos raros. Lance em casa quando ficar pronto. |
| O barbeiro desistir no meio | A primeira compra da Square Cloud tem reembolso integral em até 7 dias (finance@squarecloud.app). O domínio não é reembolsável. |

## Fim do dia

- [ ] Respostas salvas fora do repositório.
- [ ] Mensagem do "combinado por escrito" do domínio enviada e confirmada pelo Kauã (guarde uma captura).
- [ ] Barbeiro com a senha dele e sabendo abrir o painel.
- [ ] `DIAGNOSTICO_IP` desligado.
- [ ] Nenhum segredo no chat, em capturas de tela ou no repositório; `certificate.pem` apagado da pasta Downloads.
- [ ] Data de fim do teste de 7 dias anotada e o vencimento da Square Cloud na agenda (pelo Pix, não renova sozinho).
- [ ] No dia seguinte: conferir que apareceu a cópia automática do banco (aba Snapshots).
