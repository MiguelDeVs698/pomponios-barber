# Implantação e manutenção

## Publicação futura

- Configure PostgreSQL persistente e um processo Uvicorn atrás de um proxy HTTPS. Um único serviço serve tanto o frontend quanto a API.
- Configure os segredos no provedor. Use `APP_ENV=production` e `APP_ORIGIN` exatamente igual à origem HTTPS pública, sem caminho.
- Use TLS para uma conexão remota com PostgreSQL. Configure a política de conexão e CA requeridas pelo provedor.
- Instale `requirements.txt`. Execute `python -m alembic upgrade head` e `python -m app.cli seed` como etapa única antes de iniciar os processos.
- Crie o primeiro administrador em um terminal privado. Inicie o serviço com `python -m uvicorn main:app --host 0.0.0.0 --port PORTA --no-access-log`, substituindo PORTA.
- Configure o proxy para sobrescrever cabeçalhos encaminhados e permita que o Uvicorn confie apenas nele. Isso também afeta a origem do IP usado na limitação de login.
- Configure `/health/live` para checar o processo e `/health/ready` para checar a conexão e a inicialização do banco.
- Monitore falhas HTTP, disponibilidade e uso de disco/conexões. Configure alertas privados e retenção de logs compatível com o piloto.
- Execute `python -m app.cli clean-sessions` periodicamente para remover sessões e contadores expirados.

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
