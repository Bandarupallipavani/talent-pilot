/**
 * Skill dictionary: maps free-text skills (from a JD or resume) to catalog topics.
 * Used for JD→topic matching, resume skill detection without AI, and skill-gap analysis.
 */

export const SKILL_TOPICS: { pattern: RegExp; canonical: string; topics: string[] }[] = [
  { pattern: /\b(java ?script|ecmascript|es6|js)\b/i, canonical: "JavaScript", topics: ["JavaScript"] },
  { pattern: /\btype ?script|\bts\b/i, canonical: "TypeScript", topics: ["TypeScript", "JavaScript"] },
  { pattern: /\breact(\.js|js)?\b|\bredux\b|\bnext\.?js\b/i, canonical: "React", topics: ["React"] },
  { pattern: /\bnode(\.js|js)?\b|\bexpress(\.js)?\b|\bnest\.?js\b/i, canonical: "Node.js", topics: ["Node.js"] },
  { pattern: /\b(sql|mysql|postgres(ql)?|oracle db|sqlite|rdbms|dbms)\b/i, canonical: "SQL", topics: ["Databases & SQL"] },
  { pattern: /\b(mongo(db)?|nosql|dynamodb|cassandra)\b/i, canonical: "NoSQL", topics: ["Databases & SQL", "Databases at Scale"] },
  { pattern: /\b(rest(ful)?|http|api design|graphql|web services?)\b/i, canonical: "REST APIs", topics: ["HTTP & Web"] },
  { pattern: /\b(html5?|css3?|tailwind|sass|responsive design|bootstrap)\b/i, canonical: "HTML/CSS", topics: ["HTML & CSS"] },
  { pattern: /\b(web performance|core web vitals|lighthouse|accessibility|a11y|wcag)\b/i, canonical: "Web performance & accessibility", topics: ["Web Performance & Accessibility"] },
  { pattern: /\b(data structures?|algorithms?|dsa|problem[- ]solving|leetcode)\b/i, canonical: "DSA", topics: ["Data Structures", "Arrays & Strings", "Hashing", "Trees & Graphs", "Recursion & DP"] },
  { pattern: /\b(oops?|object[- ]oriented|design patterns?|solid principles)\b/i, canonical: "OOP", topics: ["OOP"] },
  { pattern: /\b(operating systems?|\bos\b|multithreading|concurrency)\b/i, canonical: "Operating Systems", topics: ["Operating Systems"] },
  { pattern: /\b(computer networks?|tcp\/?ip|networking|dns)\b/i, canonical: "Networking", topics: ["Computer Networks"] },
  { pattern: /\b(system design|distributed systems?|microservices?|high[- ]level design|hld|lld)\b/i, canonical: "System Design", topics: ["System Design Basics", "Scalability"] },
  { pattern: /\b(redis|memcached|caching|cdn)\b/i, canonical: "Caching", topics: ["Caching"] },
  { pattern: /\b(kafka|rabbitmq|sqs|pub\/?sub|message queues?|event[- ]driven)\b/i, canonical: "Messaging", topics: ["Messaging"] },
  { pattern: /\b(docker|kubernetes|k8s|containers?|helm)\b/i, canonical: "Docker/Kubernetes", topics: ["Docker & Kubernetes"] },
  { pattern: /\b(ci\/?cd|jenkins|github actions|gitlab ci|devops|git|version control)\b/i, canonical: "Git & CI/CD", topics: ["Git & CI/CD"] },
  { pattern: /\b(aws|azure|gcp|google cloud|cloud|ec2|s3|lambda)\b/i, canonical: "Cloud", topics: ["Cloud (AWS)"] },
  { pattern: /\b(linux|unix|bash|shell scripting)\b/i, canonical: "Linux", topics: ["Linux & Shell"] },
  { pattern: /\b(owasp|web security|xss|csrf|sql injection|penetration testing|appsec)\b/i, canonical: "Web security", topics: ["Web Security"] },
  { pattern: /\b(debugging|troubleshoot|root cause)\b/i, canonical: "Debugging", topics: ["Debugging"] },
  { pattern: /\b(selenium|cypress|playwright|appium|test automation|automation testing)\b/i, canonical: "Test automation", topics: ["Test Automation"] },
  { pattern: /\b(manual testing|software testing|test cases?|qa|quality assurance|regression|jira)\b/i, canonical: "Software testing", topics: ["Software Testing"] },
  { pattern: /\b(unit test|jest|mocha|pytest|junit|tdd)\b/i, canonical: "Unit testing", topics: ["Software Testing"] },
  { pattern: /\b(django|flask|fastapi)\b/i, canonical: "Django/FastAPI", topics: ["Django & FastAPI", "Python"] },
  { pattern: /\bpython\b/i, canonical: "Python", topics: ["Python"] },
  { pattern: /\b(spring( boot)?|hibernate|jpa)\b/i, canonical: "Spring Boot", topics: ["Spring Boot", "Java"] },
  { pattern: /\bjava\b(?!\s*script)/i, canonical: "Java", topics: ["Java", "OOP"] },
  { pattern: /\b(pandas|numpy|jupyter)\b/i, canonical: "pandas/NumPy", topics: ["Python for Data"] },
  { pattern: /\b(statistics|probability|hypothesis testing|a\/b test(ing)?|regression analysis)\b/i, canonical: "Statistics", topics: ["Statistics & Probability"] },
  { pattern: /\b(excel|spreadsheets?|vlookup|pivot tables?|google sheets)\b/i, canonical: "Excel", topics: ["Excel & Spreadsheets"] },
  { pattern: /\b(power ?bi|tableau|looker|dashboards?|data visuali[sz]ation)\b/i, canonical: "BI/Visualization", topics: ["Data Visualization & BI"] },
  { pattern: /\b(machine learning|ml\b|scikit[- ]learn|sklearn|xgboost|classification|clustering)\b/i, canonical: "Machine learning", topics: ["Machine Learning"] },
  { pattern: /\b(deep learning|neural networks?|pytorch|tensorflow|keras|cnn|transformers?)\b/i, canonical: "Deep learning", topics: ["Deep Learning"] },
  { pattern: /\b(nlp|natural language processing|text classification|named entity|ner|sentiment analysis|spacy|hugging ?face)\b/i, canonical: "NLP", topics: ["NLP Scenarios", "Deep Learning"] },
  { pattern: /\b(llms?|large language models?|generative ai|gen ?ai|rag|retrieval[- ]augmented|prompt engineering|langchain|llamaindex|vector (database|db|store)s?|embeddings?|fine[- ]tun(e|ing) llms?|ai agents?)\b/i, canonical: "Generative AI", topics: ["GenAI Scenarios", "GenAI System Design"] },
  { pattern: /\b(communication|stakeholder|collaborat|team ?work)\b/i, canonical: "Communication", topics: ["Teamwork"] },
  { pattern: /\b(ownership|leadership|mentor)\b/i, canonical: "Ownership", topics: ["Ownership"] },
  { pattern: /\b(agile|scrum|sprint|estimation)\b/i, canonical: "Agile delivery", topics: ["Estimation & Delivery", "Prioritization"] },
];

export function detectSkills(text: string): { skill: string; count: number }[] {
  const out: { skill: string; count: number }[] = [];
  for (const s of SKILL_TOPICS) {
    const g = new RegExp(s.pattern.source, s.pattern.flags.includes("g") ? s.pattern.flags : s.pattern.flags + "g");
    const n = (text.match(g) ?? []).length;
    if (n) out.push({ skill: s.canonical, count: n });
  }
  return out.sort((a, b) => b.count - a.count);
}

export function topicsForSkill(skill: string): string[] {
  const hit = SKILL_TOPICS.find((s) => s.pattern.test(skill) || s.canonical.toLowerCase() === skill.toLowerCase());
  return hit?.topics ?? [];
}

export const canonicalSkill = (skill: string) => SKILL_TOPICS.find((s) => s.pattern.test(skill))?.canonical ?? skill.trim();
