# Segurança e privacidade

O cadastro público sempre cria clientes. A criação administrativa exige acesso ao terminal e uma conta com permissão de escrita no banco. Rotas administrativas e rotas que expõem agendamentos e notificações verificam o usuário no servidor. IDs de outros clientes retornam 404.

Senhas usam Argon2id. Sessões expiram em oito horas. O cookie é HttpOnly, SameSite Lax e Secure em produção. O banco guarda somente o SHA-256 do token. Uma troca de senha revoga as sessões da conta. O login usa uma mensagem genérica e contadores PostgreSQL de 15 minutos por IP e por e-mail. A aplicação valida a origem exata de qualquer requisição de escrita, mesmo no login, e não habilita acesso entre origens.

As consultas usam parâmetros SQLAlchemy ou SQL estático. O frontend insere conteúdo via DOM como texto. A política CSP limita a execução de scripts à própria origem e a aplicação inclui proteção contra iframe, inspeção de tipos e envio de referrer. A logo aceita uma URL HTTPS. Prefira uma URL controlada pelo proprietário ou um recurso estático do projeto.

Erros de validação retornam os nomes dos campos, sem seus valores. Segredos ficam em variáveis de ambiente. Configure logs do proxy para evitar cookies, corpos de requisição e parâmetros de busca, que podem conter nomes. A página `/privacidade` é um modelo para revisão pelo proprietário, incluindo contato público, retenção, pedidos de correção e exclusão e uso de provedores. Dados de teste devem ser fictícios.

Antes de publicar, valide HTTPS, configuração do proxy, permissões do banco, política de backups, dependências e retenção. Avalie limitação de volume também no proxy para cadastro e tráfego geral. Revise acessibilidade e privacidade para o uso real.
