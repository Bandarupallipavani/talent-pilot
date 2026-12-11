-- Stand-alone subject tests and typing tests
ALTER TABLE sessions DROP CONSTRAINT IF EXISTS sessions_kind_check;
ALTER TABLE sessions ADD CONSTRAINT sessions_kind_check CHECK (kind IN ('diagnostic','round','practice','final_mock','subject'));
ALTER TABLE sessions ADD COLUMN IF NOT EXISTS subject_key text;
CREATE INDEX IF NOT EXISTS sessions_subject_idx ON sessions(user_id, subject_key) WHERE subject_key IS NOT NULL;

CREATE TABLE IF NOT EXISTS typing_results (
  id           uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id      uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  passage_id   text NOT NULL,
  seconds      int  NOT NULL CHECK (seconds BETWEEN 10 AND 900),
  gross_wpm    numeric(6,1) NOT NULL,
  net_wpm      numeric(6,1) NOT NULL,
  accuracy     numeric(5,2) NOT NULL CHECK (accuracy BETWEEN 0 AND 100),
  errors       int NOT NULL DEFAULT 0,
  created_at   timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS typing_user_idx ON typing_results(user_id, created_at DESC);
