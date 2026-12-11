-- Accounts linked to a TalentPilot user (single sign-on from TalentPilot's interview-prep page).
ALTER TABLE users ADD COLUMN IF NOT EXISTS talentpilot_sub text UNIQUE;
