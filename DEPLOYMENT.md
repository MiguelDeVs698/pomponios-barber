# Implantação e manutenção

## Publicação futura

- Configure PostgreSQL persistente e um processo Uvicorn atrás de um proxy HTTPS. Um único serviço serve tanto o frontend quanto a API.
- Configure os segredos no provedor. Use `APP_ENV=production` e `APP_ORIGIN` exatamente igual à origem HTTPS pública, sem caminho.
- Use TLS para uma conexão remota com PostgreSQL. Configure a política de conexão e CA requeridas pelo provedor.
- Instale `requirements.txt`. Execute `python -m alembic upgrade head` e `python -m app.cli seed` como etapa única antes de iniciar os processos.
- Crie o primeiro administrador em um terminal privado. Inicie o serviço com `python -m uvicorn main:app --host 0.0.0.0 --port PORTA --no-access-log`, substituindo PORTA.
- Atrás de um proxy, configure `CLIENT_IP_HEADER` com o cabeçalho em que o proxy grava o IP real do cliente e que ele não deixa o cliente forjar (na Square Cloud, descoberto com `DIAGNOSTICO_IP`; ver Etapa 3, passo 9). Esse IP é usado nos limites de cadastro, login e recuperação de senha.
- Configure `/health/live` para checar o processo e `/health/ready` para checar a conexão e a inicialização do banco.
- Monitore falhas HTTP, disponibilidade e uso de disco/conexões. Configure alertas privados e retenção de logs compatível com o piloto.
- Execute `python -m app.cli clean-sessions` periodicamente para remover sessões e contadores expirados.

## Passo a passo escolhido: Square Cloud + Registro.br + Cloudflare (DNS) + Resend

Decisão de 04/12/2026: hospedar o site e o banco na **Square Cloud** (empresa brasileira, painel em português, cobrança em reais por Pix ou cartão), registrar o domínio no Registro.br e enviar e-mails pelo Resend (plano gratuito). A Render, escolhida antes, foi trocada pela Square Cloud por causa do idioma e da cobrança em dólar. As telas dos serviços mudam com o tempo; onde este guia diz "confira na tela", siga o que o serviço mostrar.

**Publicado em 11–12/12/2026:** site em `https://pomponios.com.br`. Domínio no Registro.br, no nome do desenvolvedor; DNS na **Cloudflare** (plano grátis, conta do desenvolvedor), porque a Square Cloud pede um CNAME na raiz do domínio, o que o DNS do Registro.br não oferece; Square Cloud Standard; Resend verificado.

**Atualizações de 16/12/2026** (pedidos do barbeiro; pacotes em `C:\dev`):
- `pomponios-deploy-2026-12-16.zip` (commit `916f402`): vídeos do "Nosso espaço" sempre sem som. Publicado (relatado).
- `pomponios-deploy-2026-12-16-v3.zip` (commit `1393d33`, inclui o `40cd37c`): no painel, "Abrir conversa no WhatsApp" só aparece em agendamentos confirmados e abre com a mensagem de horário confirmado (data, hora e endereço).
- Banco de produção: bloqueios de almoço futuros encurtados para 12h30–13h00 com `C:\dev\almoco_13h.cmd` (relatado: deu certo).

**Atualização de 17/12/2026** (pedido do barbeiro; pacote em `C:\dev`):
- `pomponios-deploy-2026-12-17.zip` (commit `f81afb7`): o cliente pode agendar do dia atual até D+14, com pelo menos 2 horas de antecedência; o lançamento manual do barbeiro continua sem esse limite. Publicado (relatado).

### Custo
| Item | Valor | Pagamento |
|---|---:|---|
| Square Cloud, plano **Standard** (o mínimo com banco de dados e domínio próprio; 4 GB de memória: 1 GB para o banco + 512 MB para o site) | R$ 44,99/mês | Pix (avulso, sem renovação automática) ou cartão |
| Domínio `.com.br` no Registro.br | R$ 40/ano | Pix ou boleto |
| Resend (e-mail) | R$ 0 | — |
| **Piloto de 7 dias** (pago pelo desenvolvedor) | **~R$ 85** | |

A Square Cloud cobra o **mês cheio** (não é proporcional). A primeira compra da conta tem reembolso integral se pedido em até 7 dias pelo e-mail finance@squarecloud.app. Se o piloto não continuar, não renove o plano (pelo Pix ele não renova sozinho; no cartão, remova o cartão em Conta → Faturamento). Confira os preços no dia.

### Etapa 0. Decisões com o dono da barbearia (antes de tudo)
Use o [ROTEIRO_BARBEIRO.md](ROTEIRO_BARBEIRO.md) ("iniciar a sessão de conversa"): domínio, titular das contas, contatos, política de privacidade, serviços, horários e regras.

### Etapa 1. Preparação do código ✅ (04/12/2026)
- **IP real dos clientes:** a função `client_ip()` lê o IP do cabeçalho indicado em `CLIENT_IP_HEADER`, aceita só um IP válido e, sem a variável, usa o IP da conexão. A Square Cloud **não documenta** qual cabeçalho traz o IP do visitante; por isso existe o diagnóstico `DIAGNOSTICO_IP` (Etapa 3, passo 9). O `X-Forwarded-For` não é usado às cegas porque o visitante pode forjar o início dele.
- **Banco com certificado:** o PostgreSQL da Square Cloud exige TLS e um certificado de cliente. O certificado vai na variável `DATABASE_CERT` (nunca no repositório) e o site o grava num arquivo com permissão 600 ao iniciar (`app/db.py`).
- **Início:** `start.py` roda as migrações, o seed e o servidor na porta 80 (a Square Cloud não tem etapa de pré-deploy). Configuração em `squarecloud.app`; exclusões em `squarecloud.ignore`.
- **E-mail pelo Resend** em `app/mailer.py`, com `RESEND_API_KEY` e `MAIL_FROM`. Se o envio falhar, a resposta ao cliente não muda.
- O `DATABASE_URL` pode ser colado como a Square Cloud mostra (`postgresql://...`).

### Etapa 2. Domínio no Registro.br
1. Crie a conta em registro.br com o CPF/CNPJ do titular e ative a verificação em duas etapas. **Titular: o desenvolvedor** (decisão de 04/12/2026; o barbeiro tem 17 anos). Transferência para ele depois dos 18 anos, combinada por escrito (ver [DIA_DO_LANCAMENTO.md](DIA_DO_LANCAMENTO.md)).
2. Registre o domínio (cerca de R$ 40/ano) e pague por Pix ou boleto.
3. Anote a renovação na agenda do dono: domínio vencido derruba o site e os e-mails.
4. **Mova o DNS para a Cloudflare:** crie a conta (plano grátis, verificação em duas etapas), adicione o domínio e, no Registro.br, troque os servidores DNS pelos dois que a Cloudflare indicar (feito em 11/12/2026: `damon.ns.cloudflare.com` e `itzel.ns.cloudflare.com`). A ativação leva de minutos a um dia; a Cloudflare avisa por e-mail. Conferir: `Resolve-DnsName seu-dominio.com.br -Type NS`.
5. A Cloudflare cria sozinha três registros que dizem que o domínio não usa e-mail (MX `.`, TXT `v=spf1 -all` e `_dmarc` com `p=reject`). **Mantenha-os:** eles impedem e-mails falsos em nome da barbearia e não atrapalham o Resend (Etapa 5).
6. Os demais registros vêm da Square Cloud (Etapa 4) e do Resend (Etapa 5) e são criados **na Cloudflare**, não no Registro.br.

### Etapa 3. Banco e site na Square Cloud
1. Crie a conta em squarecloud.app e ative a verificação em duas etapas.
2. Contrate o plano **Standard** (Pix ou cartão).
3. **Banco:** em Databases, crie um **PostgreSQL com 1 GB** de memória. Na tela do banco:
   - copie a **URL de conexão** (tem a senha: é segredo; não cole no chat);
   - baixe o **certificado** em Connection → SSL/TLS certificate (`certificate.pem`; também é segredo).
4. **Converta o certificado para uma linha só** (o painel guarda variáveis em uma linha). No PowerShell, este comando copia o resultado direto para a área de transferência, sem mostrar na tela:
   ```powershell
   [Convert]::ToBase64String([IO.File]::ReadAllBytes("$HOME\Downloads\certificate.pem")) | Set-Clipboard
   ```
   Depois de usar (passo 7), apague o `certificate.pem` da pasta Downloads; ele pode ser baixado de novo no painel.
5. **Gere o pacote do site** (só arquivos versionados no Git, sem `.env`, `.local` ou backups):
   ```powershell
   cd C:\dev\pomponios-barber
   git archive -o C:\dev\pomponios-deploy.zip HEAD
   ```
   O envio pelo painel não lê o `squarecloud.ignore`; por isso o zip é gerado pelo `git archive`, que já deixa de fora tudo o que não é versionado. Nunca compacte a pasta do projeto inteira à mão.
6. **Crie a aplicação:** no painel, envie o `pomponios-deploy.zip`. A Square Cloud lê o `squarecloud.app` (site em `https://pomponiosbarber.squareweb.app`; se o subdomínio estiver ocupado, troque `SUBDOMAIN` no arquivo, faça commit e gere o zip de novo).
7. **Variáveis de ambiente** (Settings → Environment Variables; nunca no repositório) e reinicie a aplicação:

   | Variável | Valor |
   |---|---|
   | `APP_ENV` | `production` |
   | `APP_ORIGIN` | `https://pomponiosbarber.squareweb.app` (depois da Etapa 4, o domínio próprio). Sem barra no fim |
   | `DATABASE_URL` | a URL de conexão do passo 3, como o painel mostra |
   | `DATABASE_CERT` | o texto copiado no passo 4 (Ctrl+V) |
   | `DIAGNOSTICO_IP` | `1` (só até o passo 9) |
   | `CLIENT_IP_HEADER` | vazio por enquanto (definido no passo 9) |
   | `RESEND_API_KEY` e `MAIL_FROM` | da Etapa 5 (podem ficar para depois) |

8. Veja os logs da aplicação: as migrações rodam no início. Abra `https://pomponiosbarber.squareweb.app/health/ready`: tem que responder `{"status":"ready"}`.
9. **Descobrir o cabeçalho do IP** (com o Claude Code, antes de qualquer cliente):
   - no celular, **fora do Wi-Fi** (4G/5G), pesquise "qual meu ip" e anote o número;
   - ainda no celular, abra o site uma vez;
   - nos logs, procure a linha `DIAGNOSTICO_IP:`; ela mostra os cabeçalhos recebidos;
   - o cabeçalho certo é o que traz **exatamente o IP do celular** e que o proxy da Square Cloud não deixa o visitante forjar (o Claude Code ajuda a testar isso);
   - preencha `CLIENT_IP_HEADER` com o nome dele, **apague** `DIAGNOSTICO_IP` (o log tem IPs, que são dados pessoais) e reinicie;
   - se nenhum cabeçalho servir, **não abra o site para clientes**: pergunte ao suporte da Square Cloud "qual cabeçalho HTTP traz o IP real do visitante e se o proxy sobrescreve o X-Forwarded-For enviado pelo cliente".
   - **Resultado (11/12/2026):** `CLIENT_IP_HEADER=CF-Connecting-IP`. Testado: a Cloudflare recusa com 403 um `CF-Connecting-IP` forjado pelo visitante; o `True-Client-IP` é forjável e não deve ser usado.
10. **Crie a conta do barbeiro no painel**, do seu computador, com ele ao lado (ele digita a própria senha). No PowerShell (as variáveis valem só nesta janela e não alteram o `.env`):
    ```powershell
    cd C:\dev\pomponios-barber
    $env:DATABASE_CERT = (Get-Clipboard) -join ""   # copie antes o valor de DATABASE_CERT no painel da Square Cloud
    $env:DATABASE_URL = Read-Host "Cole a URL de conexão do banco"   # colar com o botão direito
    [bool]$env:DATABASE_URL; $env:DATABASE_URL -match '127\.0\.0\.1|localhost'; [bool]$env:DATABASE_CERT
    .\.venv\Scripts\python.exe -m app.cli admin
    ```
    **Só rode a última linha se a checagem mostrar `True`, `False`, `True`** (tem URL, não é o banco local, tem certificado). Com a URL vazia, o app cai no `.env` e grava no banco **local**. Feche a janela do PowerShell no fim.

### Tarefas manuais no banco de produção
Para qualquer script que precise da URL e do certificado do banco da Square Cloud (como os bloqueios de almoço de 12/12/2026), prefira um par de arquivos fora do repositório, em `C:\dev`:
- um `.ps1` que pede cada valor na tela, faz a checagem `True`/`False`/`True` acima e só então roda o script;
- um `.cmd` ao lado, aberto com **dois cliques**, que roda `powershell.exe -NoProfile -ExecutionPolicy Bypass -File "C:\dev\arquivo.ps1"` seguido de `pause`.

Por que o `.cmd`: no Windows 11, o "Executar com o PowerShell" do menu não libera scripts, e a política padrão do Windows os bloqueia. A janela fecha na hora, sem mostrar o erro. O `.cmd` libera só aquela janela, sem mudar a configuração do Windows.

### Etapa 4. Ligar o domínio ao site
1. Na aplicação, em **Configurações → Network**, adicione `seu-dominio.com.br` (sem `https://` e sem `www`). A Square Cloud mostra os registros de DNS necessários.
2. Na Cloudflare (**DNS → Records → Add record**), crie exatamente os registros mostrados. Em 12/12/2026 foram 4:

   | Tipo | Nome | Valor | Proxy |
   |---|---|---|---|
   | CNAME | `@` | `cname.squareweb.app` | ligado (nuvem laranja) |
   | TXT | `_cf-custom-hostname` | valor único mostrado pela Square | — |
   | TXT | `_acme-challenge` | 1º valor mostrado pela Square | — |
   | TXT | `_acme-challenge` | 2º valor mostrado pela Square (o mesmo nome repetido é normal) | — |

   Na Cloudflare, digite só a parte curta do nome; ela completa com o domínio.
3. Aguarde a propagação (em 12/12/2026, poucos minutos). O certificado HTTPS é emitido automaticamente. Teste `https://seu-dominio.com.br/health/ready`.
4. Troque `APP_ORIGIN` para `https://seu-dominio.com.br` e reinicie. Se `APP_ORIGIN` não for exatamente o endereço do navegador, todas as gravações (login, agendamento) são recusadas com "Origem da operação não autorizada". Ao editar, apague o campo inteiro antes de colar: na primeira tentativa, um valor errado fez o app recusar as gravações em todos os endereços.
5. **Conferir sem gravar nada:** um POST numa rota que só aceita GET passa pela trava de origem antes de chegar à rota.
   ```powershell
   curl.exe -s -o NUL -w "%{http_code}" -X POST -H "Origin: https://seu-dominio.com.br" https://seu-dominio.com.br/health/ready
   ```
   `405` = origem aceita (certo); `403` = recusada. Com `Origin` do endereço `squareweb.app`, o certo é `403`.
6. O `www` **não** está configurado. Para ativá-lo, cadastre-o também na Square Cloud antes de criar o registro na Cloudflare.

### Etapa 5. E-mail pelo Resend
1. Crie a conta no Resend (plano gratuito: 3.000 e-mails/mês, 100/dia) com verificação em duas etapas.
2. Em **Domains → Add Domain**, adicione o domínio (região **São Paulo, sa-east-1**). O Resend mostra os registros DNS; crie-os **na Cloudflare**, sem usar a configuração automática, e clique em **Verify**. Em 12/12/2026 foram 3:

   | Tipo | Nome | Valor | Proxy |
   |---|---|---|---|
   | TXT | `resend._domainkey` | chave DKIM mostrada pelo Resend (`p=MIGf...`) | — |
   | CNAME | `rsend` | `rsend-sae1.forge.rmta.net` | **desligado** (nuvem cinza) |
   | CNAME | `send` | `send.forge.rmta.net` | **desligado** (nuvem cinza) |

   A Cloudflare liga o proxy por padrão em CNAMEs: desligue antes de salvar, ou a verificação falha. Os três registros padrão da Etapa 2 continuam: o envio sai por `send.seu-dominio.com.br` e é assinado com DKIM do domínio, o que satisfaz o DMARC.
3. Em **API Keys**, gere uma chave com permissão **Sending access**, restrita ao domínio, e cole direto em `RESEND_API_KEY` na Square Cloud. A chave não vai para o chat, o código ou o `.env` versionado.
4. Em `MAIL_FROM`, use um endereço do domínio verificado, por exemplo `Pomponios Barber <nao-responda@seu-dominio.com.br>`.
5. Reinicie e teste "Esqueci minha senha" com o seu e-mail (confira também o spam).

### Etapa 6. Antes de abrir para clientes
- Percorra no celular, no endereço final: cadastro, agendamento, aprovação, recusa, cancelamento, reagendamento, notificações e recuperação de senha.
- Confirme serviços, preços, duração, expediente e contatos com o dono no painel.
- **Backups:** a Square Cloud faz **uma cópia automática do banco por dia** (a mais recente fica 30 dias, as anteriores 7). No dia seguinte à publicação, confira na aba Snapshots do banco que a cópia apareceu. Antes de mudanças grandes, crie um snapshot manual na mesma aba. A restauração **substitui** os dados atuais: só com o Claude Code e com autorização.
- Marque os itens da seção "Antes do piloto" abaixo.

### Depois do lançamento
- **Atualizar o site:** crie um snapshot manual do banco; gere um zip novo com `git archive` (Etapa 3, passo 5), com a data no nome, e envie pela opção **Commit** da aplicação, no caminho `/` (raiz). Depois **reinicie a aplicação**: o Commit só troca os arquivos, e o código Python antigo continua na memória até reiniciar. As migrações rodam no início. Guarde o zip anterior para voltar atrás.
- **Por que os arquivos do site têm a versão no endereço (`/assets/<versão>/site.js`):** o proxy da Square Cloud troca o `Cache-Control` dos arquivos por 31 dias e guarda à parte a cópia pedida com o cabeçalho `Origin` (todo import de módulo JS), sem apagá-la no Commit. Comprovado em 12/12/2026: navegadores recebiam o `booking.js` do lançamento enquanto o servidor já tinha o novo. O `main.py` calcula a versão pelo conteúdo de `frontend/assets/` ao iniciar; o HTML (que não é guardado) aponta para ela. Para conferir, num navegador limpo, se o arquivo novo chega: veja o endereço do `site.js` no código-fonte da página.
- **Acompanhar:** logs da aplicação e `/health/ready`.
- **Pagar em dia:** plano mensal (pelo Pix, renove manualmente antes do vencimento) e domínio anual. Plano vencido tira o site do ar.
- **Ainda não verificado na Square Cloud** (confirmar no primeiro envio): a versão do Python usada em `VERSION=recommended` e a conexão TLS com o certificado real.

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


Hospedagem escolhida: Square Cloud, plano Standard, **R$ 44,99/mês** (site e banco), mais o domínio (R$ 40/ano). Detalhes na seção "Custo" do passo a passo acima. Confira os preços vigentes antes de contratar.

## Antes do piloto

- [ ] Autorizar explicitamente a publicação e confirmar HTTPS e a origem.
- [ ] Conferir backup e restauração, monitoramento e canais de suporte.
- [ ] Revisar dependências e controles de acesso e testar com contas separadas.
- [ ] Revisar a política de privacidade e decidir retenção e atendimento aos titulares.
- [ ] Confirmar serviços, duração, valores, expediente e dados públicos com o proprietário.
- [ ] Percorrer no celular cadastro, reserva, autorização, cancelamento e reagendamento.
