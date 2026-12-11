"""focus mode: plans, paired phones, events

Revision ID: 7a1f0c2e9b44
Revises: c316759cb3c3
Create Date: 2026-12-05 10:00:00
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = '7a1f0c2e9b44'
down_revision = 'c316759cb3c3'
branch_labels = None
depends_on = None


def _ts():
    return [sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False)]


def upgrade() -> None:
    op.create_table('focus_plans',
                    sa.Column('id', sa.UUID(), primary_key=True),
                    sa.Column('student_id', sa.UUID(), sa.ForeignKey('students.id', ondelete='CASCADE'), nullable=False, unique=True),
                    sa.Column('enabled', sa.Boolean(), nullable=False),
                    sa.Column('timezone', sa.String(64), nullable=False),
                    sa.Column('windows', postgresql.JSONB(), nullable=False),
                    sa.Column('require_plan_tasks', sa.Boolean(), nullable=False),
                    sa.Column('min_dsa_problems', sa.Integer(), nullable=False),
                    sa.Column('min_study_minutes', sa.Integer(), nullable=False),
                    sa.Column('allowed_apps', postgresql.JSONB(), nullable=False),
                    sa.Column('emergency_minutes', sa.Integer(), nullable=False),
                    *_ts())
    op.create_table('focus_devices',
                    sa.Column('id', sa.UUID(), primary_key=True),
                    sa.Column('student_id', sa.UUID(), sa.ForeignKey('students.id', ondelete='CASCADE'), nullable=False),
                    sa.Column('token_hash', sa.String(64), nullable=False, unique=True),
                    sa.Column('label', sa.String(120), nullable=False),
                    sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
                    sa.Column('last_seen_at', sa.DateTime(timezone=True), nullable=True),
                    sa.Column('revoked_at', sa.DateTime(timezone=True), nullable=True),
                    sa.Column('blocking_active', sa.Boolean(), nullable=True),
                    sa.Column('app_version', sa.String(40), nullable=True),
                    *_ts())
    op.create_index('ix_focus_devices_student_id', 'focus_devices', ['student_id'])
    op.create_table('focus_events',
                    sa.Column('id', sa.UUID(), primary_key=True),
                    sa.Column('student_id', sa.UUID(), sa.ForeignKey('students.id', ondelete='CASCADE'), nullable=False),
                    sa.Column('device_id', sa.UUID(), sa.ForeignKey('focus_devices.id', ondelete='SET NULL'), nullable=True),
                    sa.Column('client_id', sa.String(64), nullable=True),
                    sa.Column('kind', sa.String(40), nullable=False),
                    sa.Column('reason', sa.Text(), nullable=True),
                    sa.Column('minutes', sa.Integer(), nullable=True),
                    sa.Column('detail', postgresql.JSONB(), nullable=False),
                    sa.Column('occurred_at', sa.DateTime(timezone=True), nullable=False),
                    sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
                    sa.UniqueConstraint('device_id', 'client_id', name='uq_focus_event_client'))
    op.create_index('ix_focus_events_student_id', 'focus_events', ['student_id'])


def downgrade() -> None:
    op.drop_index('ix_focus_events_student_id', table_name='focus_events')
    op.drop_table('focus_events')
    op.drop_index('ix_focus_devices_student_id', table_name='focus_devices')
    op.drop_table('focus_devices')
    op.drop_table('focus_plans')
