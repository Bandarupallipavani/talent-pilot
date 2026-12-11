import { M } from "./helpers";

const A = M("aptitude");
const T = M("technical_mcq");
const SVC = ["service"];
const P = ["product", "top-tier"];

// ============================================================ Verbal Ability (aptitude round)
export const verbal = [
  A("vrb-001", "Verbal Ability", "Synonyms", 1, "Choose the word closest in meaning to METICULOUS.", ["Careful about every detail", "Quick and careless", "Generous", "Easily angered"],
    "Synonyms: pick the option with the same core meaning, not a loosely related one.", "Meticulous means showing great attention to detail; 'careless' is its opposite.", { companies: SVC }),
  A("vrb-002", "Verbal Ability", "Antonyms", 1, "Choose the word most nearly OPPOSITE in meaning to ABUNDANT.", ["Scarce", "Plentiful", "Ample", "Copious"],
    "Antonyms: eliminate the synonyms first — here three options mean 'a lot'.", "Abundant means existing in large quantities; scarce means insufficient.", { companies: SVC }),
  A("vrb-003", "Verbal Ability", "Error spotting", 2, "Which part of the sentence has an error?\n\"Each of the students (A) / have submitted (B) / their assignment (C) / on time. (D)\"", ["B", "A", "C", "D"],
    "Subject–verb agreement: 'each', 'every', 'either', 'neither' take a singular verb.", "The subject is 'each', so it should be 'has submitted'.", { mistakes: ["Matching the verb to the nearest noun ('students') instead of the real subject"], companies: SVC }),
  A("vrb-004", "Verbal Ability", "Sentence completion", 2, "Fill in the blank: \"Despite repeated warnings, the team ______ to test the release, and the bug reached production.\"", ["neglected", "remembered", "hastened", "insisted"],
    "Read for the logical connector: 'despite warnings… and the bug reached production' signals a failure.", "Only 'neglected' (failed to do) fits the negative outcome; the others imply testing happened.", { companies: SVC }),
  A("vrb-005", "Verbal Ability", "Para jumbles", 3, "Arrange into a coherent paragraph:\nP: As a result, the team moved deployments to small daily batches.\nQ: Large monthly releases often broke several features at once.\nR: Since then, incidents per release have dropped sharply.\nS: Finding which change caused a failure took days.", ["QSPR", "QPSR", "SQPR", "QSRP"],
    "Para jumbles: find the opening statement (introduces the topic), then follow cause → effect connectors ('As a result', 'Since then').", "Q introduces the problem, S elaborates it, P ('As a result') is the response, R ('Since then') the outcome.", { tip: "Look for pronouns and connectors — they can't start a paragraph.", companies: SVC }),
  A("vrb-006", "Verbal Ability", "Reading comprehension", 2, "\"Caching speeds up reads, but every cache is a second copy of the truth. When the source changes and the copy does not, users see stale data.\"\nWhat is the author's main point?", ["Caching improves speed at the cost of possible staleness", "Caches should never be used", "Caches are always slower than databases", "Stale data only happens with bad hardware"],
    "Main idea questions: choose the statement the whole passage supports, not an extreme version of it.", "The passage gives one benefit (speed) and one cost (staleness); 'never use caches' is too extreme.", { companies: SVC }),
  A("vrb-007", "Verbal Ability", "Idioms", 2, "What does the idiom \"to cut corners\" mean?", ["To do something cheaply or carelessly to save time or money", "To take a shorter route", "To reduce a team's size", "To finish exactly on time"],
    "Idioms have figurative meanings that differ from the literal words.", "Cutting corners means skipping proper steps to save effort, usually lowering quality.", { companies: SVC }),
  A("vrb-008", "Verbal Ability", "Prepositions", 1, "Choose the correct preposition: \"She has been working here ___ 2021.\"", ["since", "for", "from", "by"],
    "'Since' marks a point in time; 'for' marks a duration.", "2021 is a point in time, so 'since 2021' (but 'for three years').", { companies: SVC }),
  A("vrb-009", "Verbal Ability", "Active & passive voice", 2, "Change to passive voice: \"The manager approved the proposal.\"", ["The proposal was approved by the manager.", "The proposal is approved by the manager.", "The proposal had been approved by the manager.", "The manager was approved by the proposal."],
    "Passive voice keeps the tense of the active verb: simple past 'approved' → 'was approved'.", "Object becomes subject and the tense stays simple past.", { companies: SVC }),
  A("vrb-010", "Verbal Ability", "Sentence improvement", 3, "Choose the best replacement for the underlined part: \"Neither the developer nor the testers *was aware* of the change.\"", ["were aware", "was aware", "is aware", "has been aware"],
    "With 'neither…nor' / 'either…or', the verb agrees with the nearer subject.", "The nearer subject is 'testers' (plural), so 'were aware'.", { mistakes: ["Always using a singular verb after 'neither'"], companies: SVC }),
  A("vrb-011", "Verbal Ability", "One-word substitution", 2, "One word for: \"a person who can speak several languages\".", ["Polyglot", "Linguist", "Orator", "Interpreter"],
    "One-word substitution: match the exact definition, not a related profession.", "A polyglot knows many languages; a linguist studies language; an interpreter translates speech.", { companies: SVC }),
  A("vrb-012", "Verbal Ability", "Reading comprehension", 3, "\"Most outages are not caused by exotic failures but by ordinary changes: a config edit, a dependency upgrade, a rushed deploy.\"\nWhich statement can be INFERRED?", ["Controlling how changes are rolled out can prevent many outages", "Hardware failure is the leading cause of outages", "Dependency upgrades should be banned", "Exotic failures never happen"],
    "Inference: a conclusion that follows from the passage without adding new claims or going to extremes.", "If ordinary changes cause most outages, safer change management helps. 'Never' and 'banned' overstate it.", { tip: "Eliminate options with absolute words (never, always) unless the passage says so.", companies: SVC }),
];

// ============================================================ Core CS top-ups
export const coreExtra = [
  // ---------- Computer Networks
  T("mcq-cn-006", "Computer Networks", "OSI model", 1, "At which OSI layer do routers primarily operate?", ["Network (Layer 3)", "Data link (Layer 2)", "Transport (Layer 4)", "Application (Layer 7)"],
    "Routers forward packets between networks using IP addresses — Layer 3.", "Switches work at Layer 2 with MAC addresses; TCP/UDP are Layer 4.", { companies: SVC }),
  T("mcq-cn-007", "Computer Networks", "TCP vs UDP", 2, "Which is TRUE of UDP compared with TCP?", ["It has no connection setup and no delivery guarantee", "It guarantees in-order delivery", "It uses a three-way handshake", "It has built-in congestion control"],
    "UDP is a thin, connectionless datagram protocol.", "That's why it's used for DNS lookups, games and video calls where low latency beats retransmission.", { follow: ["Why does a video call prefer UDP?"] }),
  T("mcq-cn-008", "Computer Networks", "Subnetting", 3, "How many usable host addresses does a /26 IPv4 subnet have?", ["62", "64", "30", "126"],
    "Host bits = 32 − 26 = 6 → 2^6 = 64 addresses, minus network and broadcast.", "64 − 2 = 62 usable hosts.", { mistakes: ["Forgetting to subtract the network and broadcast addresses"], companies: SVC }),
  T("mcq-cn-009", "Computer Networks", "Protocols", 1, "Which protocol maps an IP address to a MAC address on a local network?", ["ARP", "DNS", "DHCP", "ICMP"],
    "ARP (Address Resolution Protocol) resolves IPv4 → MAC within a LAN.", "DNS maps names → IPs, DHCP assigns IPs, ICMP carries errors/ping.", { companies: SVC }),
  T("mcq-cn-010", "Computer Networks", "TCP", 3, "What problem does TCP's sliding window primarily solve?", ["Flow control — the sender doesn't overwhelm the receiver's buffer", "Routing packets across networks", "Encrypting data in transit", "Resolving host names"],
    "The receive window advertises how many bytes the receiver can accept.", "It lets several segments be in flight without waiting for each ACK while respecting the receiver's capacity. Congestion control is a separate window (cwnd).", { companies: P, follow: ["How is flow control different from congestion control?"] }),

  // ---------- Operating Systems
  T("mcq-os-006", "Operating Systems", "Scheduling", 1, "Which CPU scheduling algorithm can cause starvation of long processes?", ["Shortest Job First", "First Come First Served", "Round Robin", "None of these"],
    "SJF always picks the shortest job, so long jobs can wait forever if short ones keep arriving.", "Aging (raising priority over time) fixes starvation.", { companies: SVC }),
  T("mcq-os-007", "Operating Systems", "Deadlock", 2, "Which is NOT one of the four necessary conditions for deadlock?", ["Preemption", "Mutual exclusion", "Hold and wait", "Circular wait"],
    "Coffman conditions: mutual exclusion, hold and wait, NO preemption, circular wait.", "If resources can be preempted, deadlock can be broken, so 'preemption' is not a condition — its absence is.", { companies: SVC, follow: ["How does ordering lock acquisition prevent deadlock?"] }),
  T("mcq-os-008", "Operating Systems", "Memory", 2, "What is thrashing?", ["The system spends more time paging than executing processes", "A process using 100% CPU", "Two processes writing the same file", "Disk fragmentation"],
    "Thrashing happens when the working sets of running processes don't fit in RAM.", "Pages are constantly evicted and faulted back in, so CPU utilisation collapses.", { companies: SVC }),
  T("mcq-os-009", "Operating Systems", "Processes & threads", 2, "Threads of the same process share which of these?", ["Heap and global data", "Stack", "Program counter", "Registers"],
    "Each thread has its own stack, registers and program counter; they share the address space (code, heap, globals, open files).", "Sharing the heap is why threads need synchronisation.", { companies: SVC }),
  T("mcq-os-010", "Operating Systems", "Synchronization", 3, "A binary semaphore differs from a mutex mainly because:", ["A mutex has an owner — only the thread that locked it should unlock it", "A semaphore can only be used by one process", "A mutex can count above 1", "They are identical"],
    "Mutex = ownership-based lock; semaphore = signalling counter anyone can post.", "Semaphores suit signalling between threads (producer/consumer); mutexes protect critical sections.", { companies: P }),

  // ---------- Data Structures
  T("mcq-ds-007", "Data Structures", "Heaps", 2, "What is the time complexity of building a binary heap from n unsorted elements using bottom-up heapify?", ["O(n)", "O(n log n)", "O(log n)", "O(n²)"],
    "Most nodes are near the bottom and sift down only a little; the sum is bounded by O(n).", "Inserting one by one is O(n log n), but bottom-up heapify is linear.", { companies: P }),
  T("mcq-ds-008", "Data Structures", "Hash tables", 2, "What is the average-case lookup time in a well-sized hash table?", ["O(1)", "O(log n)", "O(n)", "O(n log n)"],
    "A good hash function spreads keys evenly, so each bucket holds O(1) items on average.", "The worst case is O(n) when many keys collide.", { companies: SVC }),
  T("mcq-ds-009", "Data Structures", "Trees", 1, "Which traversal of a binary search tree visits the keys in sorted order?", ["In-order", "Pre-order", "Post-order", "Level-order"],
    "In-order = left, node, right.", "In a BST, everything left is smaller and everything right is larger, so in-order yields ascending keys.", { companies: SVC }),
  T("mcq-ds-010", "Data Structures", "Graphs", 3, "Which data structure does Dijkstra's algorithm use to efficiently pick the next closest vertex?", ["Min-priority queue (heap)", "Stack", "FIFO queue", "Hash set only"],
    "Dijkstra repeatedly extracts the unvisited vertex with the smallest tentative distance.", "With a binary heap it runs in O((V + E) log V).", { companies: P }),

  // ---------- Databases & SQL
  T("mcq-db-008", "Databases & SQL", "Normalization", 2, "A table is in 2NF when it is in 1NF and:", ["No non-key column depends on only part of a composite key", "It has no NULL values", "It has no foreign keys", "Every column is indexed"],
    "2NF removes partial dependencies on a composite primary key.", "3NF then removes transitive dependencies (non-key → non-key).", { companies: SVC }),
  T("mcq-db-009", "Databases & SQL", "SQL", 1, "Which clause filters groups AFTER aggregation?", ["HAVING", "WHERE", "ORDER BY", "LIMIT"],
    "WHERE filters rows before grouping; HAVING filters groups after GROUP BY.", "e.g. `GROUP BY dept HAVING COUNT(*) > 5`.", { companies: SVC }),
  T("mcq-db-010", "Databases & SQL", "Transactions", 2, "Which ACID property guarantees that a committed transaction survives a crash?", ["Durability", "Atomicity", "Consistency", "Isolation"],
    "Durability = once committed, the change is persisted (e.g. via the write-ahead log).", "Atomicity is all-or-nothing; isolation is about concurrent transactions.", { companies: SVC }),
  T("mcq-db-011", "Databases & SQL", "SQL", 2, "What does `SELECT COUNT(col) FROM t` count?", ["Rows where col is NOT NULL", "All rows including NULLs", "Distinct values of col", "Columns in t"],
    "COUNT(*) counts rows; COUNT(col) skips NULLs; COUNT(DISTINCT col) counts unique non-null values.", "A common trick question in SQL rounds.", { companies: SVC }),
  T("mcq-db-012", "Databases & SQL", "Isolation", 3, "Which anomaly does the READ COMMITTED isolation level still allow?", ["Non-repeatable reads", "Dirty reads", "Lost committed data after crash", "Reading uncommitted rows"],
    "READ COMMITTED prevents dirty reads but a row read twice in one transaction can change between reads.", "REPEATABLE READ prevents that; SERIALIZABLE also prevents phantoms/write skew.", { companies: P }),

  // ---------- JavaScript
  T("mcq-js-010", "JavaScript", "Equality", 1, "What is the result of `0 == '0'` and `0 === '0'`?", ["true and false", "false and true", "true and true", "false and false"],
    "== coerces types before comparing; === compares type and value.", "'0' is coerced to 0 for ==, but number vs string fails ===.", { tip: "Say you default to === and why." }),
  T("mcq-js-011", "JavaScript", "Hoisting", 2, "What happens when you access a `let` variable before its declaration?", ["ReferenceError (temporal dead zone)", "It returns undefined", "It returns null", "It is silently created as a global"],
    "let/const are hoisted but not initialised until their declaration runs — the temporal dead zone.", "var is initialised to undefined at hoisting time, which is why it doesn't throw.", { companies: P }),
  T("mcq-js-012", "JavaScript", "Objects", 2, "What does `Object.freeze(obj)` do to nested objects inside obj?", ["Nothing — freeze is shallow", "Freezes them too", "Deletes them", "Converts them to strings"],
    "freeze prevents adding, removing or changing obj's own properties only.", "Nested objects stay mutable unless you deep-freeze recursively.", { companies: P }),

  // ---------- React
  T("mcq-react-008", "React", "Keys", 1, "Why does React need a `key` prop on list items?", ["To match items between renders so it can update, move or remove them correctly", "To style list items", "To make items focusable", "To sort the list"],
    "Keys give list children a stable identity for reconciliation.", "Using the array index as a key breaks state when items are inserted, removed or reordered.", { mistakes: ["Using Math.random() as a key"] }),
  T("mcq-react-009", "React", "Hooks", 2, "When does a `useEffect(fn, [])` callback run?", ["Once after the first render (and its cleanup on unmount)", "Before every render", "After every render", "Only on unmount"],
    "The dependency array controls when the effect re-runs; [] means no dependencies, so only after mount.", "In development StrictMode React mounts twice to surface missing cleanups.", { companies: P }),
  T("mcq-react-010", "React", "Performance", 3, "What does `React.memo(Component)` do?", ["Skips re-rendering when props are shallowly equal to the previous props", "Caches API responses", "Memoizes the component's state", "Prevents the component from ever re-rendering"],
    "memo is a shallow-props-equality bailout for function components.", "It doesn't help if a parent passes new object/function props every render — pair it with useMemo/useCallback.", { companies: P }),

  // ---------- Node.js
  T("mcq-node-007", "Node.js", "Modules", 1, "Which is TRUE about ES modules (import/export) vs CommonJS (require)?", ["ES module imports are static and can be analysed before running", "require is always asynchronous", "ES modules cannot be used in Node.js", "CommonJS supports top-level await"],
    "ESM import/export is static syntax, enabling tree-shaking and early errors.", "CommonJS require is a synchronous function call at run time.", {}),
  T("mcq-node-008", "Node.js", "Streams", 2, "Why use streams to serve a 2 GB file in Node.js?", ["They process data in chunks, keeping memory low and handling backpressure", "They make the file smaller", "They run on a separate CPU core automatically", "They are required for HTTPS"],
    "Streams read/write chunks instead of buffering the whole file.", "pipe()/pipeline() also handle backpressure when the client is slower than the disk.", { companies: P }),
  T("mcq-node-009", "Node.js", "Event loop", 2, "Which runs first after the current operation: a `process.nextTick` callback or a resolved Promise's `.then` callback?", ["process.nextTick", "The Promise callback", "Whichever was scheduled first", "They run in parallel"],
    "Node drains the nextTick queue before the promise microtask queue.", "Overusing nextTick can starve I/O.", { companies: P }),
  T("mcq-node-010", "Node.js", "Error handling", 2, "In Express 5, what happens when an async route handler's promise rejects?", ["The error is passed to the error-handling middleware automatically", "The process crashes", "The request hangs forever", "Express retries the handler"],
    "Express 5 forwards rejected promises from handlers to next(err).", "In Express 4 you needed a try/catch or a wrapper to call next(err).", {}),
];
