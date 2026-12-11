-- DSA problems solved in the browser practice area, recorded server-side so TalentPilot's focus mode
-- can see "problems solved today". `day` is the student's local calendar date as reported by the browser.
CREATE TABLE IF NOT EXISTS dsa_solves (
  user_id     uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  problem_id  text NOT NULL,
  day         date NOT NULL,
  solved_at   timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (user_id, problem_id, day)
);
CREATE INDEX IF NOT EXISTS dsa_solves_user_day ON dsa_solves (user_id, day);
