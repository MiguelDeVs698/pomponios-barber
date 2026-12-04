# Segurança e privacidade

O cadastro público sempre cria clientes. A criação administrativa exige acesso ao terminal e uma conta com permissão de escrita no banco. Rotas administrativas e rotas que expõem agendamentos e notificações verificam o usuário no servidor. IDs de outros clientes retornam 404.

Senhas usam Argon2id, com 8 a 128 caracteres (mínimo reduzido de 12 para 8 em 04/12/2026, a pedido do desenvolvedor; continua no patamar mínimo recomendado pelo NIST, protegido pelos limites de tentativas de login). Sessões expiram em oito horas. O cookie é HttpOnly, SameSite Lax e Secure em produção. O banco guarda somente o SHA-256 do token. Uma troca de senha revoga as sessões da conta. O login usa uma mensagem genérica e contadores PostgreSQL de 15 minutos por IP e por e-mail. A aplicação valida a origem exata de qualquer requisição de escrita, mesmo no login, e não habilita acesso entre origens.

IP do cliente (`client_ip()` em `app/auth.py`): sem `CLIENT_IP_HEADER`, usa o IP da conexão. Com ele (na Square Cloud, o cabeçalho é descoberto no primeiro envio com `DIAGNOSTICO_IP=1`, que registra uma única vez os cabeçalhos de IP recebidos e deve ser desligado em seguida, pois o log contém IPs), usa o valor desse cabeçalho apenas se for um único IP válido; caso contrário, volta ao IP da conexão e registra um aviso no log uma vez por processo, sem IPs. O `X-Forwarded-For` não é usado porque o cliente pode forjar o início dele, o que permitiria escapar dos limites por IP. Os limites por e-mail continuam valendo mesmo assim.

Banco em produção (`ssl_args()` em `app/db.py`): o certificado de cliente do PostgreSQL vem de `DATABASE_CERT` (nunca de arquivo versionado), é gravado na pasta temporária com permissão 600 e usado com `sslmode=verify-ca`. O pacote enviado à hospedagem é gerado com `git archive`, que só inclui arquivos versionados (sem `.env`, `.local` ou backups).

E-mail (Resend): a chave `RESEND_API_KEY` fica só nas variáveis do provedor. Uma falha no envio não muda a resposta do pedido de redefinição, para não revelar contas.

Backups (`app/backup.py`): a cópia externa (OneDrive) é criptografada com uma chave derivada de `BACKUP_PASSPHRASE` por scrypt (sal aleatório por arquivo) e cifrada com Fernet (AES + HMAC); um arquivo adulterado ou uma senha errada é rejeitado. A cópia local fica sem criptografia, dentro do perfil do usuário no Windows. A verificação restaura num cluster temporário só em loopback e apaga a cópia ao final, porque ela contém dados reais. A senha nunca é impressa; perdê-la torna a cópia externa irrecuperável.

Recuperação de senha (migração `0002`): o pedido responde sempre a mesma mensagem, exista ou não a conta. O link vale 30 minutos, tem uso único, e um pedido novo invalida o anterior. O banco guarda só o SHA-256 do token. O link é montado com `APP_ORIGIN` (nunca com o cabeçalho Host) e leva o token após o `#`, que o navegador não envia ao servidor nem no Referer; a página remove o token da barra de endereço ao ler. Redefinir a senha encerra todas as sessões da conta. Limites de 15 minutos: 3 pedidos por e-mail, 10 por IP e 20 tentativas de redefinição por IP. Sem provedor de e-mail, o recurso responde 503 em produção e só registra o link no log em desenvolvimento, sem o e-mail do cliente.

O cadastro também é limitado por IP (10 a cada 15 minutos), com o mesmo contador do login. As respostas incluem `Permissions-Policy` (câmera, microfone, localização e pagamento bloqueados) e `Cross-Origin-Opener-Policy: same-origin`.

As consultas usam parâmetros SQLAlchemy ou SQL estático. O frontend insere conteúdo via DOM como texto. A política CSP limita a execução de scripts à própria origem e a aplicação inclui proteção contra iframe, inspeção de tipos e envio de referrer. A logo aceita uma URL HTTPS. Prefira uma URL controlada pelo proprietário ou um recurso estático do projeto.

Erros de validação retornam os nomes dos campos, sem seus valores. Segredos ficam em variáveis de ambiente. Configure logs do proxy para evitar cookies, corpos de requisição e parâmetros de busca, que podem conter nomes. A página `/privacidade` é um modelo para revisão pelo proprietário, incluindo contato público, retenção, pedidos de correção e exclusão e uso de provedores. Dados de teste devem ser fictícios.

Antes de publicar, valide HTTPS, configuração do proxy, permissões do banco, política de backups, dependências e retenção. Avalie limitação de volume também no proxy para cadastro e tráfego geral. Revise acessibilidade e privacidade para o uso real.

## Auditoria de 03/12/2026 (Claude Code)

Revisados: autenticação, sessões, autorização das rotas (inclusive acesso a reservas e notificações de outros clientes), validação de entradas, cabeçalhos, renderização no frontend (sem `innerHTML`/`eval`), segredos no histórico do Git (nenhum encontrado) e dependências (`pip-audit`, sem vulnerabilidades conhecidas). Corrigidos: limite de cadastros por IP e dois cabeçalhos de segurança.

Pendências que dependem de decisão ou de produção:
- **Política de privacidade:** ainda é um modelo. Precisa do nome do responsável, de um contato público para pedidos de acesso, correção e exclusão e de um prazo de retenção para contas inativas e histórico de reservas.
- **Exclusão de conta:** não há botão. O pedido é feito pelo contato e atendido manualmente pelo banco. Isso é aceitável no piloto, se a política disser isso.
- **Proxy em produção:** o Uvicorn precisa confiar só no proxy (`--proxy-headers --forwarded-allow-ips`). Sem isso, todos os acessos parecem vir do mesmo IP e os limites de login e cadastro passam a valer para todos juntos.
- **Limpeza periódica:** agendar `python -m app.cli clean-sessions`.

