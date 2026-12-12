"""academic eligibility and deadline radar

Revision ID: f7b2d4e6a8c1
Revises: e5a9c3f1d2b7
Create Date: 2026-12-12 19:00:00
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = 'f7b2d4e6a8c1'
down_revision = 'e5a9c3f1d2b7'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column('students', sa.Column('academics', postgresql.JSONB(), server_default='{}', nullable=False))
    op.add_column('job_requirements', sa.Column('academic_criteria', postgresql.JSONB(), server_default='{}', nullable=False))
    op.create_table('student_deadlines',
                    sa.Column('id', sa.UUID(), primary_key=True),
                    sa.Column('student_id', sa.UUID(), sa.ForeignKey('students.id', ondelete='CASCADE'), nullable=False),
                    sa.Column('title', sa.String(300), nullable=False),
                    sa.Column('kind', sa.String(20), nullable=False),
                    sa.Column('due_at', sa.DateTime(timezone=True), nullable=False),
                    sa.Column('all_day', sa.Boolean(), nullable=False),
                    sa.Column('notes', sa.Text(), nullable=True),
                    sa.Column('link', sa.String(800), nullable=True),
                    sa.Column('job_id', sa.UUID(), sa.ForeignKey('jobs.id', ondelete='SET NULL'), nullable=True),
                    sa.Column('done_at', sa.DateTime(timezone=True), nullable=True),
                    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
                    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False))
    op.create_index('ix_student_deadlines_student_id', 'student_deadlines', ['student_id'])
    op.create_index('ix_student_deadlines_due_at', 'student_deadlines', ['due_at'])
    op.create_index('ix_student_deadlines_job_id', 'student_deadlines', ['job_id'])


def downgrade() -> None:
    op.drop_table('student_deadlines')
    op.drop_column('job_requirements', 'academic_criteria')
    op.drop_column('students', 'academics')
