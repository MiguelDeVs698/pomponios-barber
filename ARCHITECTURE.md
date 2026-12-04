# Arquitetura

O FastAPI serve HTML e JavaScript e expõe uma API REST na mesma origem. O frontend usa módulos ES e renderiza textos com a API de DOM. O backend usa Pydantic para entrada, SQLAlchemy para persistência e Alembic para reproduzir o schema.

- `db.py` abre uma transação por requisição. Ela termina antes de a resposta sair.
- `auth.py` controla contas, senhas, sessões e autorização.
- `routes.py` expõe o catálogo, a área do cliente e as operações administrativas.
- `agenda.py` controla datas, reservas, transições, totais e registros de auditoria.
- `notifications.py` grava notificações na mesma transação do evento e prepara links manuais.
- `cli.py` inicializa dados, cadastra o administrador e remove sessões, contadores e links de redefinição expirados.
- `mailer.py` envia o link de redefinição de senha. Sem provedor configurado: em desenvolvimento, registra o link no log; em produção, o recurso fica indisponível.

As operações que disputam a disponibilidade compartilham um lock transacional consultivo no PostgreSQL. A trava cobre leitura e gravação, inclusive edição de horários, bloqueios, intervalo e catálogo. A restrição GiST de exclusão impede sobreposições entre reservas ativas mesmo se houver inserção direta no banco. Um índice parcial único protege a regra de um reagendamento pendente por original. O isolamento é READ COMMITTED para que a consulta após a aquisição da trava veja as alterações já confirmadas.

Timestamps são armazenados como `timestamptz`, que representa um instante absoluto. O relógio comercial e o expediente semanal usam America/Fortaleza. O preço é `NUMERIC(10,2)` e cada item guarda cópias de nome, preço e duração.

```mermaid
erDiagram
    USERS ||--o{ LOGIN_SESSIONS : autentica
    USERS ||--o{ PASSWORD_RESETS : redefine
    USERS ||--o{ BOOKINGS : possui
    USERS ||--o{ BOOKING_HISTORY : altera
    USERS ||--o{ NOTIFICATIONS : recebe
    BOOKINGS o|--o{ BOOKINGS : reagenda
    BOOKINGS ||--|{ BOOKING_ITEMS : inclui
    SERVICES ||--o{ BOOKING_ITEMS : referencia
    BOOKINGS ||--o{ BOOKING_HISTORY : registra
    BOOKINGS ||--o{ NOTIFICATIONS : vincula
    SETTINGS {
        int id PK
        int gap
        int step
    }
    HOURS {
        int day PK
        time opens
        time closes
        boolean active
    }
    BLOCKS {
        int id PK
        timestamptz starts
        timestamptz ends
    }
    LOGIN_LIMITS {
        string key PK
        int count
        timestamptz expires
    }
```
