"""index every foreign key that lacked one

Unindexed FK columns force a sequential scan on the child table for each
parent delete/update, and make the join paths that the portals rely on slow
as soon as the tables are non-trivial. 39 were missing.

Revision ID: b1d4e77a2c90
Revises: 7a1f0c2e9b44
Create Date: 2026-12-11 18:20:00
"""
from alembic import op

revision = 'b1d4e77a2c90'
down_revision = '7a1f0c2e9b44'
branch_labels = None
depends_on = None

# (table, column) pairs that had a foreign key but no index leading with it.
FKS = [
    ('agent_executions', 'user_id'),
    ('api_usage', 'user_id'),
    ('application_history', 'actor_user_id'),
    ('applications', 'resume_version_id'),
    ('ats_analyses', 'resume_id'),
    ('ats_analyses', 'resume_version_id'),
    ('candidate_profiles', 'source_resume_id'),
    ('candidate_shortlists', 'consent_id'),
    ('email_drafts', 'account_id'),
    ('email_drafts', 'approved_by'),
    ('email_drafts', 'created_by'),
    ('email_drafts', 'hr_contact_id'),
    ('email_drafts', 'in_reply_to_message_id'),
    ('email_drafts', 'requirement_id'),
    ('email_messages', 'application_id'),
    ('email_messages', 'hr_contact_id'),
    ('employers', 'company_id'),
    ('hiring_requirements', 'company_id'),
    ('hiring_requirements', 'created_by'),
    ('hiring_requirements', 'hr_contact_id'),
    ('hiring_requirements', 'job_id'),
    ('hiring_requirements', 'source_email_id'),
    ('interview_prep_sessions', 'job_id'),
    ('interviews', 'application_id'),
    ('interviews', 'company_id'),
    ('interviews', 'shortlist_id'),
    ('jobs', 'duplicate_of_id'),
    ('network_contacts', 'org_id'),
    ('payments', 'plan_id'),
    ('referral_requests', 'email_draft_id'),
    ('referral_requests', 'org_id'),
    ('resume_versions', 'job_id'),
    ('resume_versions', 'resume_id'),
    ('student_consents', 'company_id'),
    ('student_consents', 'grantee_org_id'),
    ('student_consents', 'requested_by'),
    ('student_consents', 'requirement_id'),
    ('subscriptions', 'plan_id'),
    ('workflow_runs', 'user_id'),
]


def _name(table: str, column: str) -> str:
    return f"ix_{table}_{column}"


def upgrade() -> None:
    for table, column in FKS:
        op.create_index(_name(table, column), table, [column], if_not_exists=True)


def downgrade() -> None:
    for table, column in FKS:
        op.drop_index(_name(table, column), table_name=table, if_exists=True)
