"""Trie: prefix trees for words, bits and paths — prefix lookups, prefix counting, autocomplete and trie-guided DFS.
One idea per problem; every problem has an independent brute-force oracle (plain string scans, sets, or direct simulation)."""
from _fam import Fam

T = "Trie"
SVC = ["TCS", "Infosys", "Wipro", "Accenture", "Cognizant"]
PROD = ["Amazon", "Microsoft", "Google", "Flipkart", "Adobe"]


def pp(s):
    """'a: List[int]; k: int' -> [('a', 'List[int]'), ('k', 'int')]"""
    out = []
    for part in s.split(";"):
        n, t = part.split(":", 1)
        out.append((n.strip(), t.strip()))
    return out


def X(title, diff, sub, fn, params, ret, st, sol, brute, hint, appr, time, space, cases, gen, cons=(), comp=None, **kw):
    return dict(title=title, diff=diff, sub=sub, fn=fn, params=pp(params), ret=ret, statement=st, solution=sol, brute=brute,
                hint=hint, approach=appr, time=time, space=space, cases=list(cases), gen=(lambda r, big, v, g=gen: g(r, big)),
                constraints=list(cons), companies=list(comp or PROD), **kw)


def rw(r, lo=1, hi=5, alpha="abc"):
    return "".join(r.choice(alpha) for _ in range(r.randint(lo, hi)))


def wl(r, n, lo=1, hi=5, alpha="abc"):
    return [rw(r, lo, hi, alpha) for _ in range(n)]


def rl(r, n, lo, hi):
    return [r.randint(lo, hi) for _ in range(n)]


def sz(r, big, large, lo=1, hi=10):
    return large if big else r.randint(lo, hi)


ALL = []
A = ALL.append

# ====================================================================== Basic
A(X("Count Words Starting With Each Prefix", "Basic", "Prefix counting", "count_with_prefix", "words: List[str]; prefixes: List[str]", "List[int]",
    "For every string in `prefixes`, return how many entries of `words` start with it (duplicates in `words` count separately).",
    '''
class TrieNode:
    def __init__(self):
        self.children = {}
        self.count = 0                  # how many words pass through this node

def count_with_prefix(words, prefixes):
    root = TrieNode()
    for w in words:
        node = root
        for ch in w:
            node = node.children.setdefault(ch, TrieNode())
            node.count += 1
    out = []
    for p in prefixes:
        node = root
        for ch in p:
            node = node.children.get(ch)
            if node is None:
                break
        out.append(node.count if node else 0)
    return out
''', "def count_with_prefix(words, prefixes):\n    return [sum(w.startswith(p) for w in words) for p in prefixes]\n",
    "Store a counter on every trie node: how many inserted words walked through it.",
    "1) Insert every word into a trie. While walking down for a word, add 1 to the counter of every node you pass — the node for prefix p ends up counting exactly the words that start with p. "
    "2) To answer a prefix, walk down its characters. If a character is missing, no word has this prefix (0); otherwise the counter of the final node is the answer. "
    "3) Each query costs O(len(prefix)) no matter how many words there are — the point of a trie over scanning all words.",
    "O(total word length + total prefix length)", "O(total word length)",
    [(["apple", "app", "apply", "bat"], ["ap", "app", "b", "c"]), (["a"], ["a", "aa"]), (["abc", "abc", "ab"], ["ab", "abc"]), ([], ["x"]), (["car", "cat", "cart"], ["ca", "car", "cart", "carts"])],
    lambda r, big: (wl(r, sz(r, big, 2000, 0, 8), 1, 6), wl(r, sz(r, big, 500, 1, 5), 1, 3)),
    cons=["0 ≤ len(words) ≤ 2000", "1 ≤ len(prefixes) ≤ 2000", "lowercase letters, prefixes non-empty"], comp=SVC + PROD[:2]))

A(X("Longest Common Prefix Using a Trie", "Basic", "Prefix tree", "longest_common_prefix", "strs: List[str]", "str",
    "Return the longest string that is a prefix of every string in the non-empty list `strs` (possibly the empty string). Solve it by inserting the strings into a trie.",
    '''
class TrieNode:
    def __init__(self):
        self.children = {}
        self.end = False

def longest_common_prefix(strs):
    root = TrieNode()
    for w in strs:
        node = root
        for ch in w:
            node = node.children.setdefault(ch, TrieNode())
        node.end = True
    out, node = [], root
    while len(node.children) == 1 and not node.end:   # nobody branches off or stops here
        ch, node = next(iter(node.children.items()))
        out.append(ch)
    return "".join(out)
''', '''
def longest_common_prefix(strs):
    p = strs[0]
    for s in strs[1:]:
        while not s.startswith(p):
            p = p[:-1]
    return p
''', "In the trie, the common prefix is the path from the root down to the first node that branches or where some word ends.",
    "1) Insert all strings into a trie, marking the node where each string ends. "
    "2) Every string starts at the root. As long as the current node has exactly one child and no string ends here, all strings continue with the same character — extend the prefix. "
    "3) Stop at the first node with two or more children (strings disagree) or an end marker (some string is exhausted). "
    "The trie view pays off when you need common prefixes of many subsets or keep adding strings later.",
    "O(total length)", "O(total length)",
    [(["flower", "flow", "flight"],), (["dog", "racecar", "car"],), (["alone"],), (["ab", "abc", ""],), (["same", "same"],)],
    lambda r, big: ((lambda base: [base + rw(r, 0, 3) for _ in range(sz(r, big, 1000, 1, 6))])(rw(r, 0, 4)),),
    cons=["1 ≤ len(strs) ≤ 1000", "0 ≤ len(strs[i]) ≤ 200"], comp=SVC + PROD[:3]))

A(X("Count Distinct Prefixes of a Word List", "Basic", "Prefix tree", "count_distinct_prefixes", "words: List[str]", "int",
    "Return how many different non-empty strings are a prefix of at least one word in `words`. (This is exactly the number of nodes, other than the root, in the trie of the words.)",
    '''
def count_distinct_prefixes(words):
    root, nodes = {}, 0
    for w in words:
        node = root
        for ch in w:
            if ch not in node:
                node[ch] = {}
                nodes += 1                    # a brand-new prefix
            node = node[ch]
    return nodes
''', "def count_distinct_prefixes(words):\n    return len({w[:i] for w in words for i in range(1, len(w) + 1)})\n",
    "Every trie node (except the root) stands for one distinct prefix. Count node creations.",
    "1) A trie shares common prefixes: the path for 'car' is reused by 'cart' and 'care'. So each distinct prefix corresponds to exactly one node. "
    "2) Insert the words into a trie (nested dictionaries work fine) and add 1 whenever a new child node has to be created. "
    "3) The total number of created nodes is the answer — and also the memory a trie of these words needs.",
    "O(total length)", "O(total length)",
    [(["car", "cart", "care", "dog"],), (["a"],), (["ab", "ab"],), (["abc", "ab", "a"],), (["xy", "yx"],)],
    lambda r, big: (wl(r, sz(r, big, 2000, 1, 8), 1, 7),),
    cons=["1 ≤ len(words) ≤ 2000", "1 ≤ len(words[i]) ≤ 50"], comp=SVC + PROD[:2]))

A(X("Consistent Phone List", "Basic", "Prefix tree", "is_consistent", "numbers: List[str]", "bool",
    "A phone list is *consistent* if no number is a prefix of another entry (dialling one number would otherwise call the other first). Identical entries also make the list inconsistent. "
    "Return True if the list of digit strings `numbers` is consistent.",
    '''
class TrieNode:
    def __init__(self):
        self.children = {}
        self.end = False

def is_consistent(numbers):
    root = TrieNode()
    for num in numbers:
        node = root
        for d in num:
            if node.end:                       # an earlier number is a prefix of this one
                return False
            node = node.children.setdefault(d, TrieNode())
        if node.end or node.children:          # duplicate, or this number is a prefix of an earlier one
            return False
        node.end = True
    return True
''', '''
def is_consistent(numbers):
    for i, a in enumerate(numbers):
        for j, b in enumerate(numbers):
            if i != j and b.startswith(a):
                return False
    return True
''', "Insert the numbers one by one. A conflict shows up either as passing an end marker, or as finishing on a node that already has children (or an end marker).",
    "1) Insert numbers into a trie of digits, marking the node where each number ends. "
    "2) While inserting, if you walk through a node that is already marked as an end, an earlier number is a prefix of the current one. "
    "3) After the last digit, if the node is already an end (duplicate) or has children (an earlier number continues past it), the current number is a prefix of an earlier one. "
    "4) Checking both directions during insertion catches every conflict in one pass, whatever the input order.",
    "O(total digits)", "O(total digits)",
    [(["911", "97625999", "91125426"],), (["113", "12340", "123440", "12345", "98346"],), (["5"],), (["12", "12"],), (["1", "2", "3"],)],
    lambda r, big: (list({rw(r, 1, 7 if big else 4, "0123456789"[:4]) for _ in range(sz(r, big, 1500, 1, 6))}),),
    cons=["1 ≤ len(numbers) ≤ 10^4", "each number has 1..10 digits"], comp=SVC + ["Amazon"]))

A(X("Count Words That Are Prefixes of a String", "Basic", "Prefix counting", "count_prefixes_of", "words: List[str]; s: str", "int",
    "Return how many entries of `words` are a prefix of the string `s` (duplicates count separately).",
    '''
class TrieNode:
    def __init__(self):
        self.children = {}
        self.ends = 0                          # how many words end exactly here

def count_prefixes_of(words, s):
    root = TrieNode()
    for w in words:
        node = root
        for ch in w:
            node = node.children.setdefault(ch, TrieNode())
        node.ends += 1
    total, node = 0, root
    for ch in s:                               # every prefix of s is a node on one path
        node = node.children.get(ch)
        if node is None:
            break
        total += node.ends
    return total
''', "def count_prefixes_of(words, s):\n    return sum(s.startswith(w) for w in words)\n",
    "All prefixes of s lie on a single root-to-node path of the trie. Walk it once and add up end counters.",
    "1) Insert every word; at the node where a word finishes, increase an `ends` counter (duplicates increase it again). "
    "2) The prefixes of s are s[:1], s[:2], …, and in the trie they are the nodes on the path spelled by s. "
    "3) Walk that path, adding each node's `ends` value; stop as soon as a character is missing — longer prefixes can't be words either. "
    "Building is O(total word length) and the walk is O(len(s)), so many different s can be checked cheaply.",
    "O(total length + len(s))", "O(total length)",
    [(["a", "b", "c", "ab", "bc", "abc"], "abc"), (["a", "a"], "aa"), (["x"], "abc"), (["abc"], "ab"), (["ab", "ab", "abc", "b"], "abcd")],
    lambda r, big: (wl(r, sz(r, big, 2000, 1, 8), 1, 4), rw(r, 1, 8)),
    cons=["1 ≤ len(words) ≤ 1000", "1 ≤ len(words[i]), len(s) ≤ 10"], comp=SVC + PROD[:2]))

A(X("Longest Dictionary Prefix of Each Query", "Basic", "Prefix tree", "longest_prefix_match", "dictionary: List[str]; queries: List[str]", "List[str]",
    "For each query string, return the longest word of `dictionary` that is a prefix of the query, or the empty string if no dictionary word is a prefix of it. "
    "(Routers do exactly this with IP address prefixes.)",
    '''
class TrieNode:
    def __init__(self):
        self.children = {}
        self.end = False

def longest_prefix_match(dictionary, queries):
    root = TrieNode()
    for w in dictionary:
        node = root
        for ch in w:
            node = node.children.setdefault(ch, TrieNode())
        node.end = True
    out = []
    for q in queries:
        node, best = root, 0
        for i, ch in enumerate(q):
            node = node.children.get(ch)
            if node is None:
                break
            if node.end:
                best = i + 1                   # longest word seen so far on this path
        out.append(q[:best])
    return out
''', '''
def longest_prefix_match(dictionary, queries):
    out = []
    for q in queries:
        cands = [w for w in dictionary if q.startswith(w)]
        out.append(max(cands, key=len) if cands else "")
    return out
''', "Walk the query down the trie and remember the last node that was the end of a word.",
    "1) Insert the dictionary words into a trie and mark word ends. "
    "2) For a query, follow its characters from the root. Each time the current node is a word end, that word is a prefix of the query — remember its length. "
    "3) Stop when a character is missing or the query ends. The last remembered length gives the longest matching word. "
    "4) Cost per query is O(len(query)), independent of the dictionary size.",
    "O(total length)", "O(total dictionary length)",
    [(["a", "ab", "abc", "b"], ["abcd", "b", "c", "ab"]), (["cat", "c"], ["cattle", "dog"]), (["x"], [""]), ([], ["abc"]), (["ab", "abcd"], ["abc", "abcde"])],
    lambda r, big: (wl(r, sz(r, big, 1000, 0, 6), 1, 4), wl(r, sz(r, big, 1000, 1, 6), 1, 6)),
    cons=["0 ≤ len(dictionary) ≤ 1000", "1 ≤ len(queries) ≤ 1000"], comp=["Cisco", "Juniper"] + PROD[:2]))

A(X("Three Smallest Completions of a Prefix", "Basic", "Autocomplete", "three_completions", "words: List[str]; prefix: str", "List[str]",
    "Return up to three distinct words from `words` that start with `prefix`, in alphabetical order (the smallest ones).",
    '''
class TrieNode:
    def __init__(self):
        self.children = {}
        self.end = False

def three_completions(words, prefix):
    root = TrieNode()
    for w in words:
        node = root
        for ch in w:
            node = node.children.setdefault(ch, TrieNode())
        node.end = True
    node = root
    for ch in prefix:
        node = node.children.get(ch)
        if node is None:
            return []
    out = []
    def dfs(node, path):                       # pre-order with sorted children = alphabetical order
        if len(out) == 3:
            return
        if node.end:
            out.append(path)
        for ch in sorted(node.children):
            dfs(node.children[ch], path + ch)
    dfs(node, prefix)
    return out
''', "def three_completions(words, prefix):\n    return sorted({w for w in words if w.startswith(prefix)})[:3]\n",
    "Go to the prefix's node, then do a DFS visiting children in alphabetical order. Pre-order DFS of a trie lists words alphabetically.",
    "1) Build the trie and walk down to the node for `prefix` (no node → no completions). "
    "2) Every word in that node's subtree starts with the prefix. "
    "3) A pre-order DFS that visits children in character order produces words in alphabetical order (a word comes before its own extensions, and 'ab…' before 'ac…'). "
    "4) Record a word when its end marker is reached and stop after three — you never explore the rest of the subtree.",
    "O(total length + answer work)", "O(total length)",
    [(["mobile", "mouse", "moneypot", "monitor", "mousepad"], "mo"), (["a", "ab", "abc", "abd"], "ab"), (["dog"], "cat"), (["x", "x", "xy"], "x"), (["bb", "ba"], "")],
    lambda r, big: (wl(r, sz(r, big, 2000, 1, 9), 1, 5), rw(r, 0, 2)),
    cons=["1 ≤ len(words) ≤ 2000", "0 ≤ len(prefix) ≤ 10"], comp=PROD[:3] + SVC[:2]))

A(X("Dictionary Words in Lexicographic Order", "Basic", "Trie + DFS", "sorted_unique_words", "words: List[str]", "List[str]",
    "Return the distinct words of `words` in lexicographic (dictionary) order, by inserting them into a trie and reading them back with a depth-first traversal.",
    '''
class TrieNode:
    def __init__(self):
        self.children = {}
        self.end = False

def sorted_unique_words(words):
    root = TrieNode()
    for w in words:
        node = root
        for ch in w:
            node = node.children.setdefault(ch, TrieNode())
        node.end = True
    out, stack = [], [(root, "")]
    while stack:                               # iterative pre-order DFS
        node, path = stack.pop()
        if node.end:
            out.append(path)
        for ch in sorted(node.children, reverse=True):   # push reversed so 'a' is popped first
            stack.append((node.children[ch], path + ch))
    return out
''', "def sorted_unique_words(words):\n    return sorted(set(words))\n",
    "A word comes before all words that extend it, and siblings are ordered by character — that is exactly pre-order DFS with sorted children.",
    "1) Insert all words; duplicates just set the same end marker again. "
    "2) Traverse the trie depth-first. Visit a node (output its word if it is an end) before its children, and visit children in increasing character order. "
    "3) This order matches dictionary order: a prefix sorts before its extensions, and two words that first differ at some character are ordered by that character, which is the order of the sibling subtrees. "
    "4) With an explicit stack, push children in reverse order so the smallest is processed first. This is how a trie gives 'sorting for free' (similar to radix sort).",
    "O(total length · log σ)", "O(total length)",
    [(["banana", "apple", "app", "banana"],), (["b", "a"],), (["z"],), (["abc", "ab", "a", "abd"],), (["ca", "c", "cab", "b"],)],
    lambda r, big: (wl(r, sz(r, big, 2000, 1, 9), 1, 5),),
    cons=["1 ≤ len(words) ≤ 2000", "1 ≤ len(words[i]) ≤ 20"], comp=SVC + PROD[:2]))

A(X("Words That Are Not a Prefix of Another Word", "Basic", "Prefix tree", "count_leaf_words", "words: List[str]", "int",
    "Consider the distinct words in `words`. Return how many of them are **not** a prefix of some other (different) word in the list.",
    '''
class TrieNode:
    def __init__(self):
        self.children = {}
        self.end = False

def count_leaf_words(words):
    root = TrieNode()
    for w in words:
        node = root
        for ch in w:
            node = node.children.setdefault(ch, TrieNode())
        node.end = True
    count, stack = 0, [root]
    while stack:
        node = stack.pop()
        if not node.children:                  # a leaf is always the end of a word nobody extends
            count += 1
        stack.extend(node.children.values())
    return count
''', '''
def count_leaf_words(words):
    d = set(words)
    return sum(1 for w in d if not any(o != w and o.startswith(w) for o in d))
''', "A word is a prefix of another exactly when its trie node has children. So count the leaves.",
    "1) Insert all words. A word that some other word extends ends at a node that still has children; a word that nobody extends ends at a leaf. "
    "2) Every leaf of a trie is the end of some word (nodes are only created for word characters). "
    "3) So the answer is the number of leaves — one traversal of the trie. "
    "Example: 'a', 'ab', 'abc', 'b' → leaves for 'abc' and 'b' → 2.",
    "O(total length)", "O(total length)",
    [(["a", "ab", "abc", "b"],), (["x"],), (["ab", "ab"],), (["abc", "abd", "ab"],), (["c", "ca", "cb", "d"],)],
    lambda r, big: (wl(r, sz(r, big, 2000, 1, 9), 1, 5),),
    cons=["1 ≤ len(words) ≤ 2000"], comp=SVC + PROD[:2]))

A(X("Distinct Prefixes at Every Length", "Basic", "Trie + DFS", "prefixes_per_length", "words: List[str]", "List[int]",
    "Let L be the length of the longest word. Return a list of L numbers where entry d − 1 is the number of distinct prefixes of length d among all words in `words` "
    "(equivalently, the number of trie nodes at depth d).",
    '''
def prefixes_per_length(words):
    root = {}
    for w in words:
        node = root
        for ch in w:
            node = node.setdefault(ch, {})
    out, level = [], [root]
    while True:                                # breadth-first, one depth at a time
        level = [child for node in level for child in node.values()]
        if not level:
            return out
        out.append(len(level))
''', '''
def prefixes_per_length(words):
    L = max(map(len, words))
    return [len({w[:d] for w in words if len(w) >= d}) for d in range(1, L + 1)]
''', "Nodes at depth d of a trie are exactly the distinct prefixes of length d. Count them level by level.",
    "1) Build the trie of the words. "
    "2) Traverse it level by level (BFS): start with the root; the next level is all children of the current level's nodes. "
    "3) The size of level d is the number of distinct length-d prefixes. Stop when a level is empty — its depth is one more than the longest word. "
    "This kind of profile tells you how quickly words 'fan out', which is what autocomplete designers look at.",
    "O(total length)", "O(total length)",
    [(["car", "cat", "dog"],), (["a"],), (["ab", "ab", "abc"],), (["xyz", "x", "yz"],), (["ba", "bb", "bc", "a"],)],
    lambda r, big: (wl(r, sz(r, big, 2000, 1, 9), 1, 6),),
    cons=["1 ≤ len(words) ≤ 2000", "1 ≤ len(words[i]) ≤ 50"], comp=SVC + PROD[:1]))

# ====================================================================== Easy
def roots_gen(r, big):
    roots = list({rw(r, 1, 3) for _ in range(sz(r, big, 200, 0, 5))})
    sentence = " ".join(rw(r, 1, 6) for _ in range(sz(r, big, 1500, 1, 7)))
    return (roots, sentence)


A(X("Replace Words With Their Shortest Root", "Easy", "Prefix tree", "replace_words", "roots: List[str]; sentence: str", "str",
    "A *root* can be extended into longer words (root 'help' gives 'helpful'). Replace every word of the space-separated `sentence` by the **shortest** root that is a prefix of it; "
    "keep a word unchanged if no root is its prefix. Return the new sentence.",
    '''
class TrieNode:
    def __init__(self):
        self.children = {}
        self.end = False

def replace_words(roots, sentence):
    trie = TrieNode()
    for w in roots:
        node = trie
        for ch in w:
            node = node.children.setdefault(ch, TrieNode())
        node.end = True
    out = []
    for word in sentence.split(" "):
        node, rep = trie, word
        for i, ch in enumerate(word):
            node = node.children.get(ch)
            if node is None:
                break
            if node.end:                       # first root on the path = shortest root
                rep = word[:i + 1]
                break
        out.append(rep)
    return " ".join(out)
''', '''
def replace_words(roots, sentence):
    out = []
    for word in sentence.split(" "):
        cands = [r for r in roots if word.startswith(r)]
        out.append(min(cands, key=len) if cands else word)
    return " ".join(out)
''', "Put the roots in a trie. For each word, walk down and stop at the first node that ends a root.",
    "1) Insert all roots into a trie with end markers. "
    "2) For each word of the sentence, follow its characters from the root of the trie. "
    "3) The first end marker you meet is the shortest root that prefixes the word — replace the word by it and stop walking. "
    "4) If you fall off the trie (missing character) or the word ends first, keep the word. "
    "Each word costs O(its length) instead of O(number of roots × length).",
    "O(total roots length + len(sentence))", "O(total roots length)",
    [(["cat", "bat", "rat"], "the cattle was rattled by the battery"), (["a", "b", "c"], "aadsfasf absbs bbab cadsfafs"), ([], "hello world"), (["ab", "a"], "abc"), (["xyz"], "xy xyzw")],
    roots_gen, cons=["0 ≤ len(roots) ≤ 1000", "1 ≤ len(sentence) ≤ 10^6", "words separated by single spaces"], comp=PROD + ["Uber"]))


def num_arrays(r, big):
    return (rl(r, 400 if big else r.randint(1, 6), 1, 10**8 if big else 999), rl(r, 400 if big else r.randint(1, 6), 1, 10**8 if big else 999))


A(X("Longest Common Prefix Between Two Integer Arrays", "Easy", "Prefix tree", "longest_common_prefix_pair", "arr1: List[int]; arr2: List[int]", "int",
    "Treat positive integers as digit strings. For every pair (x from arr1, y from arr2) compute the length of the longest common prefix of their digits (e.g. 12345 and 12399 share 123 → 3). "
    "Return the largest such length over all pairs (0 if no pair shares a leading digit).",
    '''
def longest_common_prefix_pair(arr1, arr2):
    root = {}
    for x in arr1:                             # trie of the digit strings of arr1
        node = root
        for d in str(x):
            node = node.setdefault(d, {})
    best = 0
    for y in arr2:
        node, depth = root, 0
        for d in str(y):
            if d not in node:
                break
            node = node[d]
            depth += 1
        best = max(best, depth)
    return best
''', '''
def longest_common_prefix_pair(arr1, arr2):
    best = 0
    for x in arr1:
        for y in arr2:
            a, b, k = str(x), str(y), 0
            while k < min(len(a), len(b)) and a[k] == b[k]:
                k += 1
            best = max(best, k)
    return best
''', "Build a digit trie of one array. Walking the other array's numbers down it gives the best match for each in O(digits).",
    "1) Insert the digit string of every number in arr1 into a trie. "
    "2) For each y in arr2, walk its digits down the trie as far as possible. The depth reached is the longest common prefix of y with *any* number of arr1 — the trie compares against all of them at once. "
    "3) Take the maximum depth over all y. "
    "This turns O(n·m·d) pair comparisons into O((n + m)·d).",
    "O((n + m) · d)", "O(n · d)",
    [([1, 10, 100], [1000]), ([1, 2, 3], [4, 4, 4]), ([5655359], [56554]), ([12, 34], [12, 3]), ([987], [98, 9870])],
    num_arrays, cons=["1 ≤ len(arr1), len(arr2) ≤ 5·10^4", "1 ≤ values ≤ 10^8"], comp=["Google", "Amazon"]))

A(X("Count Pairs Where an Earlier Word Is a Prefix", "Easy", "Prefix counting", "count_prefix_pairs", "words: List[str]", "int",
    "Return the number of index pairs (i, j) with i < j such that words[i] is a prefix of words[j] (a word is a prefix of an identical word).",
    '''
class TrieNode:
    def __init__(self):
        self.children = {}
        self.ends = 0                          # words inserted so far that end here

def count_prefix_pairs(words):
    root, total = TrieNode(), 0
    for w in words:
        node = root
        for ch in w:                           # earlier words that are prefixes of w end on w's path
            node = node.children.setdefault(ch, TrieNode())
            total += node.ends
        node.ends += 1                         # now insert w itself
    return total
''', '''
def count_prefix_pairs(words):
    return sum(words[j].startswith(words[i]) for j in range(len(words)) for i in range(j))
''', "Process words left to right. The earlier words that are prefixes of the current word all end somewhere on its trie path.",
    "1) Keep a trie of the words seen so far, with a counter of how many end at each node. "
    "2) For the next word, walk its path (creating nodes as needed) and add the end counter of every node passed, including the last one — those are exactly the earlier words that are prefixes of it. "
    "3) Then mark the word as ending at its final node. "
    "One pass, O(total length), versus O(n² · L) for checking all pairs.",
    "O(total length)", "O(total length)",
    [(["a", "ab", "abc", "b"],), (["ab", "ab", "ab"],), (["abc", "ab", "a"],), (["x"],), (["a", "ba", "a", "ab"],)],
    lambda r, big: (wl(r, sz(r, big, 2000, 1, 10), 1, 4),),
    cons=["1 ≤ len(words) ≤ 10^5", "1 ≤ len(words[i]) ≤ 10"], comp=["Amazon", "Google"]))


def mapsum_gen(r, big):
    keys = wl(r, 30 if big else 5, 1, 4)
    ops = []
    for _ in range(sz(r, big, 1500, 1, 10)):
        if r.random() < 0.55:
            ops.append(["insert", r.choice(keys), r.randint(1, 50)])
        else:
            ops.append(["sum", rw(r, 1, 2)])
    return (ops,)


A(X("Map Sum With Prefix Queries", "Easy", "Prefix counting", "map_sum", "ops: List[List]", "List[int]",
    "Process `ops` in order. `[\"insert\", key, val]` sets the value of `key` to `val` (replacing any old value of the same key). "
    "`[\"sum\", prefix]` asks for the total value of all keys that start with `prefix`. Return the answers to the sum operations in order.",
    '''
class TrieNode:
    def __init__(self):
        self.children = {}
        self.total = 0                         # sum of values of keys below this node

def map_sum(ops):
    root, value, out = TrieNode(), {}, []
    for op in ops:
        if op[0] == "insert":
            key, val = op[1], op[2]
            delta = val - value.get(key, 0)    # replacing a key only changes totals by the difference
            value[key] = val
            node = root
            for ch in key:
                node = node.children.setdefault(ch, TrieNode())
                node.total += delta
        else:
            node = root
            for ch in op[1]:
                node = node.children.get(ch)
                if node is None:
                    break
            out.append(node.total if node else 0)
    return out
''', '''
def map_sum(ops):
    value, out = {}, []
    for op in ops:
        if op[0] == "insert":
            value[op[1]] = op[2]
        else:
            out.append(sum(v for k, v in value.items() if k.startswith(op[1])))
    return out
''', "Keep a running total on each trie node. Overwriting a key should add only the difference between the new and old value.",
    "1) Each trie node stores the total value of all keys that pass through it. "
    "2) Insert: compute delta = new value − old value of the key (0 if it is new), store the new value in a hash map, and add delta to every node on the key's path. Adding the full value again would double count an overwritten key. "
    "3) Sum: walk down the prefix; the node's total is the answer (0 if the path doesn't exist). "
    "Both operations cost O(length of the string).",
    "O(total op length)", "O(total key length)",
    [([["insert", "apple", 3], ["sum", "ap"], ["insert", "app", 2], ["sum", "ap"]],), ([["insert", "a", 1], ["insert", "a", 5], ["sum", "a"]],), ([["sum", "x"]],), ([["insert", "ab", 2], ["sum", "abc"], ["sum", "a"]],), ([["insert", "b", 4], ["insert", "ba", 1], ["insert", "b", 2], ["sum", "b"]],)],
    mapsum_gen, cons=["1 ≤ len(ops) ≤ 5000", "1 ≤ len(key), len(prefix) ≤ 50", "1 ≤ val ≤ 1000"], comp=["Amazon", "Google", "Akuna"]))

A(X("Shortest Unique Prefix for Every Word", "Easy", "Prefix counting", "shortest_unique_prefix", "words: List[str]", "List[str]",
    "The words in `words` are distinct. For each word, return its shortest prefix that is not a prefix of any other word in the list. "
    "If every prefix of a word is shared (the word is a prefix of another word), return the whole word.",
    '''
class TrieNode:
    def __init__(self):
        self.children = {}
        self.count = 0                         # words passing through

def shortest_unique_prefix(words):
    root = TrieNode()
    for w in words:
        node = root
        for ch in w:
            node = node.children.setdefault(ch, TrieNode())
            node.count += 1
    out = []
    for w in words:
        node = root
        for i, ch in enumerate(w):
            node = node.children[ch]
            if node.count == 1:                # only w goes through here
                out.append(w[:i + 1])
                break
        else:
            out.append(w)
    return out
''', '''
def shortest_unique_prefix(words):
    out = []
    for i, w in enumerate(words):
        for L in range(1, len(w) + 1):
            p = w[:L]
            if not any(j != i and o.startswith(p) for j, o in enumerate(words)):
                out.append(p)
                break
        else:
            out.append(w)
    return out
''', "Count how many words pass through each trie node. The shortest unique prefix ends at the first node on the word's path with count 1.",
    "1) Insert all words, incrementing a pass-through counter on every node of each path. "
    "2) A prefix p is unique to word w exactly when its node's counter is 1 (only w walks through it). "
    "3) Walk each word's path again and stop at the first node with counter 1 — that prefix is the shortest unique one. "
    "4) If the walk reaches the end of the word without finding counter 1, some other word extends w, so return w itself. "
    "Classic use: the shortest abbreviations that still identify each command or contact.",
    "O(total length)", "O(total length)",
    [(["zebra", "dog", "duck", "dove"],), (["geeksgeeks", "geeksquiz", "geeksforgeeks"],), (["alone"],), (["ab", "abc", "b"],), (["car", "cat", "cart"],)],
    lambda r, big: (list(dict.fromkeys(wl(r, sz(r, big, 1500, 1, 8), 1, 6))),),
    cons=["1 ≤ len(words) ≤ 10^4", "words are distinct"], comp=["Amazon", "Microsoft", "Google"]))

A(X("Index Pairs of Dictionary Words in a Text", "Easy", "Prefix tree", "index_pairs", "text: str; words: List[str]", "List[List[int]]",
    "Return every pair [i, j] such that the substring text[i..j] (inclusive) is one of `words`. Sort the pairs by i, then by j.",
    '''
class TrieNode:
    def __init__(self):
        self.children = {}
        self.end = False

def index_pairs(text, words):
    root = TrieNode()
    for w in words:
        node = root
        for ch in w:
            node = node.children.setdefault(ch, TrieNode())
        node.end = True
    out = []
    for i in range(len(text)):                 # try every start, walk the trie as far as it allows
        node = root
        for j in range(i, len(text)):
            node = node.children.get(text[j])
            if node is None:
                break
            if node.end:
                out.append([i, j])
    return out
''', '''
def index_pairs(text, words):
    ws = set(words)
    return [[i, j] for i in range(len(text)) for j in range(i, len(text)) if text[i:j + 1] in ws]
''', "From each start position, walk the trie along the text. Every end marker you pass is a dictionary word starting there.",
    "1) Build a trie of the words. "
    "2) For each start i, follow text[i], text[i + 1], … down the trie. Each time the current node ends a word, record [i, j]. "
    "3) Stop as soon as the text character is not a child — no longer word can start at i either. "
    "4) Starts are processed in order and j grows within a start, so the output is already sorted. "
    "The walk from each start is bounded by the longest word, so the cost is O(n · maxLen) instead of checking every substring.",
    "O(n · L + total word length)", "O(total word length)",
    [("thestoryofleetcodeandme", ["story", "fleet", "leetcode"]), ("ababa", ["aba", "ab"]), ("abc", []), ("aaa", ["a", "aa"]), ("xyz", ["xyz", "y", "q"])],
    lambda r, big: (rw(r, 1, 400 if big else 10, "ab"), wl(r, sz(r, big, 60, 0, 5), 1, 4, "ab")),
    cons=["1 ≤ len(text) ≤ 100", "1 ≤ len(words) ≤ 20", "1 ≤ len(words[i]) ≤ 50"], comp=["Amazon", "Google"]))

A(X("Count Words Ending With Each Suffix", "Easy", "Prefix counting", "count_with_suffix", "words: List[str]; suffixes: List[str]", "List[int]",
    "For every string in `suffixes`, return how many entries of `words` end with it (duplicates count separately).",
    '''
class TrieNode:
    def __init__(self):
        self.children = {}
        self.count = 0

def count_with_suffix(words, suffixes):
    root = TrieNode()
    for w in words:                            # a suffix of w is a prefix of reversed(w)
        node = root
        for ch in reversed(w):
            node = node.children.setdefault(ch, TrieNode())
            node.count += 1
    out = []
    for s in suffixes:
        node = root
        for ch in reversed(s):
            node = node.children.get(ch)
            if node is None:
                break
        out.append(node.count if node else 0)
    return out
''', "def count_with_suffix(words, suffixes):\n    return [sum(w.endswith(s) for w in words) for s in suffixes]\n",
    "Suffix questions become prefix questions if you reverse every string.",
    "1) s is a suffix of w exactly when reversed(s) is a prefix of reversed(w). "
    "2) So build a trie of the reversed words, adding 1 to a counter on every node passed. "
    "3) For each query, walk the reversed suffix down the trie; the counter at the final node (0 if the path breaks) is the number of words with that ending. "
    "The same 'reverse to turn suffixes into prefixes' trick appears in stream matching and suffix-encoding problems.",
    "O(total length)", "O(total word length)",
    [(["walking", "talking", "sing", "walk"], ["ing", "king", "alk", "x"]), (["a"], ["a", "ba"]), (["aa", "aa", "ba"], ["a", "aa"]), ([], ["q"]), (["abc", "bc", "c"], ["c", "bc", "abc", "dabc"])],
    lambda r, big: (wl(r, sz(r, big, 2000, 0, 8), 1, 6), wl(r, sz(r, big, 500, 1, 5), 1, 3)),
    cons=["0 ≤ len(words) ≤ 2000", "1 ≤ len(suffixes) ≤ 2000"], comp=SVC + PROD[:2]))


def concat_gen(r, big):
    d = list({rw(r, 1, 3) for _ in range(sz(r, big, 150, 1, 6))})
    qs = []
    for _ in range(sz(r, big, 500, 1, 6)):
        qs.append(r.choice(d) + r.choice(d) if r.random() < 0.5 else rw(r, 1, 6))
    return (d, qs)


A(X("Words Formed by Joining Two Dictionary Words", "Easy", "Trie + DFS", "two_word_concat", "dictionary: List[str]; queries: List[str]", "List[bool]",
    "For each query, return True if it can be written as a + b where a and b are both words of `dictionary` (non-empty; a and b may be the same word).",
    '''
class TrieNode:
    def __init__(self):
        self.children = {}
        self.end = False

def two_word_concat(dictionary, queries):
    root = TrieNode()
    for w in dictionary:
        node = root
        for ch in w:
            node = node.children.setdefault(ch, TrieNode())
        node.end = True

    def is_word(s):
        node = root
        for ch in s:
            node = node.children.get(ch)
            if node is None:
                return False
        return node.end

    out = []
    for q in queries:
        node, ok = root, False
        for i, ch in enumerate(q[:-1]):        # the first word must leave at least one character
            node = node.children.get(ch)
            if node is None:
                break
            if node.end and is_word(q[i + 1:]):
                ok = True
                break
        out.append(ok)
    return out
''', '''
def two_word_concat(dictionary, queries):
    d = set(dictionary)
    return [any(q[:i] in d and q[i:] in d for i in range(1, len(q))) for q in queries]
''', "Walk the query down the trie. Every word end you pass is a possible first word — then check whether the rest is a word too.",
    "1) Build a trie of the dictionary. "
    "2) For a query, follow its characters from the root. Whenever the current node ends a word, the query splits as (that word) + (the remaining suffix). "
    "3) Check the suffix with a normal trie lookup; if it is a word, answer True. "
    "4) If the walk breaks off or every split fails, answer False. The trie lists all possible first words in one walk instead of trying each split against a hash set.",
    "O(Σ len(q)²) worst case", "O(total dictionary length)",
    [(["cat", "dog", "s"], ["catdog", "cats", "dogcat", "cat", "catdogs"]), (["a"], ["aa", "a", "aaa"]), (["ab", "c"], ["abc", "cab", "ca"]), (["x"], ["y"]), (["aa", "a"], ["aaa", "aaaa"])],
    concat_gen, cons=["1 ≤ len(dictionary) ≤ 1000", "1 ≤ len(queries) ≤ 1000"], comp=["Amazon", "Microsoft"]))


def phone_gen(r, big):
    return (wl(r, sz(r, big, 500, 1, 8), 1, 5), rw(r, 1, 6))


A(X("Phone Directory Matches for Every Prefix", "Easy", "Autocomplete", "phone_directory", "contacts: List[str]; query: str", "List[List[str]]",
    "As the user types `query` one character at a time, show every distinct contact that starts with what has been typed so far, in alphabetical order. "
    "Return one list per typed prefix (query[:1], query[:2], …); a list is empty when nothing matches.",
    '''
class TrieNode:
    def __init__(self):
        self.children = {}
        self.end = False

def phone_directory(contacts, query):
    root = TrieNode()
    for c in contacts:
        node = root
        for ch in c:
            node = node.children.setdefault(ch, TrieNode())
        node.end = True

    def collect(node, path, out):              # all words below node, alphabetically
        if node.end:
            out.append(path)
        for ch in sorted(node.children):
            collect(node.children[ch], path + ch, out)

    result, node = [], root
    for i, ch in enumerate(query):
        node = node.children.get(ch) if node else None   # one step deeper per typed character
        found = []
        if node:
            collect(node, query[:i + 1], found)
        result.append(found)
    return result
''', '''
def phone_directory(contacts, query):
    return [sorted({c for c in contacts if c.startswith(query[:i])}) for i in range(1, len(query) + 1)]
''', "Typing one more character moves one level down the trie. Collect the subtree's words with a sorted DFS.",
    "1) Build a trie of the contacts. "
    "2) Keep a pointer to the node for the text typed so far; each new character moves it to a child (or to 'nothing' — and once lost, every longer prefix matches nothing too). "
    "3) For each prefix, list the words in the node's subtree with a DFS that visits children alphabetically (pre-order DFS of a trie is alphabetical). "
    "Moving the pointer incrementally means you never re-walk the prefix from the root.",
    "O(total length + output size)", "O(total length)",
    [(["geeikistest", "geeksforgeeks", "geeksfortest"], "geeips"), (["ab", "abc", "b"], "abc"), (["x"], "y"), (["dad", "dad", "da"], "da"), (["ca", "cb", "cab"], "ca")],
    phone_gen, cons=["1 ≤ len(contacts) ≤ 50", "1 ≤ len(query) ≤ 50"], comp=["Amazon", "Microsoft", "Paytm"]))

A(X("Lexicographical Numbers", "Easy", "Trie + DFS", "lexical_order", "n: int", "List[int]",
    "Return the integers 1..n sorted in lexicographic (dictionary) order of their decimal strings, e.g. n = 13 → [1, 10, 11, 12, 13, 2, 3, …, 9]. Aim for O(n) time and O(1) extra space.",
    '''
def lexical_order(n):
    out, x = [], 1
    for _ in range(n):                        # pre-order walk of the implicit digit trie
        out.append(x)
        if x * 10 <= n:
            x *= 10                           # go to the first child (append digit 0)
        else:
            while x % 10 == 9 or x + 1 > n:   # no next sibling: climb up
                x //= 10
            x += 1                            # next sibling
    return out
''', "def lexical_order(n):\n    return sorted(range(1, n + 1), key=str)\n",
    "Picture a trie of decimal strings: node x has children 10x, 10x + 1, …, 10x + 9. Dictionary order is its pre-order traversal.",
    "1) The numbers 1..n form an implicit trie: the children of x are 10x … 10x + 9 (those ≤ n), and the roots are 1 … 9. "
    "2) Lexicographic order is exactly a pre-order DFS of this trie, so you can walk it without building it. "
    "3) From x: if 10x ≤ n, go down to 10x. Otherwise move to the next sibling x + 1 — but if x ends in 9 or x + 1 > n there is no next sibling, so climb to the parent (x // 10) first, repeating as needed. "
    "4) Emit n numbers. Each step is amortised O(1), and no recursion or list of strings is needed.",
    "O(n)", "O(1) extra",
    [(13,), (2,), (1,), (100,), (21,)],
    lambda r, big: (5000 if big else r.randint(1, 150),),
    cons=["1 ≤ n ≤ 5·10^4"], comp=["Google", "Amazon", "ByteDance"]))


def xorq_gen(r, big):
    return (rl(r, sz(r, big, 600, 1, 8), 0, 10**5 if big else 31), rl(r, sz(r, big, 600, 1, 6), 0, 10**5 if big else 31))


XB = 17
A(X("Maximum XOR of Each Query With the Array", "Easy", "Prefix tree", "max_xor_queries", "nums: List[int]; queries: List[int]", "List[int]",
    "For each query value q, return the maximum of q XOR a over all values a in the non-empty array `nums`. Values are below 2^17.",
    '''
def max_xor_queries(nums, queries):
    B = 17
    root = {}
    for a in nums:                              # binary trie, most significant bit first
        node = root
        for b in range(B - 1, -1, -1):
            node = node.setdefault((a >> b) & 1, {})
    out = []
    for q in queries:
        node, best = root, 0
        for b in range(B - 1, -1, -1):
            want = 1 - ((q >> b) & 1)           # the opposite bit makes this XOR bit 1
            if want in node:
                best |= 1 << b
                node = node[want]
            else:
                node = node[1 - want]
        out.append(best)
    return out
''', "def max_xor_queries(nums, queries):\n    return [max(q ^ a for a in nums) for q in queries]\n",
    "A high XOR bit is worth more than all lower bits combined, so greedily try to make each bit 1 from the top — a binary trie tells you if that is possible.",
    "1) Write every number of `nums` as a 17-bit string (most significant bit first) and insert it into a binary trie (two children: 0 and 1). "
    "2) For a query q, walk from the top bit down. At bit b, prefer the child with the opposite bit of q: it makes bit b of the XOR 1, and 2^b is bigger than everything the lower bits can add. "
    "3) If the opposite child doesn't exist, you must follow the same bit (XOR bit 0). "
    "4) The bits chosen form the maximum XOR. Each query costs O(17) instead of O(n).",
    "O((n + q) · B)", "O(n · B)",
    [([3, 10, 5, 25, 2, 8], [5, 0, 31]), ([0], [0, 7]), ([1, 2, 4], [7]), ([8, 8], [8]), ([6, 9], [15, 3])],
    xorq_gen, cons=["1 ≤ len(nums), len(queries) ≤ 10^5", "0 ≤ values < 2^17"], comp=["Google", "Amazon", "Microsoft"]))

A(X("Minimum XOR of Any Pair", "Easy", "Prefix tree", "min_xor_pair", "nums: List[int]", "int",
    "Return the minimum value of nums[i] XOR nums[j] over all pairs i < j. `nums` has at least two values, each below 2^17.",
    '''
def min_xor_pair(nums):
    B = 17
    root, best = {}, None
    for x in nums:
        if root:                                 # query the closest earlier value in XOR terms
            node, cur = root, 0
            for b in range(B - 1, -1, -1):
                bit = (x >> b) & 1
                if bit in node:
                    node = node[bit]             # same bit keeps this XOR bit 0
                else:
                    cur |= 1 << b
                    node = node[1 - bit]
            best = cur if best is None else min(best, cur)
        node = root
        for b in range(B - 1, -1, -1):
            node = node.setdefault((x >> b) & 1, {})
    return best
''', '''
def min_xor_pair(nums):
    return min(nums[i] ^ nums[j] for i in range(len(nums)) for j in range(i + 1, len(nums)))
''', "Mirror image of the maximum-XOR query: walk the trie trying to *match* each bit instead of flipping it.",
    "1) Process numbers one by one, keeping a binary trie of the earlier numbers. "
    "2) To find the earlier number with the smallest XOR against x, go from the top bit down and follow the same bit as x whenever possible — a matching high bit keeps the XOR's high bit at 0, which beats anything the lower bits do. "
    "3) Only when the same bit is missing, take the other branch and set that XOR bit. "
    "4) Update the best value, then insert x. "
    "(Fun fact: the minimum XOR pair is always adjacent after sorting — a nice check, but the trie version also handles online insertions.)",
    "O(n · B)", "O(n · B)",
    [([0, 2, 5, 7],), ([0, 5, 7, 10, 15],), ([4, 4],), ([1, 2],), ([9, 3, 12, 6],)],
    lambda r, big: (rl(r, sz(r, big, 600, 2, 9), 0, 10**5 if big else 40),),
    cons=["2 ≤ len(nums) ≤ 10^5", "0 ≤ nums[i] < 2^17"], comp=["Amazon", "Google"]))

A(X("Sum of Longest Common Prefixes Over All Pairs", "Easy", "Prefix counting", "sum_lcp_pairs", "words: List[str]", "int",
    "For every pair of indices i < j, take the length of the longest common prefix of words[i] and words[j]. Return the sum of these lengths over all pairs.",
    '''
class TrieNode:
    def __init__(self):
        self.children = {}
        self.count = 0                         # words passing through this node

def sum_lcp_pairs(words):
    root = TrieNode()
    for w in words:
        node = root
        for ch in w:
            node = node.children.setdefault(ch, TrieNode())
            node.count += 1
    # a pair of words shares a node exactly when it lies on both paths; each shared node adds 1 to their LCP
    total, stack = 0, list(root.children.values())
    while stack:
        node = stack.pop()
        total += node.count * (node.count - 1) // 2
        stack.extend(node.children.values())
    return total
''', '''
def sum_lcp_pairs(words):
    total = 0
    for i in range(len(words)):
        for j in range(i + 1, len(words)):
            a, b, k = words[i], words[j], 0
            while k < min(len(a), len(b)) and a[k] == b[k]:
                k += 1
            total += k
    return total
''', "LCP(a, b) = the number of trie nodes both a and b pass through. Swap the order of summation: count pairs per node.",
    "1) The LCP of two words is the number of non-root trie nodes on both their paths (their paths agree for exactly that many characters). "
    "2) So the sum over all pairs of LCP = sum over all nodes of (number of pairs of words passing through it). "
    "3) Build the trie with a pass-through count c at every node; that node contributes c·(c − 1)/2 pairs. "
    "4) Add them up. O(total length) instead of O(n² · L).",
    "O(total length)", "O(total length)",
    [(["abc", "abd", "ab", "x"],), (["a"],), (["aa", "aa"],), (["ab", "cd", "ef"],), (["abc", "abc", "abc"],)],
    lambda r, big: (wl(r, sz(r, big, 2000, 1, 8), 1, 6),),
    cons=["1 ≤ len(words) ≤ 10^4", "1 ≤ len(words[i]) ≤ 100"], comp=["Google", "Amazon"]))


def mfc_gen(r, big):
    vocab = wl(r, 120 if big else 6, 1, 5)
    return ([r.choice(vocab) for _ in range(sz(r, big, 2000, 1, 12))], wl(r, sz(r, big, 500, 1, 5), 1, 2))


A(X("Most Frequent Completion of Each Prefix", "Easy", "Autocomplete", "most_frequent_completion", "words: List[str]; prefixes: List[str]", "List[str]",
    "`words` is a search history (words may repeat). For each prefix, return the word starting with that prefix that occurs most often in the history; break ties by the alphabetically smaller word. "
    "Return \"\" when no word has the prefix.",
    '''
from collections import Counter

class TrieNode:
    def __init__(self):
        self.children = {}
        self.best = None                       # (-count, word) of the best completion below this node

def most_frequent_completion(words, prefixes):
    root = TrieNode()
    for w, c in Counter(words).items():
        key = (-c, w)
        node = root
        for ch in w:
            node = node.children.setdefault(ch, TrieNode())
            if node.best is None or key < node.best:
                node.best = key                # remember the answer for this prefix while inserting
    out = []
    for p in prefixes:
        node = root
        for ch in p:
            node = node.children.get(ch)
            if node is None:
                break
        out.append(node.best[1] if node and node.best else "")
    return out
''', '''
def most_frequent_completion(words, prefixes):
    out = []
    for p in prefixes:
        c = [w for w in set(words) if w.startswith(p)]
        out.append(min(c, key=lambda w: (-words.count(w), w)) if c else "")
    return out
''', "Precompute the answer at every trie node while inserting: each node keeps the best (count, word) of its subtree.",
    "1) Count how often each distinct word appears. "
    "2) Insert each distinct word with the key (−count, word): smaller key = more frequent, then alphabetically smaller. "
    "3) Every node on the word's path is a prefix of it, so update the node's stored best key if the new key is smaller. "
    "4) A query just walks down the prefix and reads the stored best — O(len(prefix)), no subtree search at query time. "
    "Storing a small 'top answer' per node is how real autocomplete keeps queries fast.",
    "O(total length + Σ len(prefix))", "O(total length)",
    [(["car", "cat", "car", "dog", "cart"], ["ca", "do", "x", "cart"]), (["a"], ["a"]), (["b", "a", "b", "a"], ["b", "a"]), (["ab", "ac"], ["a"]), (["xyz", "xy", "xy"], ["x", "xyz"])],
    mfc_gen, cons=["1 ≤ len(words) ≤ 10^4", "1 ≤ len(prefixes) ≤ 10^4", "prefixes are non-empty"], comp=["Google", "Amazon", "Flipkart"]))

A(X("Longest Common Prefix of Each Query With the Dictionary", "Easy", "Prefix tree", "lcp_with_dictionary", "dictionary: List[str]; queries: List[str]", "List[int]",
    "For each query, return the length of the longest common prefix it shares with **any** word of the non-empty `dictionary`.",
    '''
def lcp_with_dictionary(dictionary, queries):
    root = {}
    for w in dictionary:
        node = root
        for ch in w:
            node = node.setdefault(ch, {})
    out = []
    for q in queries:
        node, depth = root, 0
        for ch in q:                       # go down as long as some word continues the same way
            if ch not in node:
                break
            node = node[ch]
            depth += 1
        out.append(depth)
    return out
''', '''
def lcp_with_dictionary(dictionary, queries):
    def lcp(a, b):
        k = 0
        while k < min(len(a), len(b)) and a[k] == b[k]:
            k += 1
        return k
    return [max(lcp(q, w) for w in dictionary) for q in queries]
''', "The best match is simply how deep the query can walk into the trie.",
    "1) Build a trie of the dictionary words. "
    "2) A node at depth d exists exactly when some word shares those first d characters with the query. "
    "3) So walk the query from the root until a character is missing; the depth reached is the longest common prefix with any word. "
    "Each query costs O(len(query)) instead of comparing against every word.",
    "O(total length)", "O(total dictionary length)",
    [(["flower", "flow", "flight"], ["flowing", "fly", "dog"]), (["a"], ["a", "b", "ab"]), (["abc"], [""]), (["ab", "cd"], ["cde", "abx"]), (["same"], ["same", "sam"])],
    lambda r, big: (wl(r, sz(r, big, 1500, 1, 6), 1, 6), wl(r, sz(r, big, 1500, 1, 6), 0, 6)),
    cons=["1 ≤ len(dictionary), len(queries) ≤ 10^4"], comp=SVC[:2] + PROD[:3]))

A(X("Longest Prefix Shared by At Least K Words", "Easy", "Prefix counting", "longest_shared_prefix", "words: List[str]; k: int", "str",
    "Return the longest string that is a prefix of at least `k` entries of `words` (duplicates count separately). If several have the same length, return the alphabetically smallest. "
    "Return \"\" if no non-empty prefix is shared by k words.",
    '''
def longest_shared_prefix(words, k):
    root = {"#": 0}
    for w in words:
        node = root
        for ch in w:
            node = node.setdefault(ch, {"#": 0})
            node["#"] += 1                     # words through this node
    best = ""
    stack = [(root, "")]
    while stack:
        node, path = stack.pop()
        if len(path) > len(best) or (len(path) == len(best) and path < best):
            best = path
        for ch, child in node.items():
            if ch != "#" and child["#"] >= k:  # only descend while k words still share the path
                stack.append((child, path + ch))
    return best
''', '''
def longest_shared_prefix(words, k):
    prefixes = {w[:i] for w in words for i in range(1, len(w) + 1)}
    good = [p for p in prefixes if sum(w.startswith(p) for w in words) >= k]
    return min(good, key=lambda p: (-len(p), p)) if good else ""
''', "Count words through each trie node. Only nodes with count ≥ k qualify, and those form a connected top part of the trie.",
    "1) Build the trie with a pass-through counter on each node. "
    "2) A prefix is shared by ≥ k words exactly when its node's counter is ≥ k. Counters never increase going down, so the qualifying nodes form a connected region at the top. "
    "3) DFS only into children with counter ≥ k, and keep the deepest node seen (alphabetically smallest on equal depth). "
    "4) Its path is the answer; if no child of the root qualifies, the answer is the empty string.",
    "O(total length)", "O(total length)",
    [(["flower", "flow", "flight", "flop"], 3), (["abc", "abd", "xyz"], 2), (["a", "b"], 2), (["aa", "aa"], 2), (["cab", "cat", "bat", "bar"], 2)],
    lambda r, big: (lambda w: (w, r.randint(1, len(w))))(wl(r, sz(r, big, 2000, 1, 9), 1, 6)),
    cons=["1 ≤ k ≤ len(words) ≤ 10^4"], comp=["Amazon", "Google"]))

# ====================================================================== Medium
NODE = '''
class TrieNode:
    def __init__(self):
        self.children = {}
        self.end = False
'''

A(X("Search Suggestions System", "Medium", "Autocomplete", "suggested_products", "products: List[str]; search_word: str", "List[List[str]]",
    "After each character of `search_word` is typed, suggest at most three distinct products from `products` that start with the typed prefix — the alphabetically smallest ones. "
    "Return the list of suggestions for every prefix search_word[:1], search_word[:2], ….",
    '''
class TrieNode:
    def __init__(self):
        self.children = {}
        self.top = []                          # up to 3 smallest products with this prefix

def suggested_products(products, search_word):
    root = TrieNode()
    for p in sorted(set(products)):            # sorted insertion keeps every node's list sorted
        node = root
        for ch in p:
            node = node.children.setdefault(ch, TrieNode())
            if len(node.top) < 3:
                node.top.append(p)
    out, node = [], root
    for ch in search_word:
        node = node.children.get(ch) if node else None
        out.append(list(node.top) if node else [])
    return out
''', '''
def suggested_products(products, search_word):
    return [sorted({p for p in products if p.startswith(search_word[:i])})[:3] for i in range(1, len(search_word) + 1)]
''', "If you insert products in sorted order, the first three products that pass through a node are that prefix's answer.",
    "1) Sort the distinct products. "
    "2) Insert them into a trie in that order. Each node keeps a list of at most three products: the first three inserted through it, which are the three smallest with that prefix. "
    "3) While typing, move one node deeper per character and output the node's list; once the path breaks, every later prefix gets an empty list. "
    "4) Precomputing lists makes each keystroke O(1) after building. (A sort + binary search per prefix is the other classic solution.)",
    "O(L log n + total length)", "O(total length)",
    [(["mobile", "mouse", "moneypot", "monitor", "mousepad"], "mouse"), (["havana"], "havana"), (["bags", "baggage", "banner", "box", "cloths"], "bags"), (["a", "b"], "c"), (["abc", "abc", "ab"], "abcd")],
    lambda r, big: (wl(r, sz(r, big, 1500, 1, 9), 1, 6), rw(r, 1, 6)),
    cons=["1 ≤ len(products) ≤ 1000", "1 ≤ len(search_word) ≤ 1000"], comp=PROD + ["Uber"]))


def wd_ops(r, big):
    words = wl(r, 40 if big else 5, 1, 4)
    ops = []
    for _ in range(sz(r, big, 800, 1, 10)):
        if r.random() < 0.45:
            ops.append(["add", r.choice(words)])
        else:
            w = r.choice(words)
            ops.append(["search", "".join(c if r.random() < 0.6 else "." for c in w)])
    return (ops,)


A(X("Add and Search Words With Wildcards", "Medium", "Trie + DFS", "word_dictionary", "ops: List[List[str]]", "List[bool]",
    "Process `ops` in order. `[\"add\", w]` adds the word w. `[\"search\", p]` asks whether some added word matches the pattern p, where a '.' in p matches any single letter (lengths must be equal). "
    "Return the answers to the searches in order.",
    NODE + '''
def word_dictionary(ops):
    root = TrieNode()

    def search(node, pat, i):
        if i == len(pat):
            return node.end
        ch = pat[i]
        if ch == ".":                          # try every branch
            return any(search(child, pat, i + 1) for child in node.children.values())
        nxt = node.children.get(ch)
        return nxt is not None and search(nxt, pat, i + 1)

    out = []
    for kind, w in ops:
        if kind == "add":
            node = root
            for ch in w:
                node = node.children.setdefault(ch, TrieNode())
            node.end = True
        else:
            out.append(search(root, w, 0))
    return out
''', '''
def word_dictionary(ops):
    words, out = [], []
    for kind, w in ops:
        if kind == "add":
            words.append(w)
        else:
            out.append(any(len(x) == len(w) and all(p == "." or p == c for p, c in zip(w, x)) for x in words))
    return out
''', "A normal letter follows one child; a '.' has to try every child. That's a DFS over the trie.",
    "1) Store added words in a trie with end markers. "
    "2) Search with a recursive DFS over (node, position in pattern). "
    "3) A letter moves to that child (fail if missing). A '.' tries every child and succeeds if any branch succeeds. "
    "4) At the end of the pattern, succeed only if the node ends a word — that enforces equal length. "
    "Patterns without dots cost O(L); each dot can multiply the work by the alphabet size, but the trie prunes branches that don't exist.",
    "O(L) per add; O(σ^d · L) per search with d dots", "O(total length)",
    [([["add", "bad"], ["add", "dad"], ["add", "mad"], ["search", "pad"], ["search", "bad"], ["search", ".ad"], ["search", "b.."]],), ([["search", "a"]],), ([["add", "a"], ["search", "."], ["search", ".."]],), ([["add", "ab"], ["search", "a"], ["search", "a."]],), ([["add", "xyz"], ["search", "..."], ["add", "xy"], ["search", ".."]],)],
    wd_ops, cons=["1 ≤ len(ops) ≤ 10^4", "words and patterns have length ≤ 25", "at most 2 dots per search in the original problem"], comp=PROD + ["Meta"]))


def magic_gen(r, big):
    d = list({rw(r, 1, 5) for _ in range(sz(r, big, 300, 1, 6))})
    qs = []
    for _ in range(sz(r, big, 300, 1, 6)):
        w = list(r.choice(d))
        for _ in range(r.randint(0, 2)):
            w[r.randrange(len(w))] = r.choice("abc")
        qs.append("".join(w))
    return (d, qs)


A(X("Magic Dictionary: One Change Away", "Medium", "Trie + DFS", "magic_dictionary", "dictionary: List[str]; queries: List[str]", "List[bool]",
    "`dictionary` holds distinct words. For each query, return True if you can change **exactly one** character of the query to get a word in the dictionary.",
    NODE + '''
def magic_dictionary(dictionary, queries):
    root = TrieNode()
    for w in dictionary:
        node = root
        for ch in w:
            node = node.children.setdefault(ch, TrieNode())
        node.end = True

    def dfs(node, q, i, changed):
        if i == len(q):
            return changed and node.end
        for ch, child in node.children.items():
            if ch == q[i]:
                if dfs(child, q, i + 1, changed):
                    return True
            elif not changed and dfs(child, q, i + 1, True):   # spend the single change here
                return True
        return False

    return [dfs(root, q, 0, False) for q in queries]
''', '''
def magic_dictionary(dictionary, queries):
    return [any(len(w) == len(q) and sum(a != b for a, b in zip(w, q)) == 1 for w in dictionary) for q in queries]
''', "Walk the trie with one 'mismatch token'. At each character either follow the matching child, or spend the token on a different child.",
    "1) Build a trie of the dictionary. "
    "2) DFS(node, i, changed): at position i, the matching child continues with the same `changed` flag; any other child is allowed only if the change hasn't been used yet, and then sets the flag. "
    "3) At the end of the query, succeed only if the node ends a word **and** the change was used (an unchanged match doesn't count — exactly one change is required). "
    "4) The single-change budget keeps the search small: after the change is spent, the walk is a plain lookup.",
    "O(σ · L²) per query", "O(total length)",
    [(["hello", "leetcode"], ["hello", "hhllo", "hell", "leetcoded"]), (["a"], ["a", "b", "ab"]), (["ab", "ac"], ["ab", "ad", "bb"]), (["abc"], ["abd", "xbc", "axd"]), (["x"], ["y"])],
    magic_gen, cons=["1 ≤ len(dictionary), len(queries) ≤ 100", "1 ≤ len(word) ≤ 100"], comp=["Google", "Amazon", "Meta"]))


def erase_ops(r, big):
    words = wl(r, 30 if big else 5, 1, 4)
    ops, bag = [], []
    for _ in range(sz(r, big, 1500, 1, 12)):
        x = r.random()
        if x < 0.4 or not bag:
            w = r.choice(words)
            bag.append(w)
            ops.append(["insert", w])
        elif x < 0.6:
            w = r.choice(bag)
            bag.remove(w)
            ops.append(["erase", w])
        elif x < 0.8:
            ops.append(["count", r.choice(words)])
        else:
            ops.append(["prefix", rw(r, 1, 2)])
    return (ops,)


A(X("Trie With Erase and Counts", "Medium", "Prefix counting", "trie_with_erase", "ops: List[List[str]]", "List[int]",
    "Maintain a multiset of words. `[\"insert\", w]` adds one copy of w; `[\"erase\", w]` removes one copy (w is guaranteed to be present); "
    "`[\"count\", w]` asks how many copies of w are present; `[\"prefix\", p]` asks how many words (counting copies) start with p. Return the answers to count and prefix operations in order.",
    '''
class TrieNode:
    def __init__(self):
        self.children = {}
        self.passing = 0                       # copies of words that go through this node
        self.ends = 0                          # copies that end exactly here

def trie_with_erase(ops):
    root, out = TrieNode(), []

    def walk(w):
        node = root
        for ch in w:
            node = node.children.get(ch)
            if node is None:
                return None
        return node

    for kind, w in ops:
        if kind == "insert" or kind == "erase":
            d = 1 if kind == "insert" else -1
            node = root
            for ch in w:
                node = node.children.setdefault(ch, TrieNode())
                node.passing += d
            node.ends += d
        elif kind == "count":
            node = walk(w)
            out.append(node.ends if node else 0)
        else:
            node = walk(w)
            out.append(node.passing if node else 0)
    return out
''', '''
def trie_with_erase(ops):
    bag, out = [], []
    for kind, w in ops:
        if kind == "insert":
            bag.append(w)
        elif kind == "erase":
            bag.remove(w)
        elif kind == "count":
            out.append(bag.count(w))
        else:
            out.append(sum(x.startswith(w) for x in bag))
    return out
''', "Two counters per node: copies passing through (answers prefix queries) and copies ending here (answers exact-count queries). Erase just decrements them.",
    "1) Every node stores `passing` (copies of words whose path includes the node) and `ends` (copies that finish at the node). "
    "2) Insert walks the path adding 1 to `passing` on each node and 1 to `ends` at the last node; erase does the same with −1. Nodes are never deleted — a zero counter means 'not present', which is simpler and still correct. "
    "3) count(w) = `ends` at w's node; prefix(p) = `passing` at p's node; 0 if the path doesn't exist. "
    "Every operation is O(length of its string).",
    "O(total op length)", "O(total inserted length)",
    [([["insert", "apple"], ["insert", "apple"], ["count", "apple"], ["prefix", "app"], ["erase", "apple"], ["count", "apple"], ["prefix", "app"], ["erase", "apple"], ["prefix", "app"]],), ([["count", "x"]],), ([["insert", "ab"], ["insert", "abc"], ["prefix", "ab"], ["count", "ab"], ["erase", "ab"], ["prefix", "ab"]],), ([["insert", "a"], ["prefix", "a"], ["prefix", "b"]],), ([["insert", "b"], ["erase", "b"], ["count", "b"], ["prefix", "b"]],)],
    erase_ops, cons=["1 ≤ len(ops) ≤ 3·10^4", "1 ≤ len(w) ≤ 2000"], comp=["Google", "Amazon"]))

A(X("Short Encoding of Words", "Medium", "Prefix tree", "minimum_encoding_length", "words: List[str]", "int",
    "A *reference string* is words joined with a '#' after each one, e.g. \"time#bell#\". Every word must appear in it as a substring that ends right before some '#'; a word that is a suffix of another kept word "
    "(\"me\" in \"time#\") needs no entry of its own. Return the length of the shortest reference string that encodes all of `words`.",
    '''
class TrieNode:
    def __init__(self):
        self.children = {}

def minimum_encoding_length(words):
    root = TrieNode()
    ends = {}
    for w in set(words):                       # reversed trie: suffixes become prefixes
        node = root
        for ch in reversed(w):
            node = node.children.setdefault(ch, TrieNode())
        ends[w] = node
    # a word needs its own entry only if no other word extends its reversed path (its node is a leaf)
    return sum(len(w) + 1 for w, node in ends.items() if not node.children)
''', '''
def minimum_encoding_length(words):
    s = set(words)
    return sum(len(w) + 1 for w in s if not any(o != w and o.endswith(w) for o in s))
''', "A word is free if it is a suffix of another word. Reverse the words: now 'suffix of' means 'prefix of', which a trie sees directly.",
    "1) Word u is covered by word v when u is a suffix of v (then 'v#' also contains 'u' ending before '#'). Only words that aren't a suffix of any other word need entries, each costing len + 1. "
    "2) Reverse every distinct word and insert it into a trie. u is a suffix of another word exactly when the node where reversed(u) ends has children. "
    "3) Sum len(w) + 1 over words whose end node is a leaf. "
    "Duplicates are removed first — two equal words need only one entry.",
    "O(total length)", "O(total length)",
    [(["time", "me", "bell"],), (["t"],), (["me", "time"],), (["abc", "bc", "c", "xc"],), (["aa", "aa", "a"],)],
    lambda r, big: (wl(r, sz(r, big, 2000, 1, 9), 1, 5),),
    cons=["1 ≤ len(words) ≤ 2000", "1 ≤ len(words[i]) ≤ 7"], comp=["Google", "Amazon"]))

A(X("Sum of Prefix Scores of Strings", "Medium", "Prefix counting", "sum_prefix_scores", "words: List[str]", "List[int]",
    "The *score* of a string t is how many entries of `words` have t as a prefix. For each word, return the sum of the scores of all its non-empty prefixes.",
    '''
class TrieNode:
    def __init__(self):
        self.children = {}
        self.count = 0

def sum_prefix_scores(words):
    root = TrieNode()
    for w in words:
        node = root
        for ch in w:
            node = node.children.setdefault(ch, TrieNode())
            node.count += 1                    # score of this prefix
    out = []
    for w in words:
        node, total = root, 0
        for ch in w:
            node = node.children[ch]
            total += node.count
        out.append(total)
    return out
''', '''
def sum_prefix_scores(words):
    return [sum(sum(x.startswith(w[:i]) for x in words) for i in range(1, len(w) + 1)) for w in words]
''', "The score of a prefix is the pass-through count of its trie node. A word's answer adds up the counts along its path.",
    "1) Insert all words, incrementing a counter on every node passed — the node for prefix t ends with score(t). "
    "2) For each word, walk its path again and add up the counters of its nodes (one per non-empty prefix). "
    "3) Two passes over the input, O(total length), instead of comparing every prefix against every word.",
    "O(total length)", "O(total length)",
    [(["abc", "ab", "bc", "b"],), (["abcd"],), (["a", "a"],), (["ab", "abc", "abcd", "x"],), (["ba", "bb", "b"],)],
    lambda r, big: (wl(r, sz(r, big, 400, 1, 8), 1, 6),),
    cons=["1 ≤ len(words) ≤ 1000", "1 ≤ len(words[i]) ≤ 1000"], comp=["Amazon", "Google"]))

A(X("Count Distinct Substrings With a Suffix Trie", "Medium", "Prefix tree", "count_distinct_substrings", "s: str", "int",
    "Return the number of distinct non-empty substrings of `s`.",
    '''
def count_distinct_substrings(s):
    root, nodes = {}, 0
    for i in range(len(s)):                    # insert every suffix
        node = root
        for ch in s[i:]:
            if ch not in node:
                node[ch] = {}
                nodes += 1                     # a substring never seen before
            node = node[ch]
    return nodes
''', "def count_distinct_substrings(s):\n    return len({s[i:j] for i in range(len(s)) for j in range(i + 1, len(s) + 1)})\n",
    "Every substring is a prefix of some suffix. Insert all suffixes into a trie and count the nodes.",
    "1) Substring s[i..j] is a prefix of the suffix s[i..]. So the set of all substrings = the set of all prefixes of all suffixes. "
    "2) Insert every suffix into a trie. Equal substrings map to the same node, so each node is one distinct substring. "
    "3) Count node creations. O(n²) time and nodes — fine for n in the hundreds and far less memory than storing every substring as a string. "
    "(Suffix automata or suffix arrays bring this to O(n) / O(n log n) for long strings.)",
    "O(n²)", "O(n²)",
    [("abab",), ("aaa",), ("a",), ("abc",), ("abcabc",)],
    lambda r, big: (rw(r, 1, 300 if big else 10, "ab" if r.random() < 0.5 else "abcd"),),
    cons=["1 ≤ len(s) ≤ 300"], comp=["Amazon", "Microsoft", "Samsung"]))

A(X("Longest Repeated Substring", "Medium", "Prefix counting", "longest_repeated_substring", "s: str", "int",
    "Return the length of the longest substring that occurs at least twice in `s` (occurrences may overlap). Return 0 if no substring repeats.",
    '''
def longest_repeated_substring(s):
    root, best = {}, 0
    for i in range(len(s)):                    # insert every suffix, counting visits per node
        node = root
        for depth, ch in enumerate(s[i:], 1):
            node = node.setdefault(ch, {"#": 0})
            node["#"] += 1
            if node["#"] == 2:                 # this substring starts at two different positions
                best = max(best, depth)
    return best
''', '''
def longest_repeated_substring(s):
    n = len(s)
    for L in range(n - 1, 0, -1):
        if len({s[i:i + L] for i in range(n - L + 1)}) < n - L + 1:
            return L
    return 0
''', "In a trie of all suffixes, a node visited by two different suffixes is a substring that occurs at two positions.",
    "1) Insert every suffix s[i:] into a trie and count how many suffixes pass through each node. "
    "2) A node's path is a substring; its visit count is how many start positions it occurs at. "
    "3) Any node reaching count 2 is a repeated substring — keep the maximum depth among them. "
    "O(n²) for the suffix trie; binary search on the length + hashing, or a suffix array with LCP, are the faster big-n versions.",
    "O(n²)", "O(n²)",
    [("banana",), ("abcd",), ("aaaa",), ("a",), ("abcabcab",)],
    lambda r, big: (rw(r, 1, 300 if big else 10, "ab" if r.random() < 0.5 else "abcde"),),
    cons=["1 ≤ len(s) ≤ 300"], comp=["Amazon", "Google"]))


def extra_gen(r, big):
    d = list({rw(r, 1, 4) for _ in range(sz(r, big, 50, 1, 6))})
    return (rw(r, 1, 300 if big else 12), d)


A(X("Extra Characters in a String", "Medium", "Trie + DFS", "min_extra_char", "s: str; dictionary: List[str]", "int",
    "Break `s` into non-overlapping pieces that are words from `dictionary`; characters not covered by any piece are *extra*. Return the minimum possible number of extra characters.",
    '''
class TrieNode:
    def __init__(self):
        self.children = {}
        self.end = False

def min_extra_char(s, dictionary):
    root = TrieNode()
    for w in dictionary:
        node = root
        for ch in w:
            node = node.children.setdefault(ch, TrieNode())
        node.end = True
    n = len(s)
    best = [0] * (n + 1)                       # best[i] = min extra characters in s[i:]
    for i in range(n - 1, -1, -1):
        best[i] = 1 + best[i + 1]              # treat s[i] as extra
        node = root
        for j in range(i, n):                  # every dictionary word starting at i, found in one walk
            node = node.children.get(s[j])
            if node is None:
                break
            if node.end:
                best[i] = min(best[i], best[j + 1])
    return best[0]
''', '''
def min_extra_char(s, dictionary):
    d, n = set(dictionary), len(s)
    best = [0] * (n + 1)
    for i in range(n - 1, -1, -1):
        best[i] = 1 + best[i + 1]
        for j in range(i + 1, n + 1):
            if s[i:j] in d:
                best[i] = min(best[i], best[j])
    return best[0]
''', "DP over start positions: from i, either skip s[i] as extra or jump over a dictionary word that starts at i. A trie walk finds all such words at once.",
    "1) best[i] = minimum extra characters in the suffix s[i:]; best[n] = 0. "
    "2) Option 1: s[i] is extra → 1 + best[i + 1]. "
    "3) Option 2: some dictionary word equals s[i..j] → best[j + 1]. Walk the trie from i along s; every end marker reached is such a word, and the walk stops as soon as no word continues. "
    "4) Fill best from right to left; best[0] is the answer. The trie avoids slicing and hashing every substring.",
    "O(n · L)", "O(n + total dictionary length)",
    [("leetscode", ["leet", "code", "leetcode"]), ("sayhelloworld", ["hello", "world"]), ("a", ["b"]), ("abc", ["abc", "a"]), ("aaaa", ["aa"])],
    extra_gen, cons=["1 ≤ len(s) ≤ 50 (here up to 300)", "1 ≤ len(dictionary) ≤ 50"], comp=["Amazon", "Google"]))

A(X("Maximum XOR of a Subarray", "Medium", "Prefix tree", "max_subarray_xor", "nums: List[int]", "int",
    "Return the maximum XOR of any non-empty contiguous subarray of `nums` (values below 2^17).",
    '''
def max_subarray_xor(nums):
    B = 17

    def insert(root, x):
        node = root
        for b in range(B - 1, -1, -1):
            node = node.setdefault((x >> b) & 1, {})

    def best_with(root, x):
        node, res = root, 0
        for b in range(B - 1, -1, -1):
            want = 1 - ((x >> b) & 1)
            if want in node:
                res |= 1 << b
                node = node[want]
            else:
                node = node[1 - want]
        return res

    root, pre, best = {}, 0, 0
    insert(root, 0)                            # the empty prefix
    for x in nums:
        pre ^= x                               # xor of nums[0..i]
        best = max(best, best_with(root, pre)) # xor(nums[j+1..i]) = pre_i ^ pre_j
        insert(root, pre)
    return best
''', '''
def max_subarray_xor(nums):
    best = 0
    for i in range(len(nums)):
        x = 0
        for j in range(i, len(nums)):
            x ^= nums[j]
            best = max(best, x)
    return best
''', "XOR of a subarray = prefix_xor[i] ^ prefix_xor[j]. So you need the maximum XOR pair among prefix XORs — a binary-trie job.",
    "1) Let P[i] = nums[0] ^ … ^ nums[i − 1] (P[0] = 0). Then the XOR of nums[j..i − 1] is P[i] ^ P[j], because the common part cancels. "
    "2) Walk through the array maintaining P. Before inserting the current P, ask the binary trie of all earlier prefixes for the value that maximises P ^ earlier — greedily choose the opposite bit from the top. "
    "3) Insert 0 at the start so subarrays beginning at index 0 are included. "
    "4) Each step costs O(B), giving O(n · B) instead of O(n²).",
    "O(n · B)", "O(n · B)",
    [([1, 2, 3, 4],), ([8, 1, 2, 12, 7, 6],), ([4],), ([0, 0],), ([5, 5, 5],)],
    lambda r, big: (rl(r, sz(r, big, 800, 1, 10), 0, 10**5 if big else 31),),
    cons=["1 ≤ len(nums) ≤ 10^5", "0 ≤ nums[i] < 2^17"], comp=["Amazon", "Google", "Codenation"]))


def folders_gen(r, big):
    out = set()
    for _ in range(sz(r, big, 600, 1, 7)):
        out.add("/" + "/".join(r.choice(["a", "b", "c", "ab"]) for _ in range(r.randint(1, 5 if big else 3))))
    return (sorted(out, key=lambda x: r.random()),)


A(X("Remove Sub-Folders From the Filesystem", "Medium", "Prefix tree", "remove_subfolders", "folder: List[str]", "List[str]",
    "`folder` lists distinct folder paths like \"/a/b\". A folder is a *sub-folder* of another if it lies inside it (\"/a/b\" is inside \"/a\", but \"/ab\" is not inside \"/a\"). "
    "Remove every sub-folder and return the remaining folders in sorted order.",
    '''
class TrieNode:
    def __init__(self):
        self.children = {}
        self.end = False

def remove_subfolders(folder):
    root = TrieNode()
    for f in folder:                           # trie over path components, not characters
        node = root
        for part in f.split("/")[1:]:
            node = node.children.setdefault(part, TrieNode())
        node.end = True
    keep = []
    for f in folder:
        node, inside = root, False
        parts = f.split("/")[1:]
        for k, part in enumerate(parts):
            node = node.children[part]
            if node.end and k < len(parts) - 1:   # a proper ancestor folder exists
                inside = True
                break
        if not inside:
            keep.append(f)
    return sorted(keep)
''', '''
def remove_subfolders(folder):
    return sorted(f for f in folder if not any(g != f and f.startswith(g + "/") for g in folder))
''', "Build the trie over path components ('a', 'b'), not characters — then '/ab' and '/a' don't share a node.",
    "1) Split each path on '/' and insert the components into a trie, marking the node where each folder ends. "
    "2) A folder is a sub-folder exactly when some proper ancestor on its trie path is marked as a folder end. "
    "3) Walk each folder's components and drop it if an end marker appears before its last component. "
    "4) Working with components avoids the classic bug where a character trie thinks '/ab' lies inside '/a'. (Sorting and comparing each path with the last kept one is the other common solution.)",
    "O(total length)", "O(total length)",
    [(["/a", "/a/b", "/c/d", "/c/d/e", "/c/f"],), (["/a", "/a/b/c", "/a/b/d"],), (["/a/b/c", "/a/b/ca", "/a/b/d"],), (["/x"],), (["/ab", "/a", "/a/ab"],)],
    folders_gen, cons=["1 ≤ len(folder) ≤ 4·10^4", "paths are distinct, start with '/', lowercase names"], comp=["Google", "Amazon"]))


def topk_gen(r, big):
    vocab = wl(r, 150 if big else 6, 1, 5)
    words = [r.choice(vocab) for _ in range(sz(r, big, 2000, 1, 12))]
    return (words, wl(r, sz(r, big, 200, 1, 5), 1, 2), r.randint(1, 4))


A(X("Top K Words for Each Prefix", "Medium", "Autocomplete", "top_k_with_prefix", "words: List[str]; queries: List[str]; k: int", "List[List[str]]",
    "`words` is a search log (words repeat). For each query prefix, return up to `k` distinct words from the log that start with it, ranked by how often they were searched (most first), ties alphabetically.",
    '''
import heapq
from collections import Counter

class TrieNode:
    def __init__(self):
        self.children = {}
        self.count = 0                         # times the word ending here was searched

def top_k_with_prefix(words, queries, k):
    root = TrieNode()
    for w, c in Counter(words).items():
        node = root
        for ch in w:
            node = node.children.setdefault(ch, TrieNode())
        node.count = c
    out = []
    for p in queries:
        node = root
        for ch in p:
            node = node.children.get(ch)
            if node is None:
                break
        found = []                             # every word in the prefix's subtree
        stack = [(node, p)] if node else []
        while stack:
            cur, path = stack.pop()
            if cur.count:
                found.append((-cur.count, path))
            for ch, child in cur.children.items():
                stack.append((child, path + ch))
        out.append([w for _, w in heapq.nsmallest(k, found)])
    return out
''', '''
def top_k_with_prefix(words, queries, k):
    out = []
    for p in queries:
        c = sorted({w for w in words if w.startswith(p)}, key=lambda w: (-words.count(w), w))
        out.append(c[:k])
    return out
''', "Go to the prefix's node, gather the words in its subtree with their counts, and pick the k best with a heap.",
    "1) Count the log and store each distinct word's count at its end node. "
    "2) For a query, walk down to the prefix node; every word in its subtree starts with the prefix. "
    "3) Collect (−count, word) for those words with a DFS and take the k smallest with heapq.nsmallest — O(m log k) for m candidates. "
    "4) Production systems precompute the top k at every node (like the 'three suggestions' problem) to make queries O(len(prefix)); here the per-query DFS keeps updates simple.",
    "O(total length + Σ subtree size · log k)", "O(total length)",
    [(["i", "love", "leetcode", "i", "love", "lol"], ["l", "i", "x"], 2), (["a", "ab", "ab"], ["a"], 3), (["bb", "ba"], ["b"], 1), (["x"], ["x"], 1), (["cat", "car", "cat", "car", "cab"], ["ca"], 2)],
    topk_gen, cons=["1 ≤ len(words) ≤ 10^4", "1 ≤ k ≤ 10"], comp=["Google", "Amazon", "Flipkart"]))


def edits_gen(r, big):
    L = r.randint(1, 6)
    return (wl(r, sz(r, big, 150, 1, 6), L, L), wl(r, sz(r, big, 150, 1, 6), L, L))


A(X("Words Within Two Edits of the Dictionary", "Medium", "Trie + DFS", "two_edit_words", "queries: List[str]; dictionary: List[str]", "List[str]",
    "All words in `queries` and `dictionary` have the same length. In one edit you change one letter of a query to any other letter. "
    "Return, in their original order, the queries that can be turned into some dictionary word with **at most two** edits.",
    NODE + '''
def two_edit_words(queries, dictionary):
    root = TrieNode()
    for w in dictionary:
        node = root
        for ch in w:
            node = node.children.setdefault(ch, TrieNode())
        node.end = True

    def dfs(node, q, i, budget):
        if i == len(q):
            return node.end
        for ch, child in node.children.items():
            cost = 0 if ch == q[i] else 1
            if cost <= budget and dfs(child, q, i + 1, budget - cost):
                return True
        return False

    return [q for q in queries if dfs(root, q, 0, 2)]
''', '''
def two_edit_words(queries, dictionary):
    return [q for q in queries if any(sum(a != b for a, b in zip(q, w)) <= 2 for w in dictionary)]
''', "Walk the trie with an edit budget of 2. Matching letters are free; any other child costs one edit.",
    "1) Put the dictionary into a trie. "
    "2) DFS(node, i, budget): try every child; following the child equal to q[i] is free, any other child spends 1 from the budget. Abandon branches once the budget would go negative. "
    "3) Reaching the end of the query at a word end means a dictionary word within ≤ 2 edits exists. "
    "4) Shared prefixes of the dictionary are explored once per query, and the budget prunes most of the trie quickly.",
    "O(q · σ² · L) worst case", "O(total length)",
    [(["word", "note", "ants", "wood"], ["wood", "joke", "moat"]), (["yes"], ["not"]), (["a", "b"], ["c"]), (["abc", "xyz"], ["abd"]), (["aaaa"], ["abba", "bbbb"])],
    edits_gen, cons=["1 ≤ len(queries), len(dictionary) ≤ 100", "all words have the same length n ≤ 100"], comp=["Amazon", "Google"]))

A(X("Keystrokes With Automatic Completion", "Medium", "Autocomplete", "autocomplete_keystrokes", "words: List[str]", "int",
    "A phone keyboard knows the distinct words in `words`. To type a word, you must press its first letter. After that, whenever every dictionary word that starts with the current text continues with the **same** next letter "
    "(and the current text is not itself a dictionary word), the phone adds that letter automatically; otherwise you press the next letter yourself. "
    "Return the total number of key presses needed to type every word of the dictionary once.",
    NODE + '''
def autocomplete_keystrokes(words):
    root = TrieNode()
    for w in words:
        node = root
        for ch in w:
            node = node.children.setdefault(ch, TrieNode())
        node.end = True
    total = 0
    for w in words:
        node = root.children[w[0]]
        presses = 1                            # the first letter is always typed
        for ch in w[1:]:
            if len(node.children) > 1 or node.end:
                presses += 1                   # a real choice exists here
            node = node.children[ch]
        total += presses
    return total
''', '''
def autocomplete_keystrokes(words):
    d, total = set(words), 0
    for w in words:
        cur, presses = w[0], 1
        while cur != w:
            nxt = {x[len(cur)] for x in d if x.startswith(cur) and len(x) > len(cur)}
            if len(nxt) == 1 and cur not in d:
                cur += nxt.pop()
            else:
                presses += 1
                cur += w[len(cur)]
        total += presses
    return total
''', "In the trie, a letter is typed automatically exactly when the current node has one child and isn't a word end.",
    "1) Build the trie of the dictionary. "
    "2) Typing a word walks its path. After the first letter, look at the node for the current text: if it has exactly one child and isn't the end of a word, the phone knows the next letter — free. "
    "3) If it has several children (the words diverge) or ends a word (you might want to stop here), the user must press the next letter. "
    "4) Count presses along every word's path. O(total length).",
    "O(total length)", "O(total length)",
    [(["hello", "hell", "heaven", "goodbye"],), (["hi", "he", "h"],), (["structure", "structures", "ride", "riders", "stress", "solstice", "ridiculous"],), (["a"],), (["abc", "abd"],)],
    lambda r, big: (list(dict.fromkeys(wl(r, sz(r, big, 800, 1, 8), 1, 7))),),
    cons=["1 ≤ len(words) ≤ 10^5", "words are distinct"], comp=["Google", "Samsung"]))


def wild_gen(r, big):
    words = wl(r, sz(r, big, 1000, 1, 10), 1, 4)
    pats = ["".join(c if r.random() < 0.6 else "?" for c in r.choice(words)) for _ in range(sz(r, big, 200, 1, 6))]
    return (words, pats)


A(X("Count Words Matching Each Wildcard Pattern", "Medium", "Trie + DFS", "count_wildcard_matches", "words: List[str]; patterns: List[str]", "List[int]",
    "A pattern consists of letters and '?' characters, where '?' matches exactly one arbitrary letter. For each pattern, return how many entries of `words` (duplicates count) match it completely.",
    '''
class TrieNode:
    def __init__(self):
        self.children = {}
        self.ends = 0

def count_wildcard_matches(words, patterns):
    root = TrieNode()
    for w in words:
        node = root
        for ch in w:
            node = node.children.setdefault(ch, TrieNode())
        node.ends += 1

    def count(node, pat, i):
        if i == len(pat):
            return node.ends
        if pat[i] == "?":
            return sum(count(child, pat, i + 1) for child in node.children.values())
        child = node.children.get(pat[i])
        return count(child, pat, i + 1) if child else 0

    return [count(root, p, 0) for p in patterns]
''', '''
def count_wildcard_matches(words, patterns):
    return [sum(len(w) == len(p) and all(a == "?" or a == b for a, b in zip(p, w)) for w in words) for p in patterns]
''', "Same DFS as the wildcard search, but add up the end counters of every node reached instead of stopping at the first match.",
    "1) Build the trie with an end counter (duplicates add up). "
    "2) count(node, i): if the pattern is finished return the node's end counter. A letter follows one child; a '?' sums the counts over all children. "
    "3) Shared prefixes are matched once for all words that have them, instead of comparing the pattern with each word separately.",
    "O(σ^q · L) per pattern with q wildcards", "O(total length)",
    [(["cat", "cot", "cut", "car", "cat"], ["c?t", "ca?", "???", "c?"]), (["a"], ["?"]), (["ab", "ab"], ["ab", "a?"]), (["x"], ["y"]), (["abc", "abd", "aec"], ["a?c", "??d"])],
    wild_gen, cons=["1 ≤ len(words) ≤ 10^4", "1 ≤ len(patterns) ≤ 1000"], comp=["Amazon", "Microsoft"]))


def occ_gen(r, big):
    return (rw(r, 1, 600 if big else 14, "ab"), list({rw(r, 1, 4, "ab") for _ in range(sz(r, big, 40, 1, 5))}))


A(X("Occurrences of Each Dictionary Word in a Text", "Medium", "Prefix tree", "dictionary_occurrences", "text: str; words: List[str]", "List[int]",
    "`words` holds distinct words. For each word, return how many times it occurs in `text` as a substring (overlapping occurrences count, e.g. \"aa\" occurs twice in \"aaa\").",
    '''
class TrieNode:
    def __init__(self):
        self.children = {}
        self.word = -1                         # index of the word ending here

def dictionary_occurrences(text, words):
    root = TrieNode()
    for idx, w in enumerate(words):
        node = root
        for ch in w:
            node = node.children.setdefault(ch, TrieNode())
        node.word = idx
    count = [0] * len(words)
    for i in range(len(text)):                 # one trie walk per start position finds all words starting there
        node = root
        for j in range(i, len(text)):
            node = node.children.get(text[j])
            if node is None:
                break
            if node.word >= 0:
                count[node.word] += 1
    return count
''', '''
def dictionary_occurrences(text, words):
    return [sum(text.startswith(w, i) for i in range(len(text))) for w in words]
''', "Instead of searching every word separately, walk the trie from every start position of the text — each walk finds all words that start there.",
    "1) Insert all words into a trie, storing the word's index at its end node. "
    "2) For each start i of the text, follow text[i], text[i + 1], … down the trie and increase the counter of every word end you pass. Stop when the character isn't a child. "
    "3) Each walk is bounded by the longest word length L, so the total is O(n · L) for all words together, instead of O(n · L) per word. "
    "(Aho–Corasick adds failure links to make this O(n + total length + matches).)",
    "O(n · L + total length)", "O(total length)",
    [("abababa", ["aba", "ab", "b", "c"]), ("aaa", ["a", "aa", "aaa", "aaaa"]), ("x", ["x"]), ("hello", ["he", "lo", "ll"]), ("abc", [])],
    occ_gen, cons=["1 ≤ len(text) ≤ 10^4", "words distinct, 1 ≤ len(word) ≤ 50"], comp=["Amazon", "Google"]))


def kth_gen(r, big):
    words = wl(r, sz(r, big, 1500, 1, 10), 1, 4)
    qs = [[rw(r, 0, 2), r.randint(1, 30 if big else 5)] for _ in range(sz(r, big, 300, 1, 5))]
    return (words, qs)


A(X("K-th Smallest Word With a Given Prefix", "Medium", "Prefix counting", "kth_word_with_prefix", "words: List[str]; queries: List[List]", "List[str]",
    "Each query is `[prefix, k]`. Among the entries of `words` that start with `prefix` (duplicates count separately), sorted alphabetically, return the k-th one (1-based), or \"\" if fewer than k words have the prefix.",
    '''
class TrieNode:
    def __init__(self):
        self.children = {}
        self.size = 0                          # words in this subtree (counting copies)
        self.ends = 0                          # copies of the word ending here

def kth_word_with_prefix(words, queries):
    root = TrieNode()
    for w in words:
        node = root
        node.size += 1
        for ch in w:
            node = node.children.setdefault(ch, TrieNode())
            node.size += 1
        node.ends += 1
    out = []
    for prefix, k in queries:
        node = root
        for ch in prefix:
            node = node.children.get(ch)
            if node is None:
                break
        if node is None or node.size < k:
            out.append("")
            continue
        path = prefix
        while True:
            if k <= node.ends:                 # the word ending here comes before its extensions
                out.append(path)
                break
            k -= node.ends
            for ch in sorted(node.children):
                child = node.children[ch]
                if k <= child.size:            # the answer is inside this subtree
                    node, path = child, path + ch
                    break
                k -= child.size                # skip the whole subtree at once
    return out
''', '''
def kth_word_with_prefix(words, queries):
    out = []
    for prefix, k in queries:
        c = sorted(w for w in words if w.startswith(prefix))
        out.append(c[k - 1] if k <= len(c) else "")
    return out
''', "Store subtree sizes. Then you can skip whole subtrees that are too small instead of listing their words.",
    "1) Each node stores `size` (words in its subtree) and `ends` (copies that end exactly here). "
    "2) Walk to the prefix's node; if it doesn't exist or its size is below k, the answer is empty. "
    "3) Descend: the words ending at the current node are alphabetically first, so if k ≤ ends, the current path is the answer. Otherwise subtract them. "
    "4) Visit children in letter order; if k ≤ child.size the answer is inside that child — go down; otherwise subtract child.size and move to the next child. "
    "Each query costs O(depth · σ) no matter how many words share the prefix.",
    "O(total length + q · L · σ)", "O(total length)",
    [(["apple", "app", "apply", "ape", "bat"], [["ap", 1], ["ap", 3], ["ap", 5], ["b", 1], ["", 5]]), (["a"], [["a", 1], ["a", 2]]), (["ab", "ab", "a"], [["a", 2], ["a", 3]]), (["x"], [["y", 1]]), (["ca", "cb", "c"], [["c", 3]])],
    kth_gen, cons=["1 ≤ len(words) ≤ 10^4", "1 ≤ k ≤ 10^4"], comp=["Google", "Amazon"]))

A(X("Count Words Lexicographically Smaller Than Each Query", "Medium", "Prefix counting", "count_smaller_words", "words: List[str]; queries: List[str]", "List[int]",
    "For each query, return how many entries of `words` (duplicates count) are strictly smaller than the query in lexicographic order (a proper prefix is smaller than the longer string).",
    '''
class TrieNode:
    def __init__(self):
        self.children = {}
        self.size = 0                          # words in this subtree
        self.ends = 0                          # words ending exactly here

def count_smaller_words(words, queries):
    root = TrieNode()
    for w in words:
        node = root
        node.size += 1
        for ch in w:
            node = node.children.setdefault(ch, TrieNode())
            node.size += 1
        node.ends += 1
    out = []
    for q in queries:
        node, total = root, 0
        for ch in q:
            total += node.ends                 # words equal to a proper prefix of q are smaller
            for c, child in node.children.items():
                if c < ch:
                    total += child.size        # whole subtrees that branch off to the left
            node = node.children.get(ch)
            if node is None:
                break
        out.append(total)
    return out
''', "def count_smaller_words(words, queries):\n    return [sum(w < q for w in words) for q in queries]\n",
    "Walk the query down the trie. Everything that branches off to the left of the path, and every word ending at a node strictly above the bottom, is smaller.",
    "1) Store subtree sizes and end counts in the trie. "
    "2) Walking the query, at the node for q[:i]: words ending exactly here are proper prefixes of q, hence smaller. Children with a letter smaller than q[i] hold only smaller words — add their whole subtree sizes. "
    "3) Then step to the child q[i]. If it doesn't exist, every remaining word below this node starts with a larger letter (or was already counted) — stop. "
    "4) Words equal to q and longer words that extend q are not smaller, so nothing is added at the end. "
    "This is a 'rank' query — the trie counterpart of binary search in a sorted list.",
    "O(total length + Σ len(q) · σ)", "O(total length)",
    [(["apple", "app", "banana", "ape", "b"], ["apple", "b", "a", "zzz"]), (["a"], ["a", "b", ""]), (["ab", "ab", "abc"], ["abc", "abd"]), ([], ["x"]), (["ca", "c", "cb"], ["cb", "ca"])],
    lambda r, big: (wl(r, sz(r, big, 2000, 0, 10), 1, 4), wl(r, sz(r, big, 1000, 1, 5), 0, 4)),
    cons=["0 ≤ len(words) ≤ 10^4", "1 ≤ len(queries) ≤ 10^4"], comp=["Google", "Amazon"]))

KEYPAD = {c: d for d, letters in {"2": "abc", "3": "def", "4": "ghi", "5": "jkl", "6": "mno", "7": "pqrs", "8": "tuv", "9": "wxyz"}.items() for c in letters}


def t9_gen(r, big):
    alpha = "adgjmptwbeh"
    words = wl(r, sz(r, big, 800, 1, 8), 1, 5, alpha)
    qs = ["".join(KEYPAD[c] for c in r.choice(words)[:r.randint(1, 3)]) if r.random() < 0.7 else rw(r, 1, 3, "23456789") for _ in range(sz(r, big, 100, 1, 4))]
    return (words, qs)


A(X("T9 Predictive Text Suggestions", "Medium", "Autocomplete", "t9_suggestions", "words: List[str]; queries: List[str]", "List[List[str]]",
    "On an old phone keypad, 2 = abc, 3 = def, 4 = ghi, 5 = jkl, 6 = mno, 7 = pqrs, 8 = tuv, 9 = wxyz. A word's key sequence replaces each letter by its key (\"good\" → \"4663\"). "
    "For each digit query, return the distinct words whose key sequence **starts with** the query, sorted alphabetically.",
    '''
class TrieNode:
    def __init__(self):
        self.children = {}
        self.words = []                        # dictionary words whose key sequence ends here

KEYS = {"2": "abc", "3": "def", "4": "ghi", "5": "jkl", "6": "mno", "7": "pqrs", "8": "tuv", "9": "wxyz"}

def t9_suggestions(words, queries):
    digit = {c: d for d, letters in KEYS.items() for c in letters}
    root = TrieNode()
    for w in set(words):                       # trie over digits, not letters
        node = root
        for ch in w:
            node = node.children.setdefault(digit[ch], TrieNode())
        node.words.append(w)
    out = []
    for q in queries:
        node = root
        for d in q:
            node = node.children.get(d)
            if node is None:
                break
        found, stack = [], [node] if node else []
        while stack:                           # everything below the query node completes it
            cur = stack.pop()
            found.extend(cur.words)
            stack.extend(cur.children.values())
        out.append(sorted(found))
    return out
''', '''
def t9_suggestions(words, queries):
    keys = {"2": "abc", "3": "def", "4": "ghi", "5": "jkl", "6": "mno", "7": "pqrs", "8": "tuv", "9": "wxyz"}
    digit = {c: d for d, letters in keys.items() for c in letters}
    code = {w: "".join(digit[c] for c in w) for w in set(words)}
    return [sorted(w for w, c in code.items() if c.startswith(q)) for q in queries]
''', "Build the trie over key digits instead of letters. Many words share one digit path — store them at the node where their key sequence ends.",
    "1) Translate each distinct word to its digit sequence and insert that sequence into a digit trie (at most 8 children per node); keep the word in a list at the end node. Words like 'good' and 'home' land on the same node (4663). "
    "2) For a query, walk its digits down the trie. "
    "3) Every word stored in the subtree of the reached node has a key sequence starting with the query — collect them with a DFS and sort. "
    "This is how predictive text maps ambiguous key presses back to dictionary words.",
    "O(total length + output · log output)", "O(total length)",
    [(["good", "home", "gone", "hood", "hi"], ["466", "4663", "44", "9"]), (["a", "b", "c"], ["2"]), (["dad"], ["323", "32", "3234"]), (["pat", "sat"], ["7"]), (["ad", "be"], ["23", "2"])],
    t9_gen, cons=["1 ≤ len(words) ≤ 10^4", "1 ≤ len(queries) ≤ 1000", "lowercase words"], comp=["Samsung", "Nokia", "Google"]))

# ---- END
FAMILIES = [Fam(f"trie-{d.lower()}", variants=[v for v in ALL if v["diff"] == d], topic=T)
            for d in ("Basic", "Easy", "Medium", "Hard", "Advanced")]
