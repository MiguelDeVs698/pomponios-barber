"""Estrutura inicial do Pomponios Barber."""

from alembic import op
import sqlalchemy as sa

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('blocks',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('starts', sa.DateTime(timezone=True), nullable=False),
        sa.Column('ends', sa.DateTime(timezone=True), nullable=False),
        sa.Column('reason', sa.String(length=250), nullable=False),
        sa.CheckConstraint('starts < ends'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_blocks_starts'), 'blocks', ['starts'], unique=False)
    op.create_table('hours',
        sa.Column('day', sa.Integer(), autoincrement=False, nullable=False),
        sa.Column('opens', sa.Time(), nullable=False),
        sa.Column('closes', sa.Time(), nullable=False),
        sa.Column('active', sa.Boolean(), nullable=False),
        sa.CheckConstraint('day BETWEEN 0 AND 6 AND opens < closes'),
        sa.PrimaryKeyConstraint('day')
    )
    op.create_table('login_limits',
        sa.Column('key', sa.String(length=64), nullable=False),
        sa.Column('count', sa.Integer(), nullable=False),
        sa.Column('expires', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('key')
    )
    op.create_index(op.f('ix_login_limits_expires'), 'login_limits', ['expires'], unique=False)
    op.create_table('services',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('price', sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column('duration', sa.Integer(), nullable=False),
        sa.Column('active', sa.Boolean(), nullable=False),
        sa.Column('seed_key', sa.String(length=30), nullable=True),
        sa.CheckConstraint('price > 0 AND duration BETWEEN 1 AND 720'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('seed_key')
    )
    op.create_table('settings',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('contact', sa.String(length=250), nullable=False),
        sa.Column('instagram', sa.String(length=32), nullable=False),
        sa.Column('whatsapp', sa.String(length=16), nullable=False),
        sa.Column('logo', sa.String(length=512), nullable=False),
        sa.Column('gap', sa.Integer(), nullable=False),
        sa.Column('step', sa.Integer(), nullable=False),
        sa.CheckConstraint('id = 1 AND gap BETWEEN 0 AND 120 AND step BETWEEN 1 AND 60'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_table('users',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=120), nullable=False),
        sa.Column('email', sa.String(length=254), nullable=False),
        sa.Column('phone', sa.String(length=16), nullable=False),
        sa.Column('password_hash', sa.String(length=255), nullable=False),
        sa.Column('admin', sa.Boolean(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('email')
    )
    op.create_table('bookings',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('previous_id', sa.Integer(), nullable=True),
        sa.Column('starts', sa.DateTime(timezone=True), nullable=False),
        sa.Column('ends', sa.DateTime(timezone=True), nullable=False),
        sa.Column('occupied_until', sa.DateTime(timezone=True), nullable=False),
        sa.Column('status', sa.String(length=12), nullable=False),
        sa.CheckConstraint("status IN ('pendente','confirmado','recusado','cancelado','concluido','ausente')"),
        sa.CheckConstraint('starts < ends AND ends <= occupied_until'),
        sa.ForeignKeyConstraint(['previous_id'], ['bookings.id'], ),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_bookings_previous_id'), 'bookings', ['previous_id'], unique=False)
    op.create_index(op.f('ix_bookings_starts'), 'bookings', ['starts'], unique=False)
    op.create_index(op.f('ix_bookings_status'), 'bookings', ['status'], unique=False)
    op.create_index(op.f('ix_bookings_user_id'), 'bookings', ['user_id'], unique=False)
    op.create_table('login_sessions',
        sa.Column('digest', sa.String(length=64), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('expires', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('digest')
    )
    op.create_index(op.f('ix_login_sessions_expires'), 'login_sessions', ['expires'], unique=False)
    op.create_index(op.f('ix_login_sessions_user_id'), 'login_sessions', ['user_id'], unique=False)
    op.create_table('booking_history',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('booking_id', sa.Integer(), nullable=False),
        sa.Column('actor_id', sa.Integer(), nullable=False),
        sa.Column('before', sa.String(length=12), nullable=True),
        sa.Column('after', sa.String(length=12), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(['actor_id'], ['users.id'], ),
        sa.ForeignKeyConstraint(['booking_id'], ['bookings.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_booking_history_booking_id'), 'booking_history', ['booking_id'], unique=False)
    op.create_table('booking_items',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('booking_id', sa.Integer(), nullable=False),
        sa.Column('service_id', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('price', sa.Numeric(precision=10, scale=2), nullable=False),
        sa.Column('duration', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['booking_id'], ['bookings.id'], ),
        sa.ForeignKeyConstraint(['service_id'], ['services.id'], ),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('booking_id', 'service_id')
    )
    op.create_index(op.f('ix_booking_items_service_id'), 'booking_items', ['service_id'], unique=False)
    op.create_table('notifications',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('user_id', sa.Integer(), nullable=False),
        sa.Column('booking_id', sa.Integer(), nullable=False),
        sa.Column('message', sa.String(length=200), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('read', sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(['booking_id'], ['bookings.id'], ),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_notifications_user_id'), 'notifications', ['user_id'], unique=False)
    op.execute("ALTER TABLE bookings ADD CONSTRAINT bookings_no_overlap\n        EXCLUDE USING gist (tstzrange(starts, occupied_until, '[)') WITH &&)\n        WHERE (status IN ('pendente', 'confirmado', 'concluido', 'ausente'))")
    op.execute("CREATE UNIQUE INDEX bookings_single_pending_reschedule\n        ON bookings (previous_id) WHERE previous_id IS NOT NULL AND status = 'pendente'")


def downgrade():
    op.drop_table('notifications')
    op.drop_table('booking_items')
    op.drop_table('booking_history')
    op.drop_table('login_sessions')
    op.drop_table('bookings')
    op.drop_table('users')
    op.drop_table('settings')
    op.drop_table('services')
    op.drop_table('login_limits')
    op.drop_table('hours')
    op.drop_table('blocks')
