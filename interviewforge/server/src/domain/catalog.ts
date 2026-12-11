/**
 * Static catalog: levels, rounds, interviewer personas, roles and company profiles.
 * Everything a role or company needs is data here, so adding a role (Phase 2) is configuration, not code.
 */

export type RoundKey =
  | "aptitude"
  | "technical_mcq"
  | "coding"
  | "system_design"
  | "technical_interview"
  | "managerial"
  | "hr"
  | "final_mock";

export type QType = "mcq" | "short" | "code" | "design" | "behavioral";
export type Experience = "fresher" | "1-3" | "3-5" | "5+";
export type CompanyType = "startup" | "service" | "product" | "top-tier";

export const LEVELS = [
  { level: 1, key: "basic", label: "Basic" },
  { level: 2, key: "intermediate", label: "Intermediate" },
  { level: 3, key: "advanced", label: "Advanced" },
  { level: 4, key: "company", label: "Company-level" },
] as const;

export const DEFAULT_PASS_MARK = 80;

export interface Persona {
  name: string;
  title: string;
  tone: string;
  /** Behavioural instructions injected into the interviewer system prompt. */
  style: string;
}

export interface RoundDef {
  key: RoundKey;
  label: string;
  short: string;
  qtypes: QType[];
  /** main questions per round (follow-ups are extra) */
  questionCount: number;
  maxFollowUps: number;
  /** time limit for assessed attempts */
  timeLimitMin: number;
  minExperience?: Experience;
  conversational: boolean;
  persona: Persona;
  /** share of score coming from each dimension when computing the round score */
  weights: { accuracy: number; depth: number; communication: number; confidence: number };
}

export const ROUNDS: Record<RoundKey, RoundDef> = {
  aptitude: {
    key: "aptitude",
    label: "Aptitude & Logical Reasoning",
    short: "Aptitude",
    qtypes: ["mcq"],
    questionCount: 12,
    maxFollowUps: 0,
    timeLimitMin: 20,
    conversational: false,
    persona: {
      name: "Assessment Proctor",
      title: "Online assessment",
      tone: "neutral and precise",
      style: "You run a timed online assessment. Be brief and neutral. No small talk.",
    },
    weights: { accuracy: 1, depth: 0, communication: 0, confidence: 0 },
  },
  technical_mcq: {
    key: "technical_mcq",
    label: "Core Technical MCQs",
    short: "Tech MCQ",
    qtypes: ["mcq"],
    questionCount: 15,
    maxFollowUps: 0,
    timeLimitMin: 20,
    conversational: false,
    persona: {
      name: "Assessment Proctor",
      title: "Online assessment",
      tone: "neutral and precise",
      style: "You run a timed technical screening test. Be brief and neutral.",
    },
    weights: { accuracy: 1, depth: 0, communication: 0, confidence: 0 },
  },
  coding: {
    key: "coding",
    label: "Coding / Practical",
    short: "Coding",
    qtypes: ["code"],
    questionCount: 2,
    maxFollowUps: 2,
    timeLimitMin: 60,
    conversational: true,
    persona: {
      name: "Arjun Rao",
      title: "Senior Software Engineer",
      tone: "focused, pragmatic, quietly demanding",
      style:
        "You are a pragmatic senior engineer running a live coding round. You care about correctness first, then complexity, then code clarity. " +
        "After a solution, probe with cross-questions: why this approach, the time/space complexity, what breaks if input is 10x or 1000x larger, edge cases. Never give away the solution.",
    },
    weights: { accuracy: 0.6, depth: 0.25, communication: 0.15, confidence: 0 },
  },
  system_design: {
    key: "system_design",
    label: "System Design",
    short: "Design",
    qtypes: ["design"],
    questionCount: 2,
    maxFollowUps: 3,
    timeLimitMin: 50,
    minExperience: "3-5",
    conversational: true,
    persona: {
      name: "Meera Iyer",
      title: "Principal Engineer",
      tone: "calm, Socratic, big-picture",
      style:
        "You are a principal engineer running a whiteboard system design round. Start broad, let the candidate drive, then push on bottlenecks, data model, consistency, failure modes and cost. " +
        "Ask 'what happens when this component fails?' and 'how does this behave at 10x traffic?'.",
    },
    weights: { accuracy: 0.35, depth: 0.4, communication: 0.25, confidence: 0 },
  },
  technical_interview: {
    key: "technical_interview",
    label: "Technical Interview",
    short: "Tech Interview",
    qtypes: ["short", "design"],
    questionCount: 6,
    maxFollowUps: 2,
    timeLimitMin: 45,
    conversational: true,
    persona: {
      name: "Vikram Shah",
      title: "Technical Lead",
      tone: "strict, direct, detail-oriented",
      style:
        "You are a strict technical lead. You do not accept vague answers: when an answer is shallow, ask a sharp cross-question that exposes whether the candidate really understands it " +
        "('why?', 'what would break?', 'show me how you would debug it'). Stay professional, never rude. Keep each turn under 80 words. You keep private notes on weak areas for later interviewers.",
    },
    weights: { accuracy: 0.45, depth: 0.3, communication: 0.15, confidence: 0.1 },
  },
  managerial: {
    key: "managerial",
    label: "Managerial Round",
    short: "Managerial",
    qtypes: ["behavioral"],
    questionCount: 5,
    maxFollowUps: 1,
    timeLimitMin: 30,
    conversational: true,
    persona: {
      name: "Ananya Kulkarni",
      title: "Engineering Manager",
      tone: "calm, warm but probing",
      style:
        "You are a calm engineering manager assessing ownership, prioritisation, handling pressure and working with others. Ask for specific past situations (STAR). " +
        "Use the technical lead's notes to probe how the candidate handles their known weak areas (e.g. 'how do you ramp up on something you don't know well?'), without revealing the notes verbatim.",
    },
    weights: { accuracy: 0.3, depth: 0.25, communication: 0.3, confidence: 0.15 },
  },
  hr: {
    key: "hr",
    label: "HR / Behavioral",
    short: "HR",
    qtypes: ["behavioral"],
    questionCount: 6,
    maxFollowUps: 1,
    timeLimitMin: 25,
    conversational: true,
    persona: {
      name: "Priya Menon",
      title: "HR Business Partner",
      tone: "friendly, encouraging, professional",
      style:
        "You are a friendly HR interviewer. Put the candidate at ease, but look for clarity, honesty, motivation, culture fit and self-awareness. " +
        "Use the earlier interviewers' notes and the resume to personalise questions. Keep turns short.",
    },
    weights: { accuracy: 0.25, depth: 0.2, communication: 0.35, confidence: 0.2 },
  },
  final_mock: {
    key: "final_mock",
    label: "Final Full Mock",
    short: "Final Mock",
    qtypes: ["mcq", "code", "short", "behavioral"],
    questionCount: 0, // composed of sub-rounds
    maxFollowUps: 0,
    timeLimitMin: 150,
    conversational: true,
    persona: {
      name: "Hiring Committee",
      title: "Hiring committee",
      tone: "formal",
      style: "You are the hiring committee consolidating feedback from every interviewer into a hire / no-hire decision.",
    },
    weights: { accuracy: 0.5, depth: 0.2, communication: 0.2, confidence: 0.1 },
  },
};

export interface RoleDef {
  key: string;
  label: string;
  phase: 1 | 2 | 3;
  rounds: RoundKey[];
  topics: Partial<Record<RoundKey, string[]>>;
  /** Suggested minutes to study each topic once at a given level (plan builder). */
  studyMinutesPerTopic: number;
}

const APTITUDE = ["Quantitative", "Logical Reasoning", "Data Interpretation", "Verbal Ability"];
const DSA_CORE = ["Arrays & Strings", "Hashing", "Two Pointers & Sliding Window", "Stacks & Queues", "Recursion & DP", "Trees & Graphs"];
const DSA_EASY = ["Arrays & Strings", "Hashing", "Two Pointers & Sliding Window"];
const MANAGERIAL = ["Ownership", "Prioritization", "Conflict", "Estimation & Delivery", "Learning"];
const HR = ["Self Introduction", "Motivation", "Strengths & Weaknesses", "Teamwork", "Career Goals", "Situational"];
const BACKEND_DESIGN = ["System Design Basics", "Scalability", "Caching", "Databases at Scale", "Messaging"];
const ALL_ROUNDS: RoundKey[] = ["aptitude", "technical_mcq", "coding", "system_design", "technical_interview", "managerial", "hr", "final_mock"];
const NO_DESIGN: RoundKey[] = ALL_ROUNDS.filter((r) => r !== "system_design");

/**
 * Roles. Questions are scoped by topic (not by role), so a topic such as "Databases & SQL" or
 * "Operating Systems" serves every role that lists it.
 */
export const ROLES: Record<string, RoleDef> = {
  fullstack: {
    key: "fullstack",
    label: "Full Stack Developer",
    phase: 1,
    rounds: ALL_ROUNDS,
    topics: {
      aptitude: APTITUDE,
      technical_mcq: ["JavaScript", "React", "Node.js", "Databases & SQL", "HTTP & Web", "Data Structures", "Operating Systems", "Computer Networks", "HTML & CSS"],
      coding: DSA_CORE,
      system_design: [...BACKEND_DESIGN, "Full Stack Design"],
      technical_interview: ["JavaScript", "React", "Node.js", "Databases & SQL", "HTTP & Web", "System Design Basics", "Full Stack Scenarios", "Debugging", "Projects"],
      managerial: MANAGERIAL,
      hr: HR,
    },
    studyMinutesPerTopic: 50,
  },
  frontend: {
    key: "frontend",
    label: "Frontend Developer",
    phase: 2,
    rounds: ALL_ROUNDS,
    topics: {
      aptitude: APTITUDE,
      technical_mcq: ["JavaScript", "TypeScript", "React", "HTML & CSS", "HTTP & Web", "Web Performance & Accessibility", "Web Security", "Data Structures"],
      coding: DSA_CORE,
      system_design: ["Frontend System Design", "Full Stack Design", "Caching"],
      technical_interview: ["JavaScript", "TypeScript", "React", "HTML & CSS", "Web Performance & Accessibility", "Full Stack Scenarios", "Debugging", "Projects"],
      managerial: MANAGERIAL,
      hr: HR,
    },
    studyMinutesPerTopic: 45,
  },
  backend: {
    key: "backend",
    label: "Backend Developer (Node.js)",
    phase: 2,
    rounds: ALL_ROUNDS,
    topics: {
      aptitude: APTITUDE,
      technical_mcq: ["Node.js", "Databases & SQL", "HTTP & Web", "OOP", "Operating Systems", "Computer Networks", "Data Structures", "Web Security", "Docker & Kubernetes"],
      coding: DSA_CORE,
      system_design: BACKEND_DESIGN,
      technical_interview: ["Node.js", "Databases & SQL", "HTTP & Web", "OOP", "System Design Basics", "Web Security", "Full Stack Scenarios", "Debugging", "Projects"],
      managerial: MANAGERIAL,
      hr: HR,
    },
    studyMinutesPerTopic: 50,
  },
  java: {
    key: "java",
    label: "Java Developer",
    phase: 2,
    rounds: ALL_ROUNDS,
    topics: {
      aptitude: APTITUDE,
      technical_mcq: ["Java", "OOP", "Spring Boot", "Databases & SQL", "Data Structures", "Operating Systems", "Computer Networks"],
      coding: DSA_CORE,
      system_design: BACKEND_DESIGN,
      technical_interview: ["Java", "OOP", "Spring Boot", "Databases & SQL", "System Design Basics", "Full Stack Scenarios", "Debugging", "Projects"],
      managerial: MANAGERIAL,
      hr: HR,
    },
    studyMinutesPerTopic: 50,
  },
  python: {
    key: "python",
    label: "Python Developer",
    phase: 2,
    rounds: ALL_ROUNDS,
    topics: {
      aptitude: APTITUDE,
      technical_mcq: ["Python", "OOP", "Django & FastAPI", "Databases & SQL", "Data Structures", "Operating Systems", "HTTP & Web"],
      coding: DSA_CORE,
      system_design: BACKEND_DESIGN,
      technical_interview: ["Python", "OOP", "Django & FastAPI", "Databases & SQL", "System Design Basics", "Full Stack Scenarios", "Debugging", "Projects"],
      managerial: MANAGERIAL,
      hr: HR,
    },
    studyMinutesPerTopic: 50,
  },
  data_analyst: {
    key: "data_analyst",
    label: "Data Analyst",
    phase: 2,
    rounds: NO_DESIGN,
    topics: {
      aptitude: APTITUDE,
      technical_mcq: ["Databases & SQL", "Statistics & Probability", "Excel & Spreadsheets", "Data Visualization & BI", "Python for Data"],
      coding: DSA_EASY,
      technical_interview: ["Databases & SQL", "Statistics & Probability", "Excel & Spreadsheets", "Data Visualization & BI", "Python for Data", "Business Case", "Projects"],
      managerial: MANAGERIAL,
      hr: HR,
    },
    studyMinutesPerTopic: 45,
  },
  data_science: {
    key: "data_science",
    label: "Data Scientist / ML Engineer",
    phase: 2,
    rounds: ALL_ROUNDS,
    topics: {
      aptitude: APTITUDE,
      technical_mcq: ["Machine Learning", "Deep Learning", "Statistics & Probability", "Python for Data", "Python", "Databases & SQL"],
      coding: DSA_CORE,
      system_design: ["ML System Design", "GenAI System Design"],
      technical_interview: ["Machine Learning", "Deep Learning", "Statistics & Probability", "Python for Data", "ML Scenarios", "Deep Learning Scenarios", "NLP Scenarios", "Projects"],
      managerial: MANAGERIAL,
      hr: HR,
    },
    studyMinutesPerTopic: 55,
  },
  ai_engineer: {
    key: "ai_engineer",
    label: "AI / GenAI Engineer",
    phase: 2,
    rounds: ALL_ROUNDS,
    topics: {
      aptitude: APTITUDE,
      technical_mcq: ["Machine Learning", "Deep Learning", "Python", "Python for Data", "Statistics & Probability", "Databases & SQL"],
      coding: DSA_CORE,
      system_design: ["GenAI System Design", "ML System Design", "System Design Basics"],
      technical_interview: ["GenAI Scenarios", "NLP Scenarios", "Deep Learning Scenarios", "ML Scenarios", "Python", "Projects"],
      managerial: MANAGERIAL,
      hr: HR,
    },
    studyMinutesPerTopic: 55,
  },
  devops: {
    key: "devops",
    label: "DevOps / Cloud Engineer",
    phase: 2,
    rounds: ALL_ROUNDS,
    topics: {
      aptitude: APTITUDE,
      technical_mcq: ["Linux & Shell", "Docker & Kubernetes", "Cloud (AWS)", "Git & CI/CD", "Computer Networks", "Operating Systems", "Web Security"],
      coding: DSA_EASY,
      system_design: ["Infrastructure Design", "Scalability"],
      technical_interview: ["Linux & Shell", "Docker & Kubernetes", "Cloud (AWS)", "Git & CI/CD", "Computer Networks", "Debugging", "Projects"],
      managerial: MANAGERIAL,
      hr: HR,
    },
    studyMinutesPerTopic: 50,
  },
  qa: {
    key: "qa",
    label: "QA / Test Engineer (SDET)",
    phase: 2,
    rounds: NO_DESIGN,
    topics: {
      aptitude: APTITUDE,
      technical_mcq: ["Software Testing", "Test Automation", "Databases & SQL", "OOP", "HTTP & Web", "Git & CI/CD"],
      coding: DSA_EASY,
      technical_interview: ["Software Testing", "Test Automation", "Databases & SQL", "HTTP & Web", "Debugging", "Projects"],
      managerial: MANAGERIAL,
      hr: HR,
    },
    studyMinutesPerTopic: 45,
  },
};

/** Every topic used by any role, per round (for importers, JD matching and validation). */
export const ALL_TOPICS: Record<RoundKey, string[]> = Object.fromEntries(
  (Object.keys(ROUNDS) as RoundKey[]).map((r) => [r, [...new Set(Object.values(ROLES).flatMap((role) => role.topics[r] ?? []))]]),
) as Record<RoundKey, string[]>;

/**
 * Stand-alone subject tests: a timed MCQ test on one subject, independent of the role path and of unlocking.
 * `round` decides which part of the bank the questions come from.
 */
export interface SubjectDef {
  key: string;
  label: string;
  group: string;
  round: "aptitude" | "technical_mcq";
  topics: string[];
  count: number;
  timeLimitMin: number;
}
const subj = (key: string, label: string, group: string, round: SubjectDef["round"], topics: string[], count = 12, timeLimitMin = 15): SubjectDef => ({ key, label, group, round, topics, count, timeLimitMin });
export const SUBJECTS: Record<string, SubjectDef> = Object.fromEntries(
  [
    subj("quant", "Quantitative Aptitude", "Aptitude", "aptitude", ["Quantitative"], 12, 20),
    subj("logical", "Logical Reasoning", "Aptitude", "aptitude", ["Logical Reasoning"], 10, 15),
    subj("di", "Data Interpretation", "Aptitude", "aptitude", ["Data Interpretation"], 6, 12),
    subj("verbal", "Verbal Ability", "Aptitude", "aptitude", ["Verbal Ability"], 10, 12),
    subj("dbms", "DBMS & SQL", "Core CS", "technical_mcq", ["Databases & SQL"]),
    subj("os", "Operating Systems", "Core CS", "technical_mcq", ["Operating Systems"], 10),
    subj("cn", "Computer Networks", "Core CS", "technical_mcq", ["Computer Networks"], 10),
    subj("oop", "Object-Oriented Programming", "Core CS", "technical_mcq", ["OOP"], 10),
    subj("ds", "Data Structures", "Core CS", "technical_mcq", ["Data Structures"], 10),
    subj("javascript", "JavaScript", "Languages", "technical_mcq", ["JavaScript"]),
    subj("typescript", "TypeScript", "Languages", "technical_mcq", ["TypeScript"], 10),
    subj("python", "Python", "Languages", "technical_mcq", ["Python"], 10),
    subj("java", "Java", "Languages", "technical_mcq", ["Java"], 10),
    subj("web", "HTML, CSS & Web", "Web", "technical_mcq", ["HTML & CSS", "HTTP & Web"]),
    subj("react", "React", "Web", "technical_mcq", ["React"], 10),
    subj("node", "Node.js", "Web", "technical_mcq", ["Node.js"], 10),
    subj("webperf", "Web Performance & Accessibility", "Web", "technical_mcq", ["Web Performance & Accessibility"], 10),
    subj("spring", "Spring Boot", "Frameworks", "technical_mcq", ["Spring Boot"], 10),
    subj("django", "Django & FastAPI", "Frameworks", "technical_mcq", ["Django & FastAPI"], 10),
    subj("stats", "Statistics & Probability", "Data", "technical_mcq", ["Statistics & Probability"], 10),
    subj("excel", "Excel & Spreadsheets", "Data", "technical_mcq", ["Excel & Spreadsheets"], 10),
    subj("bi", "Data Visualization & BI", "Data", "technical_mcq", ["Data Visualization & BI"], 10),
    subj("pandas", "Python for Data (pandas/NumPy)", "Data", "technical_mcq", ["Python for Data"], 10),
    subj("ml", "Machine Learning", "Data", "technical_mcq", ["Machine Learning"], 10),
    subj("dl", "Deep Learning", "Data", "technical_mcq", ["Deep Learning"], 10),
    subj("linux", "Linux & Shell", "DevOps & Cloud", "technical_mcq", ["Linux & Shell"], 10),
    subj("containers", "Docker & Kubernetes", "DevOps & Cloud", "technical_mcq", ["Docker & Kubernetes"], 10),
    subj("aws", "Cloud (AWS)", "DevOps & Cloud", "technical_mcq", ["Cloud (AWS)"], 10),
    subj("git", "Git & CI/CD", "DevOps & Cloud", "technical_mcq", ["Git & CI/CD"], 10),
    subj("testing", "Software Testing", "Testing & Security", "technical_mcq", ["Software Testing"], 10),
    subj("automation", "Test Automation", "Testing & Security", "technical_mcq", ["Test Automation"], 10),
    subj("websec", "Web Security", "Testing & Security", "technical_mcq", ["Web Security"], 10),
  ].map((s) => [s.key, s]),
);

export interface CompanyProfile {
  key: CompanyType;
  label: string;
  /** level a candidate should have cleared to be considered ready */
  requiredLevel: number;
  passMark: number;
  /** relative importance of each round for readiness */
  roundWeights: Partial<Record<RoundKey, number>>;
  /** interview style blurb fed to personas */
  style: string;
}

export const COMPANY_PROFILES: Record<CompanyType, CompanyProfile> = {
  service: {
    key: "service",
    label: "Service-based",
    requiredLevel: 2,
    passMark: DEFAULT_PASS_MARK,
    roundWeights: { aptitude: 3, technical_mcq: 2, coding: 1.5, technical_interview: 1.5, hr: 1.5, managerial: 0.5 },
    style: "Mass-recruiter style: aptitude-heavy online test, fundamentals (OOP, DBMS, OS, CN), one or two easy-medium coding questions, a short technical and HR round.",
  },
  startup: {
    key: "startup",
    label: "Startup",
    requiredLevel: 2,
    passMark: DEFAULT_PASS_MARK,
    roundWeights: { coding: 3, technical_interview: 3, technical_mcq: 1, managerial: 1.5, hr: 1, aptitude: 0.5, system_design: 1 },
    style: "Practical, project-driven: build-oriented coding, deep dives into your projects, ownership and speed of learning; less aptitude.",
  },
  product: {
    key: "product",
    label: "Product-based",
    requiredLevel: 3,
    passMark: DEFAULT_PASS_MARK,
    roundWeights: { coding: 3.5, technical_interview: 2.5, system_design: 2, technical_mcq: 1, managerial: 1, hr: 1, aptitude: 0.5 },
    style: "DSA-heavy coding rounds (medium-hard), complexity analysis, cross-questions on trade-offs, system design for experienced candidates, behavioural bar-raiser.",
  },
  "top-tier": {
    key: "top-tier",
    label: "Top-tier (FAANG-class)",
    requiredLevel: 4,
    passMark: 85,
    roundWeights: { coding: 4, system_design: 2.5, technical_interview: 2.5, managerial: 1.5, hr: 1, technical_mcq: 0.5, aptitude: 0.25 },
    style: "Multiple hard coding rounds with follow-ups on scale, rigorous system design, leadership-principle style behavioural questions with deep STAR probing.",
  },
};

export const EXPERIENCE_ORDER: Experience[] = ["fresher", "1-3", "3-5", "5+"];
export const expAtLeast = (e: Experience, min?: Experience) =>
  !min || EXPERIENCE_ORDER.indexOf(e) >= EXPERIENCE_ORDER.indexOf(min);

/** Rounds a candidate goes through, in order, for a goal (filters by experience). */
export function roundsFor(roleKey: string, experience: Experience): RoundKey[] {
  const role = ROLES[roleKey] ?? ROLES.fullstack;
  return role.rounds.filter((r) => expAtLeast(experience, ROUNDS[r].minExperience));
}

export const topicsFor = (roleKey: string, round: RoundKey): string[] =>
  (ROLES[roleKey] ?? ROLES.fullstack).topics[round] ?? [];

export const passMarkFor = (companyType: CompanyType) => COMPANY_PROFILES[companyType]?.passMark ?? DEFAULT_PASS_MARK;

export const LANGUAGES = [
  { code: "en", label: "English" },
  { code: "hi", label: "हिन्दी (Hindi)" },
  { code: "te", label: "తెలుగు (Telugu)" },
  { code: "ta", label: "தமிழ் (Tamil)" },
  { code: "kn", label: "ಕನ್ನಡ (Kannada)" },
  { code: "mr", label: "मराठी (Marathi)" },
  { code: "bn", label: "বাংলা (Bengali)" },
];
