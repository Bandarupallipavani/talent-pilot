export type RoundKey = "aptitude" | "technical_mcq" | "coding" | "system_design" | "technical_interview" | "managerial" | "hr" | "final_mock";
export type QType = "mcq" | "short" | "code" | "design" | "behavioral";

export interface User {
  id: string;
  email: string;
  name: string;
  role: "student" | "admin" | "college_admin";
  college_id: string | null;
  language: string;
  tier: string;
}

export interface Catalog {
  roles: { key: string; label: string; phase: number; rounds: RoundKey[] }[];
  rounds: { key: RoundKey; label: string; short: string; persona: { name: string; title: string; tone: string }; question_count: number; time_limit_min: number; min_experience: string | null; qtypes: QType[] }[];
  levels: { level: number; key: string; label: string }[];
  companies: { key: string; label: string; required_level: number; pass_mark: number; style: string }[];
  languages: { code: string; label: string }[];
  ai: { configured: boolean; model: string; circuitOpen: boolean };
  runner: boolean;
}

export interface Goal {
  id: string;
  mode: "role" | "jd";
  role_key: string;
  role_label: string;
  experience: string;
  daily_hours: number;
  company_type: string;
  company_label: string;
  company_name: string | null;
  exam_date: string | null;
  jd_id: string | null;
  has_resume: boolean;
  resume_profile: { skills: string[]; projects: { name: string; tech: string[]; summary: string }[] } | null;
  placed_level: number | null;
  placed_label: string | null;
  rounds: RoundKey[];
  is_active: boolean;
  jd_company?: string | null;
  jd_title?: string | null;
}

export interface Explanation {
  concept: string;
  why: string;
  common_mistakes: string[];
  edge_cases: string[];
  brute_force: string;
  optimal: string;
  complexity: string;
}
export interface Evaluation {
  verdict: "correct" | "partial" | "incorrect";
  scores: { accuracy: number; depth: number; communication: number; confidence: number };
  overall: number;
  model_answer: string;
  correct_option?: number;
  chosen_option?: number;
  explanation: Explanation;
  phrasing_tip: string;
  improvement: string;
  interviewer_reaction: string;
  follow_up: string | null;
  key_points_hit?: string[];
  key_points_missed?: string[];
  tests?: { passed: number; total: number; compile_error?: string; timed_out?: boolean };
  source: "ai" | "rules";
  late?: boolean;
  ungraded?: boolean;
}

export interface Turn {
  id: string;
  idx: number;
  kind: "main" | "follow_up";
  round_key: RoundKey;
  persona: { name: string; title: string };
  topic: string;
  difficulty: number;
  level_label: string;
  intro: string | null;
  prompt: string;
  qtype: QType;
  personalized: "resume" | "jd" | null;
  question: null | {
    id: string;
    options: string[] | null;
    companies: string[];
    year_asked: number | null;
    subtopic: string;
    code: null | {
      function_name: string;
      function_names: { javascript?: string; python?: string };
      signature: { javascript: string; python: string };
      sample_tests: { input: unknown[]; expected: unknown }[];
      total_tests: number;
    };
  };
  draft: string | null;
  answer: string | null;
  answer_meta: any;
  evaluation: Evaluation | null;
  asked_at: string;
  answered_at: string | null;
}

export interface SessionInfo {
  id: string;
  goal_id: string;
  kind: "diagnostic" | "round" | "practice" | "final_mock" | "subject";
  subject: { key: string; label: string } | null;
  round_key: RoundKey;
  current_round: RoundKey;
  level: number;
  level_label: string;
  assessed: boolean;
  status: "active" | "completed" | "abandoned" | "expired";
  started_at: string;
  deadline: number | null;
  progress: { asked: number; total: number };
  score: number | null;
  verdict: string | null;
  report: any;
  integrity: { tab_switches: number; paste_blocked: number };
}

export interface SessionView {
  session: SessionInfo;
  turns: Turn[];
  current: Turn | null;
  resumed?: boolean;
}

export interface RunResult {
  ok: boolean;
  compileError?: string;
  timedOut?: boolean;
  infraError?: string;
  results: { index: number; passed: boolean; hidden: boolean; input?: unknown[]; expected?: unknown; actual?: unknown; error?: string; ms: number }[];
  passed: number;
  total: number;
  stdout: string;
}

export interface PlanTask {
  id: string;
  type: "learn" | "practice" | "round" | "review" | "mock" | "revision";
  title: string;
  minutes: number;
  topic?: string;
  round_key?: RoundKey;
  level?: number;
  done: boolean;
}
export interface PlanDay {
  day_index: number;
  date: string;
  tasks: PlanTask[];
  status: "planned" | "done" | "partial" | "missed";
  moved?: number;
}
