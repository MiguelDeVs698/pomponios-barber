# Implantação e manutenção

## Publicação futura

- Configure PostgreSQL persistente e um processo Uvicorn atrás de um proxy HTTPS. Um único serviço serve tanto o frontend quanto a API.
- Configure os segredos no provedor. Use `APP_ENV=production` e `APP_ORIGIN` exatamente igual à origem HTTPS pública, sem caminho.
- Use TLS para uma conexão remota com PostgreSQL. Configure a política de conexão e CA requeridas pelo provedor.
- Instale `requirements.txt`. Execute `python -m alembic upgrade head` e `python -m app.cli seed` como etapa única antes de iniciar os processos.
- Crie o primeiro administrador em um terminal privado. Inicie o serviço com `python -m uvicorn main:app --host 0.0.0.0 --port PORTA --no-access-log`, substituindo PORTA.
- Atrás de um proxy, configure `CLIENT_IP_HEADER` com o cabeçalho em que o proxy grava o IP real do cliente e que ele não deixa o cliente forjar (na Render, `True-Client-IP`). Esse IP é usado nos limites de cadastro, login e recuperação de senha.
- Configure `/health/live` para checar o processo e `/health/ready` para checar a conexão e a inicialização do banco.
- Monitore falhas HTTP, disponibilidade e uso de disco/conexões. Configure alertas privados e retenção de logs compatível com o piloto.
- Execute `python -m app.cli clean-sessions` periodicamente para remover sessões e contadores expirados.

## Passo a passo escolhido: Render + Registro.br + Resend

Decisão de 04/12/2026: hospedar o site e o banco na Render, registrar o domínio no Registro.br e enviar e-mails pelo Resend (plano gratuito). **Nada foi contratado ainda.** Custo estimado: cerca de US$ 13/mês (site Starter + PostgreSQL Basic) + cerca de R$ 40/ano de domínio. Confira os preços nas páginas oficiais no dia da contratação. As telas dos serviços mudam com o tempo; onde este guia diz "confira na tela", siga o que o serviço mostrar.

### Custo do piloto de 7 dias (estimativa de 04/12/2026, pago pelo desenvolvedor)
A Render cobra os planos pagos **proporcionalmente, por segundo de uso**. Contando cerca de 10 dias de serviço (3 de preparação + 7 de piloto): US$ 13 × 10/30 ≈ **US$ 4,50**, ou cerca de **R$ 30** (dólar a ~R$ 5,70, IOF de 3,5% e margem para o câmbio do cartão). Com o domínio (R$ 40 por 1 ano, sem opção mais curta), o piloto sai por cerca de **R$ 70**. Se o piloto não continuar, **apague o site e o banco na Render** para parar a cobrança (faça antes um backup). Continuar custa cerca de R$ 80/mês + R$ 40/ano. O plano gratuito da Render não serve para clientes reais: o site "dorme" após 15 minutos sem acesso (cerca de 1 minuto para acordar) e o banco gratuito não tem backup e expira em 30 dias.

### Etapa 0. Decisões com o dono da barbearia (antes de tudo)
1. **Nome do domínio** (ex.: `pomponiosbarber.com.br`). Pesquise a disponibilidade em registro.br.
2. **Titular das contas:** o domínio fica no CPF ou CNPJ do dono do negócio. Hospedagem e e-mail, de preferência, numa conta de e-mail do negócio, com cartão do negócio.
3. **Contatos oficiais e política de privacidade** (ROADMAP, itens 9 e 6). A política precisa informar que os dados ficam em servidores fora do Brasil (Render).

### Etapa 1. Preparação do código ✅ (04/12/2026)
- **IP real dos clientes:** na Render, o site fica atrás de um proxy e, sem ajuste, todos os clientes pareceriam vir do mesmo IP (os limites de cadastro e login bloqueariam todo mundo de uma vez). A função `client_ip()` lê o IP do cabeçalho indicado em `CLIENT_IP_HEADER` (na Render, `True-Client-IP`), aceita só um IP válido e, sem a variável, usa o IP da conexão. O `X-Forwarded-For` não é usado porque, segundo relatos da comunidade, o proxy da Render não remove o valor enviado pelo cliente, que poderia forjar IPs para escapar dos limites.
- **Envio pelo Resend** em `app/mailer.py`, pela API HTTP com a biblioteca padrão do Python (sem dependência nova), usando `RESEND_API_KEY` e `MAIL_FROM`. Se o envio falhar, a resposta ao cliente não muda e o erro vai para o log sem o e-mail.
- **Render:** `.python-version` fixa o Python 3.14 (a mesma série do ambiente local), e o `DATABASE_URL` pode ser colado no formato da Render (`postgresql://` ou `postgres://`); o sistema converte para o driver psycopg sozinho.
- Ainda com autorização: merge na `main` perto do lançamento.

### Etapa 2. Domínio no Registro.br
1. Crie a conta em registro.br com o CPF/CNPJ do titular e ative a verificação em duas etapas.
2. Registre o domínio (cerca de R$ 40/ano) e pague o boleto ou Pix.
3. Deixe a renovação anotada na agenda do dono: domínio vencido derruba o site e os e-mails.
4. Ainda não mexa no DNS; os valores vêm da Render (Etapa 4) e do Resend (Etapa 5).

### Etapa 3. Banco e site na Render
1. Crie a conta na Render (de preferência entrando com o GitHub do projeto) e ative a verificação em duas etapas.
2. **Banco:** crie um PostgreSQL no plano Basic, na região mais próxima do Brasil disponível (confira na tela; prefira os EUA, costa leste). Anote a **Internal Database URL**.
3. **Site:** crie um Web Service ligado ao repositório `pomponios-barber`, branch `main`, **na mesma região do banco**, plano Starter.
4. **Comandos:**
   - Build: `pip install -r requirements.txt`
   - Pré-deploy: `python -m alembic upgrade head && python -m app.cli seed`
   - Início: `python -m uvicorn main:app --host 0.0.0.0 --port $PORT --no-access-log`
   - Health check: `/health/ready`
   - Python: lido do arquivo `.python-version` (não é preciso configurar `PYTHON_VERSION`).
5. **Variáveis de ambiente** (aba Environment; nunca no repositório):

   | Variável | Valor |
   |---|---|
   | `DATABASE_URL` | a Internal Database URL, colada como a Render mostra |
   | `APP_ENV` | `production` |
   | `APP_ORIGIN` | `https://seu-dominio.com.br` (sem barra no fim). Antes do domínio, use o endereço `https://...onrender.com` da Render |
   | `CLIENT_IP_HEADER` | `True-Client-IP` |
   | `RESEND_API_KEY` | chave da Etapa 5 |
   | `MAIL_FROM` | `Pomponios Barber <nao-responda@seu-dominio.com.br>` (Etapa 5) |

6. Faça o primeiro deploy e acompanhe os logs. Abra `https://...onrender.com/health/ready`: tem que responder `{"status":"ready"}`.
7. **Confira o IP dos clientes:** abra o site, entre numa conta e veja os logs da Render. Se aparecer o aviso `CLIENT_IP_HEADER=True-Client-IP configurado, mas a requisição chegou sem um IP válido`, a Render não está enviando esse cabeçalho: **não abra o site para clientes** e revise a configuração (o cabeçalho de IP, o `CLIENT_IP_HEADER` e o código) antes de seguir. Sem o aviso, está funcionando.
8. **Crie o administrador (barbeiro)** pelo Shell do serviço na Render: `python -m app.cli admin`. A senha é digitada ali, nunca enviada por chat ou e-mail.

### Etapa 4. Ligar o domínio ao site
1. Na Render, em Custom Domains, adicione `seu-dominio.com.br` e `www.seu-dominio.com.br`. A Render mostra os registros de DNS necessários.
2. No Registro.br, no DNS do domínio (modo avançado), crie exatamente os registros que a Render mostrou.
3. Aguarde a propagação (de minutos a algumas horas). A Render emite o certificado HTTPS sozinha.
4. Troque `APP_ORIGIN` para `https://seu-dominio.com.br` e faça novo deploy. Se `APP_ORIGIN` não for exatamente o endereço que aparece no navegador, todas as gravações (login, agendamento) são recusadas com "Origem da operação não autorizada".

### Etapa 5. E-mail pelo Resend
1. Crie a conta no Resend (plano gratuito: 3.000 e-mails/mês, 100/dia) com verificação em duas etapas.
2. Adicione o domínio. O Resend mostra registros DNS (SPF e DKIM) que provam que você é dono do domínio; crie-os no Registro.br e aguarde a verificação.
3. Gere uma chave de API com permissão só de envio e cole em `RESEND_API_KEY` na Render. A chave não vai para o chat, o código ou o `.env` versionado.
4. Em `MAIL_FROM`, use um endereço do domínio verificado, por exemplo `Pomponios Barber <nao-responda@seu-dominio.com.br>`. O endereço não precisa existir como caixa de entrada.
5. Teste "Esqueci minha senha" com o seu e-mail e confira a chegada (veja também a caixa de spam).

### Etapa 6. Antes de abrir para clientes
- Percorra no celular, no endereço final: cadastro, agendamento, aprovação, recusa, cancelamento, reagendamento, notificações e recuperação de senha.
- Confirme serviços, preços, duração, expediente e contatos com o dono no painel.
- **Backups:** confirme na tela da Render a rotina de backup do PostgreSQL do plano contratado e teste uma restauração. O `app.backup` pode, além disso, gerar cópias criptografadas a partir do seu computador, usando a External Database URL (com o `pg_dump` local na mesma versão ou mais nova que a do servidor).
- Marque os itens da seção "Antes do piloto" abaixo.

### Depois do lançamento
- **Atualizar o site:** cada merge na `main` gera um deploy automático na Render; as migrações rodam no pré-deploy. Antes de mudanças no banco, faça backup.
- **Acompanhar:** logs e alertas da Render; o `/health/ready` deve continuar respondendo.
- **Pagar em dia:** Render (mensal, em dólar) e domínio (anual).

## Backups e atualizações

Use as credenciais de administração do banco por mecanismo privado do PostgreSQL, com o destino armazenado de forma criptografada e acesso restrito.

```powershell
pg_dump -h HOST -U USUARIO -d BANCO -Fc -f pomponios.dump
pg_restore -h HOST -U USUARIO -d BANCO_VAZIO --no-owner --exit-on-error pomponios.dump
```

O módulo `app/backup.py` automatiza isso: `python -m app.backup criar` faz o `pg_dump`, confere o arquivo, grava uma cópia local e uma cópia externa criptografada (scrypt + Fernet, senha em `BACKUP_PASSPHRASE`) e apaga só os backups automáticos mais antigos (padrão `pomponios-AAAAMMDD-HHMMSS.dump[.enc]`). `python -m app.backup verificar [ARQUIVO]` restaura num PostgreSQL temporário, mostra as contagens e apaga a cópia. Localmente, `desligar.ps1` roda o backup antes de desligar o banco. Em produção, use também o backup do provedor e agende o `criar` (cron ou equivalente), configurando `BACKUP_DIR`, `BACKUP_OFFSITE_DIR` e `PG_BIN`.

Restaure em um banco separado para validar o arquivo e o plano de recuperação. Para atualizar, registre a versão atual, faça backup, teste a migração numa cópia e rode o conjunto de testes. Em produção, pause gravações durante mudanças incompatíveis, aplique migrações, suba a versão e valide os fluxos principais. A migração inicial tem downgrade destrutivo e serve para bancos descartáveis.

## Custos

Execução e testes locais usam ferramentas gratuitas e orçamento de R$ 0, excluídos computador e internet já disponíveis. Uma publicação depende de cotação do processo web, PostgreSQL, backups e eventual domínio. Hospedagem com plano gratuito pode ser avaliada para o piloto, sujeita às cotas, suspensão, retenção e disponibilidade contratadas. Reserve custos de WhatsApp apenas se o envio automático for contratado. Por enquanto, o envio é feito manualmente pelo barbeiro.


Como referência, o exemplo publicado pelo Render em julho de 2026 estimava cerca de **US$ 13/mês** pelo processo web sempre disponível e o PostgreSQL básico, antes de tráfego adicional, armazenamento, domínio e impostos. Confira a cotação vigente antes de tomar uma decisão. [Exemplo de custos do Render](https://render.com/articles/how-much-does-cloud-application-hosting-cost-for-small-businesses).

## Antes do piloto

- [ ] Autorizar explicitamente a publicação e confirmar HTTPS e a origem.
- [ ] Conferir backup e restauração, monitoramento e canais de suporte.
- [ ] Revisar dependências e controles de acesso e testar com contas separadas.
- [ ] Revisar a política de privacidade e decidir retenção e atendimento aos titulares.
- [ ] Confirmar serviços, duração, valores, expediente e dados públicos com o proprietário.
- [ ] Percorrer no celular cadastro, reserva, autorização, cancelamento e reagendamento.
