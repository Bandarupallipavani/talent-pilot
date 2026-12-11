-- InterviewForge schema v1
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE EXTENSION IF NOT EXISTS citext;

-- ---------- Identity ----------
CREATE TABLE colleges (
  id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  name        text NOT NULL,
  join_code   text NOT NULL UNIQUE,
  created_at  timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE users (
  id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  email           citext NOT NULL UNIQUE,
  name            text NOT NULL DEFAULT '',
  password_hash   text,
  google_sub      text UNIQUE,
  role            text NOT NULL DEFAULT 'student' CHECK (role IN ('student','admin','college_admin')),
  college_id      uuid REFERENCES colleges(id) ON DELETE SET NULL,
  batch           text,
  language        text NOT NULL DEFAULT 'en',
  tier            text NOT NULL DEFAULT 'free',
  ai_consent_at   timestamptz,
  created_at      timestamptz NOT NULL DEFAULT now(),
  last_active_at  timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE password_resets (
  token_hash  text PRIMARY KEY,
  user_id     uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  expires_at  timestamptz NOT NULL,
  used        boolean NOT NULL DEFAULT false
);

-- ---------- Goals: one per preparation track (role path or a specific JD) ----------
CREATE TABLE job_descriptions (
  id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id       uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  company       text NOT NULL,
  title         text NOT NULL DEFAULT '',
  raw_text_enc  text NOT NULL,          -- AES-GCM encrypted
  extracted     jsonb NOT NULL DEFAULT '{}'::jsonb,
  gap_analysis  jsonb NOT NULL DEFAULT '{}'::jsonb,
  created_at    timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE goals (
  id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id         uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  mode            text NOT NULL CHECK (mode IN ('role','jd')),
  role_key        text NOT NULL,
  experience      text NOT NULL CHECK (experience IN ('fresher','1-3','3-5','5+')),
  daily_hours     int  NOT NULL CHECK (daily_hours BETWEEN 1 AND 12),
  company_type    text NOT NULL CHECK (company_type IN ('startup','service','product','top-tier')),
  company_name    text,
  exam_date       date,
  jd_id           uuid REFERENCES job_descriptions(id) ON DELETE CASCADE,
  resume_enc      text,                 -- AES-GCM encrypted resume text
  resume_profile  jsonb,                -- extracted skills/projects (no contact details)
  placed_level    int,                  -- 1..4 after diagnostic
  diagnostic      jsonb,
  is_active       boolean NOT NULL DEFAULT true,
  created_at      timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX goals_user_idx ON goals(user_id);

-- ---------- Question bank ----------
CREATE TABLE questions (
  id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  external_id     text UNIQUE,                       -- stable id for curated/imported rows
  role_key        text NOT NULL DEFAULT 'any',       -- 'fullstack', 'any', ...
  round_key       text NOT NULL,
  topic           text NOT NULL,
  subtopic        text NOT NULL DEFAULT '',
  difficulty      int  NOT NULL CHECK (difficulty BETWEEN 1 AND 4),
  qtype           text NOT NULL CHECK (qtype IN ('mcq','short','code','design','behavioral')),
  companies       text[] NOT NULL DEFAULT '{}',      -- company style tags e.g. {'product','top-tier','Amazon'}
  year_asked      int,
  prompt          text NOT NULL,
  options         jsonb,                             -- ["A","B","C","D"] for mcq
  correct_answer  text NOT NULL,                     -- option index for mcq, model answer otherwise
  explanation     jsonb NOT NULL DEFAULT '{}'::jsonb, -- {concept, why, edge_cases[], brute_force, optimal, complexity}
  common_mistakes text[] NOT NULL DEFAULT '{}',
  follow_ups      text[] NOT NULL DEFAULT '{}',
  phrasing_tip    text NOT NULL DEFAULT '',
  key_points      text[] NOT NULL DEFAULT '{}',      -- rubric points used for grading open answers
  code_spec       jsonb,                             -- {function_name, signature:{js,python}, tests:[{input,expected,hidden}]}
  source          text NOT NULL DEFAULT 'curated' CHECK (source IN ('curated','ai','import')),
  status          text NOT NULL DEFAULT 'approved' CHECK (status IN ('approved','pending','rejected','flagged')),
  validation      jsonb,                             -- second-pass validator output
  embedding       vector(384),
  embedding_model text,
  times_served    int NOT NULL DEFAULT 0,
  created_by      uuid REFERENCES users(id) ON DELETE SET NULL,
  created_at      timestamptz NOT NULL DEFAULT now(),
  updated_at      timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX questions_lookup_idx ON questions(round_key, topic, difficulty, status);
CREATE INDEX questions_role_idx ON questions(role_key);
CREATE INDEX questions_embedding_idx ON questions USING hnsw (embedding vector_cosine_ops);

CREATE TABLE question_translations (
  question_id uuid NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
  lang        text NOT NULL,
  payload     jsonb NOT NULL,
  created_at  timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (question_id, lang)
);

-- Every question a user has been shown. Enforces "never repeat for the same user".
CREATE TABLE user_question_history (
  user_id     uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  question_id uuid NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
  seen_at     timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (user_id, question_id)
);

CREATE TABLE question_flags (
  id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  question_id uuid NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
  user_id     uuid REFERENCES users(id) ON DELETE SET NULL,
  reason      text NOT NULL,
  details     text NOT NULL DEFAULT '',
  status      text NOT NULL DEFAULT 'open' CHECK (status IN ('open','resolved','dismissed')),
  resolution  text,
  created_at  timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE feedback (
  id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id     uuid REFERENCES users(id) ON DELETE SET NULL,
  kind        text NOT NULL DEFAULT 'general',
  message     text NOT NULL,
  context     jsonb NOT NULL DEFAULT '{}'::jsonb,
  status      text NOT NULL DEFAULT 'open',
  created_at  timestamptz NOT NULL DEFAULT now()
);

-- ---------- Interview sessions ----------
CREATE TABLE sessions (
  id                 uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id            uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  goal_id            uuid NOT NULL REFERENCES goals(id) ON DELETE CASCADE,
  kind               text NOT NULL CHECK (kind IN ('diagnostic','round','practice','final_mock')),
  round_key          text NOT NULL,          -- for final_mock: the current sub-round
  level              int  NOT NULL,
  assessed           boolean NOT NULL DEFAULT true,
  status             text NOT NULL DEFAULT 'active' CHECK (status IN ('active','completed','abandoned','expired')),
  state              jsonb NOT NULL DEFAULT '{}'::jsonb,   -- engine state (difficulty, pending follow-up, plan of rounds…)
  time_limit_sec     int,
  started_at         timestamptz NOT NULL DEFAULT now(),
  ended_at           timestamptz,
  score              numeric(5,2),
  verdict            text,
  report             jsonb,
  integrity          jsonb NOT NULL DEFAULT '{"tab_switches":0,"paste_blocked":0}'::jsonb
);
CREATE INDEX sessions_user_idx ON sessions(user_id, goal_id, status);

CREATE TABLE session_turns (
  id              uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  session_id      uuid NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
  idx             int  NOT NULL,
  round_key       text NOT NULL,
  question_id     uuid REFERENCES questions(id) ON DELETE SET NULL,
  parent_turn_id  uuid REFERENCES session_turns(id) ON DELETE CASCADE,
  kind            text NOT NULL CHECK (kind IN ('main','follow_up')),
  topic           text NOT NULL,
  difficulty      int  NOT NULL,
  prompt          text NOT NULL,          -- what the interviewer actually said
  answer          text,
  answer_meta     jsonb,                  -- {language, mode: text|voice, choice, run results}
  draft           text,                   -- autosave
  meta            jsonb NOT NULL DEFAULT '{}'::jsonb, -- {intro, adhoc reference answer + key points, persona}
  evaluation      jsonb,
  score           numeric(4,3),
  asked_at        timestamptz NOT NULL DEFAULT now(),
  answered_at     timestamptz,
  UNIQUE (session_id, idx)
);

-- Interviewer notes carried across rounds (technical -> managerial -> HR)
CREATE TABLE round_notes (
  id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id     uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  goal_id     uuid NOT NULL REFERENCES goals(id) ON DELETE CASCADE,
  session_id  uuid NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
  round_key   text NOT NULL,
  notes       jsonb NOT NULL,      -- {strengths[], weak_areas[], note_for_next_interviewer}
  created_at  timestamptz NOT NULL DEFAULT now()
);

-- Best result per level/round, drives unlocking
CREATE TABLE round_progress (
  goal_id     uuid NOT NULL REFERENCES goals(id) ON DELETE CASCADE,
  level       int  NOT NULL,
  round_key   text NOT NULL,
  best_score  numeric(5,2) NOT NULL DEFAULT 0,
  last_score  numeric(5,2) NOT NULL DEFAULT 0,
  attempts    int NOT NULL DEFAULT 0,
  passed      boolean NOT NULL DEFAULT false,
  updated_at  timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (goal_id, level, round_key)
);

-- Spaced repetition per topic
CREATE TABLE topic_mastery (
  user_id      uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  goal_id      uuid NOT NULL REFERENCES goals(id) ON DELETE CASCADE,
  topic        text NOT NULL,
  strength     real NOT NULL DEFAULT 0.5,   -- 0..1 moving estimate
  ease         real NOT NULL DEFAULT 2.3,
  interval_days real NOT NULL DEFAULT 0,
  due_at       timestamptz NOT NULL DEFAULT now(),
  attempts     int NOT NULL DEFAULT 0,
  correct      int NOT NULL DEFAULT 0,
  updated_at   timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (goal_id, topic)
);

-- ---------- Plan & activity ----------
CREATE TABLE plan_days (
  goal_id     uuid NOT NULL REFERENCES goals(id) ON DELETE CASCADE,
  day_index   int  NOT NULL,
  date        date NOT NULL,
  tasks       jsonb NOT NULL,            -- [{id,type,title,topic,round_key,minutes,done}]
  status      text NOT NULL DEFAULT 'planned' CHECK (status IN ('planned','done','partial','missed')),
  PRIMARY KEY (goal_id, day_index)
);

CREATE TABLE study_log (
  user_id   uuid NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  goal_id   uuid REFERENCES goals(id) ON DELETE CASCADE,
  day       date NOT NULL,
  seconds   int  NOT NULL DEFAULT 0,
  questions int  NOT NULL DEFAULT 0,
  PRIMARY KEY (user_id, day)
);

-- ---------- AI usage (persistent record; Redis holds the hot counters) ----------
CREATE TABLE ai_usage (
  id            bigserial PRIMARY KEY,
  user_id       uuid REFERENCES users(id) ON DELETE SET NULL,
  task          text NOT NULL,
  model         text NOT NULL,
  input_tokens  int NOT NULL DEFAULT 0,
  output_tokens int NOT NULL DEFAULT 0,
  ok            boolean NOT NULL,
  error         text,
  created_at    timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX ai_usage_day_idx ON ai_usage(created_at);
