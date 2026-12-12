"""offers and skill evidence

Revision ID: e5a9c3f1d2b7
Revises: b1d4e77a2c90
Create Date: 2026-12-12 16:00:00
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = 'e5a9c3f1d2b7'
down_revision = 'b1d4e77a2c90'
branch_labels = None
depends_on = None


def _ts():
    return [sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False)]


def upgrade() -> None:
    op.create_table('offers',
                    sa.Column('id', sa.UUID(), primary_key=True),
                    sa.Column('student_id', sa.UUID(), sa.ForeignKey('students.id', ondelete='CASCADE'), nullable=False),
                    sa.Column('company_name', sa.String(200), nullable=True),
                    sa.Column('role_title', sa.String(200), nullable=True),
                    sa.Column('source', sa.String(10), nullable=False),
                    sa.Column('filename', sa.String(200), nullable=True),
                    sa.Column('text_enc', sa.Text(), nullable=False),
                    sa.Column('analysis', postgresql.JSONB(), nullable=False),
                    sa.Column('analyzer_version', sa.SmallInteger(), nullable=False),
                    sa.Column('status', sa.String(20), nullable=False),
                    *_ts())
    op.create_index('ix_offers_student_id', 'offers', ['student_id'])
    op.create_table('skill_evidence',
                    sa.Column('id', sa.UUID(), primary_key=True),
                    sa.Column('student_id', sa.UUID(), sa.ForeignKey('students.id', ondelete='CASCADE'), nullable=False),
                    sa.Column('forge_session_id', sa.String(64), nullable=False),
                    sa.Column('payload', postgresql.JSONB(), nullable=False),
                    sa.Column('signature', sa.String(200), nullable=False),
                    sa.Column('key_id', sa.String(32), nullable=False),
                    sa.Column('shared_with_employers', sa.Boolean(), nullable=False),
                    sa.Column('revoked_at', sa.DateTime(timezone=True), nullable=True),
                    *_ts(),
                    sa.UniqueConstraint('student_id', 'forge_session_id'))
    op.create_index('ix_skill_evidence_student_id', 'skill_evidence', ['student_id'])


def downgrade() -> None:
    op.drop_table('skill_evidence')
    op.drop_table('offers')
