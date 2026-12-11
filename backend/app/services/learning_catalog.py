"""Learning tracks: software architectures and advanced engineering practices.

Each track says what the approach is, when it fits, what it costs, the concepts to learn, and a project to build.
`evidence` lists the GitHub analysis signals (services/github.py) that show the student has already used it, and
`job_terms` are the phrases that show demand for it in job descriptions. Example repositories are never listed here:
they come from a live GitHub search (`example_query`) so they are real and current.
"""
from dataclasses import asdict, dataclass, field


@dataclass(frozen=True)
class Track:
    key: str
    title: str
    category: str  # architecture | engineering
    level: str     # foundation | intermediate | advanced
    summary: str
    when_to_use: list[str]
    trade_offs: list[str]
    concepts: list[str]
    project: dict
    evidence: list[str] = field(default_factory=list)
    job_terms: list[str] = field(default_factory=list)
    example_query: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


TRACKS: list[Track] = [
    Track(
        "layered", "Layered (n-tier) architecture", "architecture", "foundation",
        "Split the code into presentation, business-logic and data-access layers, where each layer only calls the one "
        "below it. Most web frameworks (MVC) start here.",
        ["Most CRUD applications and first versions of a product", "Small teams that want one codebase and one deploy"],
        ["Business rules leak into controllers or SQL if the layers aren't enforced",
         "Every change can touch every layer; large codebases become tightly coupled"],
        ["Separation of concerns", "Controllers vs services vs repositories", "DTOs and validation at the boundary",
         "Transactions in the service layer", "Dependency direction"],
        {"title": "Library management API", "brief": "A REST API for books, members and loans with a clear controller → "
         "service → repository split.", "milestones": ["Model the domain and the database schema",
                                                      "Put every business rule (loan limits, late fees) in the service layer",
                                                      "Unit-test services with an in-memory repository",
                                                      "Add an integration test that runs against a real database"]},
        evidence=["layered"], job_terms=["mvc", "n-tier", "layered architecture", "rest api"],
        example_query="topic:clean-code topic:rest-api stars:>300",
    ),
    Track(
        "modular_monolith", "Modular monolith", "architecture", "intermediate",
        "One deployable application divided into modules with explicit public interfaces and private internals, so "
        "boundaries are as clear as in microservices without the network.",
        ["Growing products that want clear ownership without distributed-systems costs",
         "A stepping stone before extracting services"],
        ["Boundaries need tooling or reviews to stay enforced", "Still one deploy and one scaling unit"],
        ["Bounded contexts", "Module APIs vs internals", "One schema per module", "In-process events between modules",
         "Architecture tests (e.g. ArchUnit, import-linter)"],
        {"title": "E-commerce backend as modules", "brief": "Catalog, cart, orders and payments as separate modules in "
         "one app.", "milestones": ["Give each module its own package, public interface and tables",
                                    "Forbid cross-module imports with an architecture test",
                                    "Publish an in-process OrderPlaced event that payments handles",
                                    "Write down which module would be extracted first, and why"]},
        evidence=["monorepo"], job_terms=["modular monolith", "domain-driven", "ddd", "bounded context"],
        example_query="\"modular monolith\" in:name,description stars:>200",
    ),
    Track(
        "clean_hexagonal", "Clean / hexagonal architecture (ports and adapters)", "architecture", "intermediate",
        "Keep the domain model and use cases at the centre with no framework or database imports. The outside world "
        "(HTTP, databases, queues) plugs in through interfaces (ports) and implementations (adapters).",
        ["Long-lived systems with rich business rules", "Code that must outlive a framework or database choice",
         "Teams that want fast, isolated unit tests of the core"],
        ["More files and indirection than a simple CRUD app needs", "Mapping between domain objects and DTOs or rows"],
        ["Dependency inversion", "Entities and use cases", "Ports (interfaces) and adapters", "Domain vs infrastructure",
         "Testing the core without I/O"],
        {"title": "Expense tracker with swappable adapters", "brief": "The same use cases served by a REST API and a CLI, "
         "storing data in Postgres or in memory.", "milestones": ["Write the domain and use cases with zero framework imports",
                                                                  "Define repository and notifier ports",
                                                                  "Add Postgres and in-memory adapters; test the core with the in-memory one",
                                                                  "Expose the same use cases over HTTP and a CLI"]},
        evidence=["hexagonal"], job_terms=["clean architecture", "hexagonal", "ports and adapters", "solid principles"],
        example_query="topic:clean-architecture stars:>500",
    ),
    Track(
        "microservices", "Microservices", "architecture", "advanced",
        "Independently deployable services, each owning one business capability and its own data, talking over the "
        "network (HTTP/gRPC) or through messages.",
        ["Many teams that need to ship independently", "Parts of the system with very different scaling or reliability needs"],
        ["Distributed-systems failure modes: timeouts, partial failure, retries", "Data consistency across services (sagas)",
         "Operational cost: CI/CD, observability and infrastructure for every service"],
        ["Service boundaries from business capabilities", "Database per service", "API gateway", "Service discovery",
         "Circuit breakers, retries and idempotency", "Sagas and the outbox pattern", "Distributed tracing"],
        {"title": "Food-ordering platform", "brief": "Orders, restaurants, payments and notifications as separate services.",
         "milestones": ["Run three services with their own databases under docker compose",
                        "Add an API gateway and request tracing across services",
                        "Implement the place-order saga with compensation when payment fails",
                        "Inject failures (kill a service, add latency) and show the system degrades gracefully"]},
        evidence=["microservices", "multi_service", "kubernetes"],
        job_terms=["microservices", "micro-services", "distributed systems", "service mesh", "grpc", "api gateway"],
        example_query="topic:microservices stars:>1000",
    ),
    Track(
        "event_driven", "Event-driven architecture and messaging", "architecture", "advanced",
        "Services publish events when something happens and others react asynchronously through a broker such as "
        "Kafka or RabbitMQ, which decouples producers from consumers in time and in code.",
        ["Workflows that fan out to several consumers", "Absorbing load spikes with queues", "Integrating systems loosely"],
        ["Eventual consistency and harder debugging", "Duplicate and out-of-order delivery must be handled",
         "Schemas of events become public contracts"],
        ["Queues vs topics (pub/sub)", "At-least-once delivery and idempotent consumers", "Partitions and ordering",
         "Dead-letter queues and retries", "Event schemas and versioning", "Transactional outbox"],
        {"title": "Notification pipeline", "brief": "A producer emits UserSignedUp and OrderShipped events; separate "
         "consumers send email, update analytics and award points.", "milestones": ["Publish events to Kafka or RabbitMQ from an API",
                                                                                   "Make each consumer idempotent with a processed-events table",
                                                                                   "Add retries with backoff and a dead-letter queue",
                                                                                   "Version an event schema without breaking an old consumer"]},
        evidence=["messaging", "event_driven"], job_terms=["kafka", "rabbitmq", "event-driven", "event driven", "pub/sub", "message queue", "sqs"],
        example_query="topic:event-driven stars:>500",
    ),
    Track(
        "cqrs_es", "CQRS and event sourcing", "architecture", "advanced",
        "CQRS separates the model that changes data (commands) from the models that read it (queries). Event sourcing "
        "stores every change as an event and rebuilds state from them, giving a full audit history.",
        ["Domains that need a complete audit trail (finance, logistics)", "Read and write loads with very different shapes"],
        ["Much more complex than CRUD; easy to over-apply", "Event schema evolution and replays", "Read models are eventually consistent"],
        ["Commands, events and queries", "Aggregates and invariants", "Projections and read models", "Snapshots",
         "Replaying and upcasting events"],
        {"title": "Bank account ledger", "brief": "Accounts whose balance is derived from Deposited / Withdrawn events.",
         "milestones": ["Store events in an append-only table", "Enforce 'no overdraft' inside the aggregate",
                        "Build a balance read model from a projection", "Rebuild the read model from scratch by replaying events"]},
        evidence=["cqrs", "event_sourcing"], job_terms=["cqrs", "event sourcing", "event-sourcing"],
        example_query="topic:event-sourcing topic:cqrs stars:>300",
    ),
    Track(
        "serverless", "Serverless", "architecture", "intermediate",
        "Run code as managed functions triggered by HTTP requests, queues, schedules or storage events, and pay per "
        "execution instead of running servers.",
        ["Spiky or low traffic", "Event glue between managed cloud services", "Small teams without operations staff"],
        ["Cold starts and execution time limits", "Vendor lock-in", "Local testing and debugging are harder"],
        ["Function triggers", "Stateless handlers", "Managed queues and storage", "Infrastructure as code for functions",
         "Cost model and concurrency limits"],
        {"title": "Image-thumbnail service", "brief": "Uploading an image to object storage triggers a function that writes "
         "thumbnails and records metadata.", "milestones": ["Define the function and bucket with IaC (SAM, Serverless Framework or CDK)",
                                                            "Make the handler idempotent when the same event arrives twice",
                                                            "Add a dead-letter queue for failed images",
                                                            "Measure cold-start time and cost per 1,000 images"]},
        evidence=["serverless"], job_terms=["serverless", "aws lambda", "lambda", "azure functions", "cloud functions"],
        example_query="topic:serverless stars:>1000",
    ),
    Track(
        "realtime", "Real-time systems (WebSockets and pub/sub)", "architecture", "intermediate",
        "Push updates to clients as they happen over long-lived connections, with a pub/sub layer so any server "
        "instance can deliver a message to any connected user.",
        ["Chat, collaboration, live dashboards, notifications"],
        ["Stateful connections complicate scaling and deploys", "Back-pressure and reconnect handling"],
        ["WebSockets vs Server-Sent Events vs polling", "Horizontal scaling with Redis pub/sub", "Presence and rooms",
         "Reconnect with backoff and missed-message replay", "Authentication on connect"],
        {"title": "Team chat", "brief": "Rooms, presence and message history that keeps working across several server instances.",
         "milestones": ["Authenticate the socket on connect", "Fan messages out through Redis pub/sub across two instances",
                        "Replay messages a client missed while reconnecting", "Load-test 1,000 concurrent connections"]},
        evidence=["realtime"], job_terms=["websocket", "websockets", "real-time", "realtime", "socket.io"],
        example_query="topic:websocket topic:chat stars:>500",
    ),
    Track(
        "micro_frontends", "Micro-frontends", "architecture", "advanced",
        "Split a large web front end into parts owned and deployed by separate teams, composed at build time or at "
        "run time (for example with module federation).",
        ["Large products with many front-end teams"],
        ["Duplicate dependencies and bigger bundles", "Consistent design and routing across parts is hard"],
        ["Module federation", "Shared design system", "Composition at build vs run time", "Cross-app routing and state"],
        {"title": "Dashboard shell", "brief": "A host app that loads independently deployed 'orders' and 'analytics' apps.",
         "milestones": ["Set up a host and two remotes with module federation", "Share one design-system package",
                        "Deploy one remote without redeploying the host"]},
        evidence=["micro_frontends"], job_terms=["micro-frontend", "micro frontend", "module federation"],
        example_query="topic:micro-frontends stars:>500",
    ),
    Track(
        "testing", "Testing strategy", "engineering", "foundation",
        "Choose what to test at which level (unit, integration, end-to-end, contract) so tests catch real bugs quickly "
        "and stay cheap to maintain.",
        ["Every codebase that will change"],
        ["Too many end-to-end tests are slow and flaky", "Mocks that drift from real behaviour hide bugs"],
        ["Test pyramid", "Test doubles: fakes, stubs and mocks", "Integration tests against real dependencies (Testcontainers)",
         "Consumer-driven contract tests", "Property-based tests", "Coverage vs mutation testing"],
        {"title": "Add a test suite to one of your projects", "brief": "Pick a repository with no tests and make it safe to change.",
         "milestones": ["Unit-test the core logic", "Add integration tests against a real database in a container",
                        "Add one end-to-end test of the main user journey", "Run all of it in CI on every push"]},
        evidence=["testing", "contract_testing"], job_terms=["unit testing", "tdd", "integration testing", "jest", "pytest", "junit", "test automation"],
        example_query="topic:testing-practices stars:>300",
    ),
    Track(
        "delivery", "CI/CD, containers and infrastructure as code", "engineering", "intermediate",
        "Build, test and deploy every change automatically; package the app as a container image; describe the "
        "infrastructure in code so environments can be recreated.",
        ["Any project that is deployed more than once"],
        ["Pipelines and IaC are code that needs maintenance too", "Secrets handling needs care"],
        ["Pipeline stages and caching", "Multi-stage Dockerfiles and non-root images", "Image scanning",
         "Terraform state, modules and plans", "Blue-green and rolling deploys, rollbacks"],
        {"title": "Ship one of your projects properly", "brief": "From git push to a running, health-checked deployment.",
         "milestones": ["Write a multi-stage Dockerfile that runs as a non-root user", "Add a CI workflow: lint, test, build, scan",
                        "Provision the environment with Terraform", "Deploy automatically with a health check and a one-command rollback"]},
        evidence=["ci", "containers", "iac", "kubernetes"],
        job_terms=["ci/cd", "docker", "kubernetes", "terraform", "github actions", "jenkins", "devops", "helm"],
        example_query="topic:devops topic:terraform stars:>500",
    ),
    Track(
        "observability", "Observability", "engineering", "intermediate",
        "Make a running system explain itself through structured logs, metrics and traces, with alerts on what users "
        "actually feel.",
        ["Anything in production, especially distributed systems"],
        ["Telemetry has storage costs; high-cardinality labels get expensive"],
        ["Structured logging with correlation IDs", "RED and USE metrics", "Distributed tracing with OpenTelemetry",
         "SLIs, SLOs and error budgets", "Alerting on symptoms, not causes"],
        {"title": "Instrument a service end to end", "brief": "Add logs, metrics and traces to one of your APIs and build a dashboard.",
         "milestones": ["Emit JSON logs with a request ID", "Expose Prometheus metrics for rate, errors and duration",
                        "Trace a request across two services with OpenTelemetry", "Define one SLO and an alert for it"]},
        evidence=["observability"], job_terms=["observability", "opentelemetry", "prometheus", "grafana", "monitoring", "datadog"],
        example_query="topic:opentelemetry stars:>500",
    ),
    Track(
        "performance", "Performance and caching", "engineering", "intermediate",
        "Find where time actually goes, then fix it with better queries, indexes, caching and asynchronous work.",
        ["Slow pages or endpoints, rising infrastructure cost"],
        ["Caches add invalidation bugs and stale data", "Optimising without measuring wastes effort"],
        ["Profiling", "Query plans and indexes", "N+1 queries", "Cache-aside, TTLs and invalidation", "Load testing (k6, Locust)",
         "Background jobs for slow work"],
        {"title": "Make an endpoint 10× faster", "brief": "Measure, then optimise one slow endpoint in a project of yours.",
         "milestones": ["Load-test it and record p95 latency", "Fix N+1 queries and add the right index",
                        "Add a Redis cache with a clear invalidation rule", "Re-run the load test and write up the before/after"]},
        evidence=["caching"], job_terms=["performance", "caching", "redis", "scalability", "low latency", "high throughput"],
        example_query="topic:system-design stars:>1000",
    ),
    Track(
        "api_design", "API design (REST, GraphQL, gRPC)", "engineering", "intermediate",
        "Design APIs other developers can use safely: consistent resources, pagination, errors and versioning, with "
        "a machine-readable contract.",
        ["Any service with clients you don't control"],
        ["Breaking changes are expensive once clients exist", "GraphQL needs query-cost limits; gRPC needs HTTP/2 tooling"],
        ["Resource modelling and status codes", "Pagination, filtering and idempotency keys", "OpenAPI-first design",
         "GraphQL schemas and resolvers", "gRPC and Protocol Buffers", "Versioning and deprecation"],
        {"title": "Public API for a project of yours", "brief": "Write the OpenAPI spec first, then implement and document it.",
         "milestones": ["Write the OpenAPI spec", "Add cursor pagination and idempotency keys",
                        "Generate a typed client from the spec", "Add a v2 field without breaking v1 clients"]},
        evidence=["api_spec", "graphql"], job_terms=["rest api", "graphql", "grpc", "openapi", "api design"],
        example_query="topic:api-design stars:>300",
    ),
]
BY_KEY = {t.key: t for t in TRACKS}
