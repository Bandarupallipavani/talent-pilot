import { mcq } from "./helpers";

const R = "technical_mcq" as const;
const P = ["product", "top-tier"];

export const technicalMcq = [
  // ---------------- JavaScript
  mcq("mcq-js-001", R, "JavaScript", "Types", 1, "What does `typeof null` return in JavaScript?", ['"object"', '"null"', '"undefined"', '"number"'], 0, {
    concept: "typeof returns a string naming the type; null is a primitive but typeof reports \"object\".",
    why: "It's a long-standing bug from the first JS implementation (type tag 0 = object) kept for backward compatibility.",
    mistakes: ["Answering \"null\"", "Using typeof x === 'object' to detect objects without also checking x !== null"],
    tip: "Mention how you'd check it safely: `value === null`.",
    follow: ["How would you reliably check whether a value is a plain object?"],
  }),
  mcq("mcq-js-002", R, "JavaScript", "Array methods", 1, "Which array method returns a NEW array containing only the elements that pass a test?", ["filter()", "map()", "forEach()", "find()"], 0, {
    concept: "filter keeps elements whose callback returns truthy; it never mutates the original.",
    why: "map transforms every element, forEach returns undefined, find returns the first match only.",
  }),
  mcq("mcq-js-003", R, "JavaScript", "Functions", 2, "Which statement about arrow functions is TRUE?", ["They don't have their own `this`; they use `this` from the enclosing scope", "They are hoisted like function declarations", "They can be used as constructors with `new`", "They have their own `arguments` object"], 0, {
    concept: "Arrow functions capture this lexically and have no own this, arguments, super or prototype.",
    why: "That's why they're handy in callbacks but wrong as object methods that rely on this.",
    mistakes: ["Using an arrow function as an object method and expecting this to be the object"],
    follow: ["When would you deliberately avoid an arrow function?"],
  }),
  mcq("mcq-js-004", R, "JavaScript", "Closures & scope", 2, "What does this print?\n```js\nfor (var i = 0; i < 3; i++) {\n  setTimeout(() => console.log(i), 0);\n}\n```", ["3 3 3", "0 1 2", "undefined undefined undefined", "0 0 0"], 0, {
    concept: "var is function-scoped, so all three callbacks close over the same i.",
    why: "The callbacks run after the loop ends, when i is 3. With let, each iteration gets a new binding and it prints 0 1 2.",
    mistakes: ["Assuming setTimeout(…, 0) runs immediately"],
    tip: "Explain both the cause (shared binding) and two fixes (let, or an IIFE capturing i).",
    companies: P,
    follow: ["How would you fix it without using let?"],
  }),
  mcq("mcq-js-005", R, "JavaScript", "Built-ins", 2, "What is the output of `[1, 2, 3].map(parseInt)`?", ["[1, NaN, NaN]", "[1, 2, 3]", "[NaN, NaN, NaN]", "[1, 2, NaN]"], 0, {
    concept: "map passes (element, index, array); parseInt takes (string, radix).",
    why: "parseInt('1', 0) → 1 (radix 0 means auto), parseInt('2', 1) → NaN (invalid radix), parseInt('3', 2) → NaN ('3' is not a binary digit).",
    mistakes: ["Forgetting map passes the index as the second argument"],
    companies: P,
  }),
  mcq("mcq-js-006", R, "JavaScript", "Event loop", 3, "In what order are the letters logged?\n```js\nconsole.log('A');\nsetTimeout(() => console.log('B'), 0);\nPromise.resolve().then(() => console.log('C'));\nconsole.log('D');\n```", ["A D C B", "A B C D", "A C D B", "A D B C"], 0, {
    concept: "Synchronous code runs first, then all microtasks (promise callbacks), then the next macrotask (timers).",
    why: "A and D are synchronous; C is a microtask that drains before the timer task B.",
    mistakes: ["Thinking setTimeout(0) runs before promises"],
    tip: "Name the queues: call stack → microtask queue → task queue.",
    companies: P,
    follow: ["Where would `queueMicrotask` and `process.nextTick` fit in this order?"],
  }),
  mcq("mcq-js-007", R, "JavaScript", "Numbers", 3, "What does `0.1 + 0.2 === 0.3` evaluate to?", ["false", "true", "It throws a TypeError", "NaN"], 0, {
    concept: "JS numbers are IEEE-754 doubles; 0.1 and 0.2 are not exactly representable.",
    why: "0.1 + 0.2 is 0.30000000000000004.",
    edge: ["Money should be stored in integer paise/cents", "Compare floats with a tolerance like Number.EPSILON"],
  }),
  mcq("mcq-js-008", R, "JavaScript", "Closures & scope", 4, "What is logged?\n```js\nfunction counter() {\n  let c = 0;\n  return { inc: () => ++c, get: () => c };\n}\nconst a = counter(), b = counter();\na.inc(); a.inc(); b.inc();\nconsole.log(a.get(), b.get());\n```", ["2 1", "3 3", "2 2", "1 1"], 0, {
    concept: "Each call to counter() creates a new closure with its own c.",
    why: "a's c was incremented twice, b's once.",
    tip: "Closures are how you get private state in JS — say that explicitly.",
  }),
  mcq("mcq-js-009", R, "JavaScript", "Objects", 4, "After `const o = Object.freeze({ a: 1, inner: { b: 2 } })`, which statement is TRUE?", ["`o.inner.b = 3` succeeds because freeze is shallow", "`o.a = 5` succeeds in non-strict mode", "`o.inner = {}` succeeds", "Nothing about o can ever change, including o.inner.b"], 0, {
    concept: "Object.freeze only freezes the object's own properties (shallow).",
    why: "Nested objects stay mutable unless frozen recursively (deep freeze).",
    mistakes: ["Believing freeze is deep", "Confusing const (binding) with immutability (value)"],
  }),

  // ---------------- React
  mcq("mcq-react-001", R, "React", "Fundamentals", 1, "What is the main purpose of React's virtual DOM?", ["To compute the minimal set of real DOM changes after a state update", "To store application state globally", "To make components render on the server", "To replace CSS for styling"], 0, {
    concept: "React renders to an in-memory tree, diffs it with the previous one (reconciliation), and applies only the needed DOM updates.",
    why: "Real DOM operations are comparatively expensive; batching and diffing keeps updates efficient and declarative.",
  }),
  mcq("mcq-react-002", R, "React", "Lists & keys", 2, "Why does React need a stable `key` prop on list items?", ["So reconciliation can match items between renders and preserve their state", "Keys make lists render faster in every case", "Keys are required for CSS selectors", "Keys prevent the component from re-rendering"], 0, {
    concept: "Keys identify which item is which across renders.",
    why: "Using array indexes as keys breaks when items are inserted, removed or reordered — state and inputs attach to the wrong item.",
    mistakes: ["Using Math.random() as a key (new identity every render)", "Using index keys for reorderable lists"],
    follow: ["When is using the index as a key acceptable?"],
  }),
  mcq("mcq-react-003", R, "React", "Hooks", 2, "`useEffect(fn, [])` with an empty dependency array runs…", ["after the first render only (its cleanup runs on unmount)", "before every render", "after every render", "only when the parent re-renders"], 0, {
    concept: "The dependency array controls when an effect re-runs; [] means no dependencies change.",
    why: "In development StrictMode React mounts, unmounts and remounts once to surface missing cleanups — that's expected.",
    mistakes: ["Omitting dependencies the effect actually reads (stale closures)"],
  }),
  mcq("mcq-react-004", R, "React", "State", 3, "With `count` equal to 0, a click handler runs `setCount(count + 1); setCount(count + 1);`. What is `count` after the re-render?", ["1", "2", "0", "React throws an error"], 0, {
    concept: "State updates are batched; both calls read the same stale `count` from this render.",
    why: "Both enqueue 0 + 1. Use the updater form `setCount(c => c + 1)` to get 2.",
    mistakes: ["Expecting state to update synchronously"],
    companies: P,
    follow: ["How does the functional updater form change this?"],
  }),
  mcq("mcq-react-005", R, "React", "Hooks", 3, "What is the difference between `useMemo` and `useCallback`?", ["useMemo caches a computed value; useCallback caches a function identity", "useCallback runs a function after render; useMemo runs before render", "They are identical aliases", "useMemo is for class components only"], 0, {
    concept: "useCallback(fn, deps) is equivalent to useMemo(() => fn, deps).",
    why: "Both exist to avoid redundant work or to keep referentially stable props for memoised children.",
    mistakes: ["Wrapping everything in useMemo — memoisation has its own cost"],
  }),
  mcq("mcq-react-006", R, "React", "Performance", 4, "A child is wrapped in `React.memo`, but it still re-renders every time its parent renders. The parent passes `onSelect={() => select(id)}`. Why?", ["A new function is created each render, so the prop is never shallow-equal", "React.memo only works with class components", "memo components always re-render when the parent does", "Arrow functions cannot be passed as props"], 0, {
    concept: "React.memo shallow-compares props; inline functions and objects get new identities each render.",
    why: "Stabilise the callback with useCallback (and its dependencies) or pass primitive props.",
    tip: "Say how you'd verify: React DevTools Profiler 'why did this render'.",
    companies: P,
  }),
  mcq("mcq-react-007", R, "React", "Hooks", 4, "Which need is best served by `useRef` rather than `useState`?", ["Keeping a mutable value across renders without triggering a re-render", "Displaying a value on screen that changes often", "Sharing state between sibling components", "Triggering an effect when the value changes"], 0, {
    concept: "A ref is a stable mutable container (.current) that survives renders; changing it doesn't re-render.",
    why: "Typical uses: DOM nodes, timers/interval IDs, previous values, latest-callback refs.",
    mistakes: ["Reading ref values during render and expecting the UI to update"],
  }),

  // ---------------- Node.js
  mcq("mcq-node-001", R, "Node.js", "Concurrency model", 1, "Which statement best describes how Node.js handles many concurrent requests?", ["A single-threaded event loop with non-blocking I/O, plus a small thread pool for some operations", "One OS thread per request, like classic Java servlets", "It runs every request in a separate process", "It cannot handle concurrent requests"], 0, {
    concept: "JavaScript runs on one thread; I/O is delegated to the OS or libuv's thread pool and completes via callbacks.",
    why: "That's why Node excels at I/O-bound workloads and struggles with CPU-bound ones on the main thread.",
  }),
  mcq("mcq-node-002", R, "Node.js", "Express", 2, "An Express middleware neither calls `next()` nor sends a response. What happens to the request?", ["It hangs until the client or server times out", "Express automatically calls next()", "Express returns a 404", "Express returns a 500 error"], 0, {
    concept: "Middleware must end the response or pass control with next() / next(err).",
    why: "Express doesn't know the middleware is done, so nothing is sent.",
    mistakes: ["Forgetting `return` after res.send() and then calling next() — 'headers already sent'"],
  }),
  mcq("mcq-node-003", R, "Node.js", "Event loop", 2, "In a CommonJS script run with `node script.js`, what is the output order?\n```js\nsetImmediate(() => console.log('I'));\nprocess.nextTick(() => console.log('N'));\nPromise.resolve().then(() => console.log('P'));\n```", ["N P I", "P N I", "I N P", "N I P"], 0, {
    concept: "After synchronous code, Node drains the nextTick queue, then promise microtasks, then moves to event-loop phases (check phase runs setImmediate).",
    why: "nextTick has priority over promise jobs; setImmediate is a macrotask. (In an ES module the top level itself runs inside a promise job, so P can print before N.)",
    companies: P,
  }),
  mcq("mcq-node-004", R, "Node.js", "Performance", 3, "A request handler resizes large images synchronously and the whole API becomes slow for everyone. What's the best fix?", ["Move the CPU-heavy work to worker_threads or a background job queue", "Wrap the code in an async function", "Increase the libuv thread pool size", "Use res.setTimeout to allow more time"], 0, {
    concept: "CPU-bound work blocks the event loop; marking a function async doesn't make it non-blocking.",
    why: "Offloading to worker threads (or a queue + worker processes) keeps the loop free for I/O.",
    mistakes: ["Thinking `async` moves work to another thread"],
    follow: ["How would you report progress back to the client for a long job?"],
  }),
  mcq("mcq-node-005", R, "Node.js", "Streams", 3, "Why use streams to serve a 2 GB file instead of `fs.readFile`?", ["Memory stays roughly constant and backpressure prevents overwhelming slow clients", "Streams make the disk read faster", "readFile cannot read binary files", "Streams compress data automatically"], 0, {
    concept: "Streams process data chunk by chunk; pipe() handles backpressure.",
    why: "readFile buffers the entire file in memory, which can exhaust the heap under concurrency.",
  }),
  mcq("mcq-node-006", R, "Node.js", "libuv", 4, "Which of these is NOT executed on libuv's thread pool by default?", ["Network socket I/O (TCP)", "fs.readFile", "crypto.pbkdf2", "dns.lookup"], 0, {
    concept: "Network I/O uses the OS's async mechanisms (epoll/kqueue/IOCP); the thread pool serves fs, some crypto, zlib and dns.lookup.",
    why: "That's why many slow fs or crypto calls can saturate the default pool of 4 threads.",
    companies: P,
  }),

  // ---------------- Databases & SQL
  mcq("mcq-db-001", R, "Databases & SQL", "SQL basics", 1, "Which clause filters groups AFTER aggregation?", ["HAVING", "WHERE", "GROUP BY", "ORDER BY"], 0, {
    concept: "WHERE filters rows before grouping; HAVING filters groups after aggregates are computed.",
    why: "e.g. `GROUP BY dept HAVING COUNT(*) > 5`.",
    mistakes: ["Using an aggregate inside WHERE"],
  }),
  mcq("mcq-db-002", R, "Databases & SQL", "Joins", 2, "Table A has 5 rows; 3 of them have a match in B. How many A-rows appear in `A LEFT JOIN B` (assuming one match each)?", ["5 (unmatched rows get NULLs for B's columns)", "3", "8", "2"], 0, {
    concept: "LEFT JOIN keeps every row of the left table.",
    why: "INNER JOIN would return 3; LEFT JOIN returns all 5.",
    edge: ["Multiple matches in B duplicate the A row", "A WHERE condition on B's columns turns the LEFT JOIN back into an INNER JOIN"],
  }),
  mcq("mcq-db-003", R, "Databases & SQL", "Normalization", 2, "Third Normal Form (3NF) mainly removes which problem?", ["Transitive dependencies of non-key columns on the key", "Repeating groups in a column", "Partial dependency on part of a composite key", "All NULL values"], 0, {
    concept: "1NF: atomic values; 2NF: no partial dependencies; 3NF: no transitive dependencies.",
    why: "e.g. storing dept_name in an employees table where dept_id → dept_name.",
  }),
  mcq("mcq-db-004", R, "Databases & SQL", "Indexes", 3, "A table has a composite index on (city, age). Which query can use it most effectively?", ["WHERE city = 'Pune' AND age > 25", "WHERE age > 25", "WHERE age = 30 OR name = 'X'", "WHERE LOWER(city) = 'pune'"], 0, {
    concept: "B-tree composite indexes follow the leftmost-prefix rule.",
    why: "Filtering on city (equality) then age (range) matches the index order. age alone skips the leading column; wrapping a column in a function prevents a normal index from being used.",
    companies: P,
    follow: ["How would you check whether the index is actually used? (EXPLAIN)"],
  }),
  mcq("mcq-db-005", R, "Databases & SQL", "SQL queries", 3, "Which query returns the second-highest DISTINCT salary, even when there are duplicate top salaries?", ["SELECT MAX(salary) FROM emp WHERE salary < (SELECT MAX(salary) FROM emp)", "SELECT salary FROM emp ORDER BY salary DESC LIMIT 1 OFFSET 1", "SELECT MAX(salary) - 1 FROM emp", "SELECT salary FROM emp WHERE salary = 2"], 0, {
    concept: "Exclude the maximum, then take the maximum of what's left.",
    why: "LIMIT/OFFSET without DISTINCT returns the top salary again if two employees share it.",
    companies: ["service", "product"],
    follow: ["Generalise it to the Nth highest — which window function would you use?"],
  }),
  mcq("mcq-db-006", R, "Databases & SQL", "Transactions", 3, "Which is the lowest standard isolation level that prevents dirty reads?", ["READ COMMITTED", "READ UNCOMMITTED", "REPEATABLE READ", "SERIALIZABLE"], 0, {
    concept: "Isolation levels progressively prevent dirty reads, non-repeatable reads and phantoms.",
    why: "READ COMMITTED only shows committed data (the default in PostgreSQL).",
  }),
  mcq("mcq-db-007", R, "Databases & SQL", "SQL basics", 4, "Table t has 10 rows; column `email` is NULL in 3 of them. What do `COUNT(*)` and `COUNT(email)` return?", ["10 and 7", "10 and 10", "7 and 7", "7 and 10"], 0, {
    concept: "COUNT(*) counts rows; COUNT(col) counts non-NULL values.",
    why: "Aggregates other than COUNT(*) ignore NULLs.",
    mistakes: ["Assuming NULL = NULL is true (it's unknown)"],
  }),

  // ---------------- HTTP & Web
  mcq("mcq-web-001", R, "HTTP & Web", "Status codes", 1, "Which HTTP status code means a resource was successfully created?", ["201", "200", "204", "302"], 0, {
    concept: "201 Created, ideally with a Location header pointing to the new resource.",
    why: "200 is generic success; 204 is success with no body.",
  }),
  mcq("mcq-web-002", R, "HTTP & Web", "REST", 2, "Which HTTP method is NOT idempotent?", ["POST", "PUT", "DELETE", "GET"], 0, {
    concept: "Idempotent: repeating the same request has the same effect as doing it once.",
    why: "Two identical POSTs typically create two resources — use idempotency keys for payments.",
    follow: ["How would you make a payment POST endpoint safe to retry?"],
  }),
  mcq("mcq-web-003", R, "HTTP & Web", "Security", 2, "Who enforces CORS (Cross-Origin Resource Sharing)?", ["The browser", "The server's firewall", "The DNS resolver", "The database"], 0, {
    concept: "The server declares allowed origins via headers; the browser decides whether page JavaScript may read the response.",
    why: "curl or server-to-server calls ignore CORS entirely — it's not an auth mechanism.",
    mistakes: ["Treating CORS as server-side protection"],
  }),
  mcq("mcq-web-004", R, "HTTP & Web", "Status codes", 3, "What is the difference between 401 and 403?", ["401: not authenticated (who are you?); 403: authenticated but not allowed", "401: forbidden; 403: not found", "They are interchangeable", "401 is for servers, 403 for clients"], 0, {
    concept: "401 Unauthorized really means unauthenticated; 403 Forbidden means authenticated but lacking permission.",
    why: "Returning the right one helps clients decide whether to re-login or show 'no access'.",
  }),
  mcq("mcq-web-005", R, "HTTP & Web", "Security", 3, "Which cookie attribute prevents JavaScript from reading the cookie through `document.cookie`?", ["HttpOnly", "Secure", "SameSite=Strict", "Path=/"], 0, {
    concept: "HttpOnly hides the cookie from scripts, limiting session theft via XSS.",
    why: "Secure = HTTPS only; SameSite limits cross-site sending (CSRF).",
  }),
  mcq("mcq-web-006", R, "HTTP & Web", "Caching", 4, "What does the response header `Cache-Control: no-cache` mean?", ["Caches may store it but must revalidate with the server before each reuse", "The response must never be stored anywhere", "The response is cached forever", "Only the browser may cache it, not CDNs"], 0, {
    concept: "no-cache = always revalidate (e.g. via ETag); no-store = never store.",
    why: "A very common interview trap — the names are misleading.",
    companies: P,
  }),
  mcq("mcq-web-007", R, "HTTP & Web", "Security", 4, "What is the main risk of storing a JWT access token in localStorage?", ["Any XSS vulnerability lets attacker scripts read and exfiltrate it", "localStorage is cleared on every request", "JWTs are too large for localStorage", "It enables SQL injection"], 0, {
    concept: "localStorage is readable by any script on the origin.",
    why: "HttpOnly cookies (with CSRF protection) or short-lived tokens with rotation reduce the blast radius.",
    follow: ["What new risk do cookies introduce and how do you mitigate it?"],
  }),

  // ---------------- Data structures
  mcq("mcq-ds-001", R, "Data Structures", "Stacks", 1, "Which data structure follows Last-In-First-Out (LIFO)?", ["Stack", "Queue", "Linked list", "Heap"], 0, {
    concept: "A stack pushes and pops at the same end.",
    why: "Used for function calls, undo, and bracket matching.",
  }),
  mcq("mcq-ds-002", R, "Data Structures", "Hashing", 2, "What is the average-case time complexity of a lookup in a well-implemented hash map?", ["O(1)", "O(log n)", "O(n)", "O(n log n)"], 0, {
    concept: "Hashing maps a key directly to a bucket.",
    why: "Worst case is O(n) when many keys collide; good hash functions and resizing keep the average O(1).",
    edge: ["Adversarial inputs causing collisions", "Resizing cost amortised over inserts"],
  }),
  mcq("mcq-ds-003", R, "Data Structures", "Graphs", 2, "Which data structure is used to implement Breadth-First Search?", ["Queue", "Stack", "Priority queue", "Hash set only"], 0, {
    concept: "BFS explores level by level; FIFO order guarantees that.",
    why: "DFS uses a stack (or recursion); Dijkstra uses a priority queue.",
  }),
  mcq("mcq-ds-004", R, "Data Structures", "Trees", 3, "An in-order traversal of a Binary Search Tree visits nodes in…", ["ascending sorted order", "level order", "reverse insertion order", "random order"], 0, {
    concept: "In-order = left, node, right; the BST property puts smaller keys on the left.",
    why: "That's how you validate a BST or find the k-th smallest element.",
  }),
  mcq("mcq-ds-005", R, "Data Structures", "Heaps", 3, "What is the time complexity of building a binary heap from n unsorted elements using bottom-up heapify?", ["O(n)", "O(n log n)", "O(log n)", "O(n²)"], 0, {
    concept: "Most nodes are near the leaves and sift down only a little; the sum is linear.",
    why: "Inserting elements one by one would be O(n log n).",
    companies: P,
  }),
  mcq("mcq-ds-006", R, "Data Structures", "Sorting", 4, "What is quicksort's worst-case time complexity, and when does it happen with a naive first-element pivot?", ["O(n²), when the input is already sorted", "O(n log n), always", "O(n²), when all elements are distinct", "O(n), on sorted input"], 0, {
    concept: "Unbalanced partitions (one side empty) give n + (n−1) + … = O(n²).",
    why: "Random or median-of-three pivots make the worst case very unlikely.",
    follow: ["Why is quicksort often faster than merge sort in practice despite the worst case?"],
  }),

  // ---------------- Operating systems
  mcq("mcq-os-001", R, "Operating Systems", "Processes & threads", 1, "What do threads of the same process share?", ["The same address space (heap, globals, code)", "Separate stacks AND separate heaps", "Nothing — they are fully isolated", "Only the CPU registers"], 0, {
    concept: "Threads share memory but each has its own stack and registers.",
    why: "Shared memory makes communication cheap but requires synchronisation (locks).",
  }),
  mcq("mcq-os-002", R, "Operating Systems", "Deadlocks", 2, "Which is NOT one of the four necessary (Coffman) conditions for deadlock?", ["Starvation", "Mutual exclusion", "Hold and wait", "Circular wait"], 0, {
    concept: "The four conditions: mutual exclusion, hold and wait, no preemption, circular wait.",
    why: "Breaking any one prevents deadlock, e.g. always acquiring locks in a global order breaks circular wait.",
    follow: ["How would you prevent deadlock between two DB transactions?"],
  }),
  mcq("mcq-os-003", R, "Operating Systems", "Scheduling", 3, "Which CPU scheduling algorithm can cause starvation of long jobs?", ["Shortest Job First (SJF)", "Round Robin", "First-Come First-Served", "None of them can starve jobs"], 0, {
    concept: "SJF always prefers short jobs; a stream of them can postpone long jobs indefinitely.",
    why: "Aging (gradually raising priority) is the standard fix.",
  }),
  mcq("mcq-os-004", R, "Operating Systems", "Memory", 3, "What is thrashing?", ["The system spends most of its time paging because processes' working sets don't fit in RAM", "A CPU overheating condition", "Repeated context switches between two threads", "Disk fragmentation"], 0, {
    concept: "When the page-fault rate explodes, CPU utilisation collapses.",
    why: "Fixes: reduce the degree of multiprogramming, add memory, use working-set-aware replacement.",
  }),
  mcq("mcq-os-005", R, "Operating Systems", "Memory", 4, "Belady's anomaly — more page frames causing MORE page faults — can occur with which algorithm?", ["FIFO", "LRU", "Optimal (OPT)", "None of them"], 0, {
    concept: "Stack algorithms (LRU, OPT) can't exhibit Belady's anomaly; FIFO is not a stack algorithm.",
    why: "Classic reference string: 1,2,3,4,1,2,5,1,2,3,4,5 gives 9 faults with 3 frames but 10 with 4 under FIFO.",
  }),

  // ---------------- Computer networks
  mcq("mcq-cn-001", R, "Computer Networks", "OSI model", 1, "At which OSI layer does IP operate?", ["Network layer (3)", "Transport layer (4)", "Data link layer (2)", "Application layer (7)"], 0, {
    concept: "IP handles logical addressing and routing between networks.",
    why: "TCP/UDP are transport (4); Ethernet is data link (2).",
  }),
  mcq("mcq-cn-002", R, "Computer Networks", "Transport", 2, "Which guarantee does TCP provide that UDP does not?", ["Reliable, ordered delivery", "Lower latency", "Broadcast support", "Encryption"], 0, {
    concept: "TCP: connection-oriented, acknowledgements, retransmission, ordering, flow and congestion control.",
    why: "UDP is used where latency matters more than reliability (video calls, DNS, games).",
    mistakes: ["Saying TCP encrypts data — that's TLS"],
  }),
  mcq("mcq-cn-003", R, "Computer Networks", "Application protocols", 2, "Which port does DNS primarily use?", ["53", "80", "443", "22"], 0, {
    concept: "DNS uses UDP/53 for most queries and TCP/53 for large responses and zone transfers.",
    why: "80 = HTTP, 443 = HTTPS, 22 = SSH.",
  }),
  mcq("mcq-cn-004", R, "Computer Networks", "Transport", 3, "What is the correct sequence of a TCP three-way handshake?", ["SYN → SYN-ACK → ACK", "ACK → SYN → SYN-ACK", "SYN → ACK → FIN", "HELLO → ACK → DATA"], 0, {
    concept: "Both sides exchange initial sequence numbers and acknowledge each other.",
    why: "Connection teardown uses FIN/ACK in each direction.",
    follow: ["What is a SYN flood and how is it mitigated?"],
  }),
  mcq("mcq-cn-005", R, "Computer Networks", "Web request lifecycle", 4, "For a first visit to https://example.com, which order is correct?", ["DNS lookup → TCP handshake → TLS handshake → HTTP request", "TCP handshake → DNS lookup → HTTP request → TLS handshake", "TLS handshake → DNS lookup → TCP handshake → HTTP request", "HTTP request → DNS lookup → TCP handshake → TLS handshake"], 0, {
    concept: "You need an IP before connecting, a connection before encrypting, and encryption before sending HTTPS data.",
    why: "With HTTP/3 (QUIC over UDP) the transport and TLS handshakes are combined.",
    companies: P,
  }),

  // ---------------- HTML & CSS
  mcq("mcq-css-001", R, "HTML & CSS", "Semantic HTML", 1, "Which element is semantically intended for a block of primary navigation links?", ["<nav>", "<div class=\"menu\">", "<section>", "<aside>"], 0, {
    concept: "Semantic elements convey meaning to browsers, screen readers and search engines.",
    why: "Screen-reader users can jump straight to <nav> landmarks.",
  }),
  mcq("mcq-css-002", R, "HTML & CSS", "Box model", 2, "With `box-sizing: border-box`, an element with `width: 200px; padding: 20px; border: 5px` takes how much horizontal space (excluding margin)?", ["200px", "250px", "240px", "210px"], 0, {
    concept: "border-box includes padding and border inside the declared width.",
    why: "With the default content-box it would be 200 + 40 + 10 = 250px.",
  }),
  mcq("mcq-css-003", R, "HTML & CSS", "Specificity", 2, "Which selector wins when they conflict? `#title` vs `.a.b.c`", ["#title — one ID beats any number of classes", ".a.b.c — three classes beat one ID", "Whichever comes last in the file", "They are equal"], 0, {
    concept: "Specificity is compared as (IDs, classes/attributes/pseudo-classes, elements).",
    why: "(1,0,0) beats (0,3,0). Source order only breaks ties.",
  }),
  mcq("mcq-css-004", R, "HTML & CSS", "Layout", 3, "An element with `position: absolute` is positioned relative to…", ["its nearest ancestor with a position other than static", "the viewport, always", "its immediate parent, always", "the document body, always"], 0, {
    concept: "The containing block is the nearest positioned ancestor (or the initial containing block if none).",
    why: "That's why you set position: relative on the parent you want to anchor to.",
  }),
  mcq("mcq-css-005", R, "HTML & CSS", "Flexbox", 3, "In a flex container with `flex-direction: column`, `justify-content: center` centres items…", ["vertically (along the main axis, which is now vertical)", "horizontally", "both ways", "it has no effect in column direction"], 0, {
    concept: "justify-content works on the main axis; align-items on the cross axis. flex-direction decides which axis is main.",
    why: "A common bug when switching a row layout to column.",
  }),
];
