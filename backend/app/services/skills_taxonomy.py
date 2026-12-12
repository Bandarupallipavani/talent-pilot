"""Curated skill taxonomy: canonical name -> (category, aliases).

Matching is case-insensitive on word boundaries. Aliases cover common spellings. Extend via admin
or by editing this file; the canonical name is what is stored and compared everywhere.
"""
import re
from functools import lru_cache

# category: language | frontend | backend | data | ml | cloud | devops | database | mobile | testing
#           | security | tools | design | business | methodology | soft
_T: dict[str, tuple[str, list[str]]] = {
    # Languages
    "Python": ("language", ["python3", "python 3"]),
    "Java": ("language", ["core java", "java 8", "java 11", "java 17"]),
    "JavaScript": ("language", ["javascript", "js", "ecmascript", "es6"]),
    "TypeScript": ("language", ["typescript", "ts"]),
    "C": ("language", ["c language", "c programming", "ansi c"]),
    "C++": ("language", ["cpp", "c plus plus"]),
    "C#": ("language", ["c sharp", "csharp"]),
    "Go": ("language", ["golang", "go lang"]),
    "Rust": ("language", []),
    "Ruby": ("language", []),
    "PHP": ("language", []),
    "Kotlin": ("language", []),
    "Swift": ("language", []),
    "Scala": ("language", []),
    "R": ("language", ["r programming", "r language", "rstudio"]),
    "MATLAB": ("language", []),
    "Perl": ("language", []),
    "Bash": ("language", ["shell scripting", "bash scripting", "shell script", "unix shell"]),
    "PowerShell": ("language", []),
    "SQL": ("database", ["structured query language"]),
    "Dart": ("language", []),
    "Elixir": ("language", []),
    "Haskell": ("language", []),
    "Solidity": ("language", []),
    "Verilog": ("language", ["systemverilog"]),
    "VHDL": ("language", []),
    "Assembly": ("language", ["assembly language", "x86 assembly"]),
    # Frontend
    "HTML": ("frontend", ["html5"]),
    "CSS": ("frontend", ["css3"]),
    "React": ("frontend", ["react.js", "reactjs", "react js"]),
    "Next.js": ("frontend", ["nextjs", "next js"]),
    "Angular": ("frontend", ["angularjs", "angular.js"]),
    "Vue.js": ("frontend", ["vue", "vuejs", "vue js", "nuxt", "nuxt.js"]),
    "Svelte": ("frontend", ["sveltekit"]),
    "Redux": ("frontend", ["redux toolkit"]),
    "Tailwind CSS": ("frontend", ["tailwind", "tailwindcss"]),
    "Bootstrap": ("frontend", []),
    "Sass": ("frontend", ["scss"]),
    "jQuery": ("frontend", []),
    "Webpack": ("frontend", []),
    "Vite": ("frontend", []),
    "Figma": ("design", []),
    "UI/UX Design": ("design", ["ui/ux", "ux design", "ui design", "user experience", "user interface design"]),
    "Accessibility": ("frontend", ["wcag", "a11y", "web accessibility"]),
    # Backend
    "Node.js": ("backend", ["nodejs", "node js", "node"]),
    "Express.js": ("backend", ["express", "expressjs", "express js"]),
    "NestJS": ("backend", ["nest.js", "nestjs"]),
    "Django": ("backend", ["django rest framework", "drf"]),
    "Flask": ("backend", []),
    "FastAPI": ("backend", ["fast api"]),
    "Spring Boot": ("backend", ["spring", "springboot", "spring framework", "spring mvc"]),
    "Hibernate": ("backend", ["jpa"]),
    ".NET": ("backend", ["dotnet", "asp.net", ".net core", "asp.net core"]),
    "Ruby on Rails": ("backend", ["rails", "ror"]),
    "Laravel": ("backend", []),
    "GraphQL": ("backend", ["apollo graphql"]),
    "REST APIs": ("backend", ["rest", "restful", "rest api", "restful api", "restful apis", "rest apis", "api development"]),
    "gRPC": ("backend", ["protobuf", "protocol buffers"]),
    "Microservices": ("backend", ["microservice", "micro services", "microservices architecture"]),
    "WebSockets": ("backend", ["websocket", "socket.io"]),
    "System Design": ("backend", ["distributed systems", "high level design", "low level design"]),
    "OAuth": ("security", ["oauth2", "oauth 2.0", "openid connect", "oidc"]),
    "JWT": ("security", ["json web token", "json web tokens"]),
    # Databases
    "PostgreSQL": ("database", ["postgres", "postgresql", "psql"]),
    "MySQL": ("database", ["mariadb"]),
    "MongoDB": ("database", ["mongo", "mongoose"]),
    "Redis": ("database", []),
    "SQLite": ("database", []),
    "Oracle Database": ("database", ["oracle db", "pl/sql", "plsql"]),
    "Microsoft SQL Server": ("database", ["sql server", "mssql", "t-sql", "tsql"]),
    "Cassandra": ("database", ["apache cassandra"]),
    "DynamoDB": ("database", ["amazon dynamodb"]),
    "Elasticsearch": ("database", ["elastic search", "opensearch", "elk stack"]),
    "Firebase": ("database", ["firestore"]),
    "Neo4j": ("database", ["graph database"]),
    "Supabase": ("database", []),
    "Prisma": ("database", []),
    "SQLAlchemy": ("database", []),
    "NoSQL": ("database", []),
    "Database Design": ("database", ["data modeling", "data modelling", "schema design", "normalization"]),
    "Snowflake": ("data", []),
    "BigQuery": ("data", ["google bigquery"]),
    "Redshift": ("data", ["amazon redshift"]),
    # Data engineering / analytics
    "Pandas": ("data", []),
    "NumPy": ("data", ["numpy"]),
    "Apache Spark": ("data", ["spark", "pyspark", "spark sql"]),
    "Hadoop": ("data", ["hdfs", "mapreduce", "hive"]),
    "Apache Kafka": ("data", ["kafka"]),
    "Apache Airflow": ("data", ["airflow"]),
    "dbt": ("data", ["data build tool"]),
    "ETL": ("data", ["elt", "etl pipelines", "data pipelines", "data pipeline"]),
    "Data Analysis": ("data", ["data analytics", "data analyst", "exploratory data analysis", "eda"]),
    "Data Visualization": ("data", ["data visualisation", "dashboards", "dashboarding"]),
    "Tableau": ("data", []),
    "Power BI": ("data", ["powerbi", "power-bi"]),
    "Looker": ("data", []),
    "Excel": ("tools", ["microsoft excel", "ms excel", "advanced excel", "spreadsheets", "vlookup", "pivot tables"]),
    "Statistics": ("data", ["statistical analysis", "hypothesis testing", "probability", "a/b testing"]),
    "Databricks": ("data", []),
    "Data Warehousing": ("data", ["data warehouse", "data warehousing", "star schema"]),
    # ML / AI
    "Machine Learning": ("ml", ["ml", "machine-learning"]),
    "Deep Learning": ("ml", ["neural networks", "neural network", "dl"]),
    "TensorFlow": ("ml", ["tensorflow", "tf2", "keras"]),
    "PyTorch": ("ml", ["torch"]),
    "scikit-learn": ("ml", ["sklearn", "scikit learn"]),
    "Natural Language Processing": ("ml", ["nlp", "natural language processing", "text mining"]),
    "Computer Vision": ("ml", ["opencv", "image processing", "image classification", "object detection"]),
    "Large Language Models": ("ml", ["llm", "llms", "large language model", "gpt", "generative ai", "genai", "gen ai"]),
    "Prompt Engineering": ("ml", []),
    "RAG": ("ml", ["retrieval augmented generation", "retrieval-augmented generation"]),
    "LangChain": ("ml", ["langgraph", "llamaindex", "llama index"]),
    "Hugging Face": ("ml", ["huggingface", "transformers library"]),
    "XGBoost": ("ml", ["lightgbm", "catboost", "gradient boosting"]),
    "MLOps": ("ml", ["mlflow", "kubeflow", "model deployment"]),
    "Reinforcement Learning": ("ml", []),
    "Time Series Analysis": ("ml", ["time series", "forecasting"]),
    "Feature Engineering": ("ml", []),
    "Vector Databases": ("ml", ["pinecone", "pgvector", "faiss", "weaviate", "chromadb", "milvus"]),
    # Cloud / DevOps
    "AWS": ("cloud", ["amazon web services", "ec2", "s3", "aws lambda", "lambda", "cloudformation", "aws cloud"]),
    "Microsoft Azure": ("cloud", ["azure"]),
    "Google Cloud Platform": ("cloud", ["gcp", "google cloud"]),
    "Docker": ("devops", ["containers", "containerization", "dockerfile", "docker compose"]),
    "Kubernetes": ("devops", ["k8s", "helm", "eks", "gke", "aks"]),
    "Terraform": ("devops", ["infrastructure as code", "iac"]),
    "Ansible": ("devops", []),
    "CI/CD": ("devops", ["ci cd", "continuous integration", "continuous deployment", "continuous delivery"]),
    "Jenkins": ("devops", []),
    "GitHub Actions": ("devops", []),
    "GitLab CI": ("devops", ["gitlab ci/cd"]),
    "Linux": ("devops", ["unix", "ubuntu", "centos", "red hat", "rhel"]),
    "Nginx": ("devops", []),
    "Prometheus": ("devops", ["grafana"]),
    "Observability": ("devops", ["monitoring", "logging", "datadog", "new relic", "opentelemetry"]),
    "Serverless": ("cloud", []),
    "Site Reliability Engineering": ("devops", ["sre"]),
    "Networking": ("devops", ["tcp/ip", "dns", "computer networks", "computer networking"]),
    # Tools
    "Git": ("tools", ["github", "gitlab", "bitbucket", "version control"]),
    "Jira": ("tools", ["confluence"]),
    "Postman": ("tools", []),
    "VS Code": ("tools", ["visual studio code"]),
    "Agile": ("methodology", ["scrum", "kanban", "agile methodology", "sprint planning"]),
    "Object-Oriented Programming": ("fundamentals", ["oop", "oops", "object oriented programming", "object-oriented design"]),
    "Data Structures and Algorithms": ("fundamentals", ["data structures", "algorithms", "dsa", "data structures & algorithms"]),
    "Design Patterns": ("fundamentals", ["solid principles"]),
    "Operating Systems": ("fundamentals", ["os concepts"]),
    "DBMS": ("fundamentals", ["database management systems", "database management system"]),
    "Unit Testing": ("testing", ["unit tests", "tdd", "test driven development"]),
    "Pytest": ("testing", []),
    "JUnit": ("testing", ["mockito"]),
    "Jest": ("testing", []),
    "Selenium": ("testing", ["selenium webdriver"]),
    "Cypress": ("testing", []),
    "Playwright": ("testing", []),
    "Manual Testing": ("testing", ["software testing", "qa testing", "quality assurance", "test cases"]),
    "Automation Testing": ("testing", ["test automation", "automated testing"]),
    "API Testing": ("testing", []),
    "Performance Testing": ("testing", ["jmeter", "load testing", "k6"]),
    # Mobile
    "Android": ("mobile", ["android development", "android sdk"]),
    "iOS": ("mobile", ["ios development", "swiftui", "uikit"]),
    "React Native": ("mobile", []),
    "Flutter": ("mobile", []),
    # Security
    "Cybersecurity": ("security", ["cyber security", "information security", "infosec"]),
    "Penetration Testing": ("security", ["pentesting", "ethical hacking", "vapt", "burp suite"]),
    "Network Security": ("security", ["firewalls", "ids/ips"]),
    "SIEM": ("security", ["splunk", "qradar"]),
    "Cryptography": ("security", ["encryption"]),
    "IAM": ("security", ["identity and access management"]),
    "OWASP": ("security", ["owasp top 10"]),
    # Embedded / hardware
    "Embedded Systems": ("embedded", ["embedded c", "microcontrollers", "arduino", "raspberry pi", "rtos"]),
    "IoT": ("embedded", ["internet of things"]),
    "VLSI": ("embedded", []),
    "PCB Design": ("embedded", []),
    "AutoCAD": ("design", []),
    "SolidWorks": ("design", []),
    # Business / product
    "Product Management": ("business", ["product manager", "product roadmap", "product strategy"]),
    "Project Management": ("business", ["pmp", "project planning"]),
    "Business Analysis": ("business", ["business analyst", "requirements gathering", "brd"]),
    "Digital Marketing": ("business", ["seo", "sem", "social media marketing", "google ads"]),
    "Salesforce": ("business", ["crm"]),
    "SAP": ("business", []),
    "Financial Analysis": ("business", ["financial modeling", "financial modelling"]),
    "Content Writing": ("business", ["copywriting", "technical writing"]),
    "Customer Success": ("business", ["account management", "customer support"]),
    "Sales": ("business", ["business development", "lead generation"]),
    # Blockchain
    "Blockchain": ("backend", ["web3", "ethereum", "smart contracts"]),
}

SOFT_SKILLS: dict[str, list[str]] = {
    "Communication": ["communication skills", "verbal communication", "written communication", "communicator"],
    "Teamwork": ["team player", "collaboration", "collaborative", "cross-functional"],
    "Leadership": ["led a team", "team lead", "leading teams", "mentoring", "mentored"],
    "Problem Solving": ["problem-solving", "problem solver", "analytical thinking", "analytical skills"],
    "Time Management": ["prioritization", "deadline-driven"],
    "Adaptability": ["fast learner", "quick learner", "adaptable"],
    "Critical Thinking": [],
    "Attention to Detail": ["detail-oriented", "detail oriented"],
    "Presentation": ["public speaking", "presentations"],
    "Ownership": ["self-motivated", "self-starter", "proactive"],
}

# Aliases that are too ambiguous as bare words in prose; only matched in explicit skill lists.
_AMBIGUOUS = {"go", "r", "c", "ts", "js", "node", "rest", "spring", "lambda", "s3", "ml", "dl", "os concepts",
              "unix", "crm", "monitoring", "logging", "containers", "forecasting", "rails", "express", "github",
              "gitlab", "dns", "torch", "vue", "mongo", "postgres", "probability", "sprint planning", "encryption",
              "firewalls", "gpt", "eda", "sem", "seo", "sales", "brd", "scrum", "kanban", "dashboards", "spark",
              "hive", "tf2", "sre", "keras", "helm"}
# Ambiguous canonical names that must also be restricted to skill lists.
_AMBIGUOUS_CANON = {"Go", "R", "C", "Excel", "Swift", "Rust", "Ruby", "Dart", "Assembly", "Sales", "Statistics",
                    "Networking", "Serverless"}


def _pattern(alias: str) -> str:
    esc = re.escape(alias.lower())
    # Allow flexible whitespace/hyphen/dot between tokens
    esc = esc.replace(r"\ ", r"[\s\-]+")
    return rf"(?<![a-z0-9+#.]){esc}(?![a-z0-9+#])"


@lru_cache
def _compiled() -> list[tuple[str, str, re.Pattern, bool, tuple[str, ...]]]:
    """(canonical, category, pattern, ambiguous, needles). `needles` are the alias's words, each of which must appear
    literally in the text for the pattern to match, so a cheap substring test can skip most of the regexes."""
    out = []
    for canon, (cat, aliases) in _T.items():
        names = {canon.lower(), *[a.lower() for a in aliases]}
        for n in sorted(names, key=len, reverse=True):
            ambiguous = n in _AMBIGUOUS or (n == canon.lower() and canon in _AMBIGUOUS_CANON)
            words = sorted((w for w in n.split(" ") if w), key=len, reverse=True)  # longest (rarest) word first
            out.append((canon, cat, re.compile(_pattern(n)), ambiguous, tuple(words) or (n,)))
    return out


@lru_cache
def _soft_compiled() -> list[tuple[str, re.Pattern]]:
    out = []
    for canon, aliases in SOFT_SKILLS.items():
        for n in {canon.lower(), *aliases}:
            out.append((canon, re.compile(_pattern(n))))
    return out


def canonical(name: str) -> str | None:
    """Map a free-text skill name to its canonical form, or None if unknown."""
    n = name.strip().lower()
    return _alias_index().get(n) if n else None


@lru_cache
def _alias_index() -> dict[str, str]:
    """lower-cased name or alias -> canonical. The first skill in taxonomy order wins, as a linear scan would."""
    idx: dict[str, str] = {}
    for canon, (_, aliases) in _T.items():
        for n in (canon.lower(), *(a.lower() for a in aliases)):
            idx.setdefault(n, canon)
    return idx


def normalize_skill(name: str) -> str:
    """Canonical name if known, else a cleaned title-cased version (keeps user-entered skills)."""
    return canonical(name) or re.sub(r"\s+", " ", name.strip())[:100]


def category(name: str) -> str:
    return _T.get(name, ("other", []))[0]


Candidates = list[tuple[str, str, re.Pattern, bool, tuple[str, ...]]]


def candidates(text: str) -> Candidates:
    """The taxonomy patterns that could match somewhere in `text`. Analysing a long document line by line, pass this
    (computed once for the whole document) to extract_skills so each line is only tested against these few."""
    low = text.lower()
    return [e for e in _compiled() if e[4][0] in low and all(w in low for w in e[4][1:])]


def extract_skills(text: str, skill_list_context: bool = False, cands: Candidates | None = None) -> dict[str, int]:
    """Return {canonical_skill: mention_count}. Ambiguous aliases only count in skill-list context.
    `cands` (from candidates() on a text containing this one) narrows the patterns tried; results are identical."""
    low = text.lower()
    found: dict[str, int] = {}
    for canon, _cat, pat, ambiguous, needles in (_compiled() if cands is None else cands):
        if ambiguous and not skill_list_context:
            continue
        if needles[0] not in low or (len(needles) > 1 and not all(w in low for w in needles[1:])):
            continue  # a word of this alias is absent, so the regex can't match
        hits = len(pat.findall(low))
        if hits:
            found[canon] = max(found.get(canon, 0), hits)
    return found


def extract_soft_skills(text: str) -> list[str]:
    low = text.lower()
    return sorted({canon for canon, pat in _soft_compiled() if pat.search(low)})


def all_skills() -> list[dict]:
    return [{"name": k, "category": v[0]} for k, v in sorted(_T.items())]


# Related-skill graph used to give partial credit and to explain transferable skills.
RELATED: dict[str, set[str]] = {
    "React": {"Next.js", "Redux", "JavaScript", "TypeScript"},
    "Next.js": {"React"},
    "Django": {"Flask", "FastAPI", "Python"},
    "Flask": {"Django", "FastAPI", "Python"},
    "FastAPI": {"Flask", "Django", "Python"},
    "PostgreSQL": {"MySQL", "SQL", "Microsoft SQL Server", "Oracle Database"},
    "MySQL": {"PostgreSQL", "SQL"},
    "AWS": {"Microsoft Azure", "Google Cloud Platform"},
    "Microsoft Azure": {"AWS", "Google Cloud Platform"},
    "Google Cloud Platform": {"AWS", "Microsoft Azure"},
    "TensorFlow": {"PyTorch", "Deep Learning"},
    "PyTorch": {"TensorFlow", "Deep Learning"},
    "Kubernetes": {"Docker"},
    "Jenkins": {"GitHub Actions", "GitLab CI", "CI/CD"},
    "GitHub Actions": {"Jenkins", "GitLab CI", "CI/CD"},
    "Angular": {"React", "Vue.js", "TypeScript"},
    "Vue.js": {"React", "Angular"},
    "Tableau": {"Power BI", "Looker"},
    "Power BI": {"Tableau", "Looker"},
    "Java": {"Kotlin", "Spring Boot"},
    "Kotlin": {"Java", "Android"},
    "Node.js": {"Express.js", "NestJS", "JavaScript"},
    "Express.js": {"Node.js", "NestJS"},
    "Selenium": {"Cypress", "Playwright", "Automation Testing"},
    "Cypress": {"Selenium", "Playwright"},
    "Playwright": {"Selenium", "Cypress"},
    "MongoDB": {"NoSQL", "DynamoDB", "Cassandra"},
    "Apache Spark": {"Hadoop", "Databricks"},
    "Snowflake": {"BigQuery", "Redshift", "Data Warehousing"},
    "BigQuery": {"Snowflake", "Redshift"},
}
