import type { Item } from "../format";
import {
  Rng,
  buildItems,
  clock12,
  fracOpts,
  gcd,
  gcdAll,
  intOpts,
  lcm,
  lcmAll,
  mixed,
  mixedPct,
  modPow,
  nCr,
  nPr,
  fact,
  num,
  inr,
  numOpts,
  q,
  qadd,
  qdiv,
  qmul,
  qOpts,
  qstr,
  qsub,
  qval,
  textOpts,
  frac,
  isInt,
  names,
  MALE,
  FEMALE,
  type Difficulty,
  type Draft,
  type Opts,
  type Plan,
  type Q,
  type Template,
} from "./rng";

/**
 * Quantitative aptitude: every answer below is computed from the generated numbers, and every
 * distractor is the result of a named classic mistake (wrong base, adding instead of compounding,
 * forgetting relative speed, off-by-one counts, ...), with near misses only as a fallback.
 */

const SLUG = "quantitative";
const S = {
  NUM: "Number System",
  HCF: "HCF and LCM",
  SIMP: "Simplification",
  PCT: "Percentages",
  PL: "Profit, Loss and Discount",
  INT: "Simple and Compound Interest",
  RATIO: "Ratio, Proportion and Ages",
  AVG: "Averages, Mixtures and Alligation",
  WORK: "Time and Work",
  TSD: "Time, Speed and Distance",
  PNC: "Permutations and Combinations",
  PROB: "Probability",
} as const;

const mk = (prompt: string, o: Opts, difficulty: Difficulty, important: boolean, concept: string, why: string, mistakes?: string[]): Draft => ({
  prompt,
  ...o,
  difficulty,
  important,
  concept,
  why,
  mistakes,
});
const fl = Math.floor;
const days = (x: Q) => `${qstr(x)} days`;
const hrs = (x: Q) => `${qstr(x)} hours`;
const pctQ = (x: Q) => mixedPct(x[0], x[1]);

// =================================================================== Number System

const tz = (n: number, p = 5) => {
  let s = 0;
  for (let k = p; k <= n; k *= p) s += fl(n / k);
  return s;
};
const tzTerms = (n: number, p: number) => {
  const t: string[] = [];
  for (let k = p; k <= n; k *= p) t.push(String(fl(n / k)));
  return t;
};
const factorize = (n: number): [number, number][] => {
  const f: [number, number][] = [];
  for (let p = 2; p * p <= n; p++) {
    let e = 0;
    while (n % p === 0) {
      n /= p;
      e++;
    }
    if (e) f.push([p, e]);
  }
  if (n > 1) f.push([n, 1]);
  return f;
};
const fstr = (f: [number, number][]) => f.map(([p, e]) => (e === 1 ? `${p}` : `${p}^${e}`)).join(" × ");

const unitDigit: Template = (r) => {
  const d = r.pick([2, 3, 4, 7, 8, 9]);
  const base = d + 10 * r.int(1, 19);
  const e = r.int(21, 199);
  const cyc = [1, 2, 3, 4].map((k) => modPow(d, k, 10));
  const ans = modPow(d, e, 10);
  const rem = e % 4;
  const o = intOpts(ans, [cyc[rem % 4], rem === 0 ? 1 : (d * rem) % 10, (d * e) % 10], 0, 9);
  const prompt = r.pick([
    `What is the unit digit of ${base}^${e}?`,
    `Find the digit in the units place of ${base}^${e}.`,
    `What is the last digit of ${base} raised to the power ${e}?`,
  ]);
  return mk(
    prompt,
    o,
    1,
    true,
    "Cyclicity of unit digits: the last digit of a power depends only on the last digit of the base and repeats in a cycle of at most 4.",
    `Only the last digit ${d} matters. Powers of ${d} end in ${cyc.join(", ")} and then repeat every 4. ${e} = 4 × ${fl(e / 4)} + ${rem}, so take ${d}^${rem || 4}, which ends in ${ans}.${rem === 0 ? " A remainder of 0 means the 4th term of the cycle, not 1." : ""}`,
    ["Treating a remainder of 0 as power 0 (answer 1) instead of the 4th term of the cycle.", "Multiplying the base by the exponent instead of using the cycle."],
  );
};

const unitDigitProduct: Template = (r) => {
  const d1 = r.pick([2, 3, 7, 8, 9]);
  const d2 = r.pick([2, 3, 4, 7, 8, 9]);
  const b1 = d1 + 10 * r.int(1, 9);
  const b2 = d2 + 10 * r.int(1, 9);
  const e1 = r.int(15, 99);
  const e2 = r.int(15, 99);
  if (b1 === b2) return null;
  const u1 = modPow(d1, e1, 10);
  const u2 = modPow(d2, e2, 10);
  const ans = (u1 * u2) % 10;
  const o = intOpts(ans, [(u1 + u2) % 10, u1, u2, modPow((d1 * d2) % 10, e1, 10)], 0, 9);
  const prompt = r.pick([`What is the unit digit of ${b1}^${e1} × ${b2}^${e2}?`, `Find the units digit of the product ${b1}^${e1} × ${b2}^${e2}.`]);
  return mk(
    prompt,
    o,
    3,
    false,
    "The unit digit of a product is the unit digit of the product of the unit digits; each power is reduced with its cycle of 4.",
    `${e1} leaves remainder ${e1 % 4} on division by 4, so ${b1}^${e1} ends in ${u1}. ${e2} leaves remainder ${e2 % 4}, so ${b2}^${e2} ends in ${u2}. The product ends in the last digit of ${u1} × ${u2} = ${u1 * u2}, i.e. ${ans}.`,
    ["Adding the two unit digits instead of multiplying them.", "Using one combined cycle for both bases even though the exponents differ."],
  );
};

const trailingZeros: Template = (r) => {
  const n = r.int(126, 999);
  const ans = tz(n);
  const a = fl(n / 5);
  const b = fl(n / 25);
  const o = numOpts(ans, [a, a + b, fl(n / 10), ans + 1]);
  const prompt = r.pick([
    `How many trailing zeros does ${n}! have?`,
    `How many zeros are there at the end of ${n}! (${n} factorial)?`,
    `The product 1 × 2 × 3 × … × ${n} ends in how many zeros?`,
  ]);
  return mk(
    prompt,
    o,
    2,
    true,
    "Trailing zeros of n! = number of factor-5s in n! = ⌊n/5⌋ + ⌊n/25⌋ + ⌊n/125⌋ + … (2s are always more plentiful).",
    `Each trailing zero needs a 10 = 2 × 5, and 5s are scarcer than 2s, so count the 5s: ${tzTerms(n, 5).join(" + ")} = ${ans}. Stopping at ⌊${n}/5⌋ = ${a} misses the extra 5s in 25, 125, … .`,
    ["Counting only ⌊n/5⌋ and forgetting multiples of 25 and 125 contribute extra 5s.", "Dividing by 10 instead of counting factors of 5."],
  );
};

const remainderPow: Template = (r) => {
  const m = r.pick([7, 9, 11, 13]);
  const b = r.int(2, 9);
  if (gcd(b, m) !== 1) return null;
  let ord = 1;
  while (modPow(b, ord, m) !== 1) ord++;
  if (ord < 3) return null;
  const e = r.int(25, 150);
  const ans = modPow(b, e, m);
  const o = intOpts(ans, [modPow(b, e - 1, m), modPow(b, e + 1, m), (b * e) % m, e % m], 0, m - 1);
  const list = Array.from({ length: ord }, (_, i) => `${b}^${i + 1} → ${modPow(b, i + 1, m)}`).join(", ");
  const prompt = r.pick([`What is the remainder when ${b}^${e} is divided by ${m}?`, `Find the remainder of ${b}^${e} ÷ ${m}.`]);
  return mk(
    prompt,
    o,
    3,
    false,
    "Remainders of powers repeat: find the smallest k with b^k leaving remainder 1, then reduce the exponent modulo k.",
    `Remainders on division by ${m}: ${list}. So ${b}^${ord} leaves 1. ${e} = ${ord} × ${fl(e / ord)} + ${e % ord}, hence ${b}^${e} leaves the same remainder as ${b}^${e % ord}, which is ${ans}.`,
    ["Being off by one in the cycle position.", "Multiplying base and exponent instead of using the remainder cycle."],
  );
};

const remainderFactor: Template = (r) => {
  const k = r.pick([7, 9, 11, 13, 17, 19, 23]);
  const f = r.int(5, 30);
  const D = k * f;
  const rem = r.int(k + 1, D - 1);
  const ans = rem % k;
  if (ans === 0) return null;
  const o = intOpts(ans, [k - ans, rem % f, fl(rem / k)], 0, k - 1);
  const prompt = r.pick([
    `A number leaves a remainder of ${rem} when divided by ${D}. What remainder does the same number leave when divided by ${k}?`,
    `When a certain number is divided by ${D}, the remainder is ${rem}. Find the remainder when it is divided by ${k}.`,
  ]);
  return mk(
    prompt,
    o,
    2,
    true,
    "If the divisor D is a multiple of k, then (number mod k) = (remainder mod D) mod k.",
    `Write the number as ${D}q + ${rem}. Since ${D} = ${k} × ${f}, the part ${D}q is divisible by ${k}, so the remainder is ${rem} mod ${k} = ${ans} (${rem} = ${k} × ${fl(rem / k)} + ${ans}).`,
    ["Reporting the quotient ⌊rem/k⌋ instead of the remainder.", "Using this shortcut when the new divisor does not divide the old one."],
  );
};

const divDigit: Template = (r) => {
  const dv = r.pick([3, 9, 11, 9, 11]);
  const len = r.int(5, 7);
  const digits = Array.from({ length: len }, (_, i) => (i === 0 ? r.int(1, 9) : r.int(0, 9)));
  const pos = r.int(1, len - 1);
  const withD = (x: number) => digits.map((d, i) => (i === pos ? x : d));
  const ok = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9].filter((x) => Number(withD(x).join("")) % dv === 0);
  if (!ok.length) return null;
  const ans = ok[0];
  const shown = digits.map((d, i) => (i === pos ? "*" : String(d))).join("");
  const o = intOpts(ans, [ok[1] ?? ans + 5, (ans + (dv === 11 ? 1 : 3)) % 10, 9 - ans], 0, 9);
  let why: string;
  const known = digits.reduce((s, d, i) => (i === pos ? s : s + d), 0);
  if (dv === 11) {
    const ds = withD(ans).reverse();
    const odd = ds.filter((_, i) => i % 2 === 0).reduce((a, b) => a + b, 0);
    const even = ds.filter((_, i) => i % 2 === 1).reduce((a, b) => a + b, 0);
    why = `Divisibility by 11: (sum of digits in odd places from the right) − (sum in even places) must be 0 or a multiple of 11. Trying * = 0, 1, 2, … the first digit that works is ${ans}: the sums are ${odd} and ${even}, difference ${odd - even}.`;
  } else {
    why = `A number is divisible by ${dv} exactly when its digit sum is. The known digits add up to ${known}; the smallest digit that makes ${known} + * a multiple of ${dv} is ${ans} (${known} + ${ans} = ${known + ans}).`;
  }
  const prompt = r.pick([
    `What is the smallest digit that can replace * in ${shown} so that the number is divisible by ${dv}?`,
    `Find the least value of the digit * for which the number ${shown} is divisible by ${dv}.`,
  ]);
  return mk(prompt, o, 1, true, `Divisibility rule for ${dv}: ${dv === 11 ? "alternating digit-sum difference is a multiple of 11" : "digit sum is a multiple of " + dv}.`, why, [
    "Picking a digit that works but is not the smallest one.",
    dv === 11 ? "Using the digit-sum rule (for 3 and 9) instead of the alternating-sum rule for 11." : "Confusing the rule for 9 with the rule for 3.",
  ]);
};

const numDivisors: Template = (r) => {
  const a = r.int(1, 5);
  const b = r.int(1, 3);
  const c = r.int(0, 2);
  const d = r.pick([0, 0, 1]);
  const N = 2 ** a * 3 ** b * 5 ** c * 7 ** d;
  if (N > 50000 || N < 60) return null;
  const f = factorize(N);
  const ans = f.reduce((s, [, e]) => s * (e + 1), 1);
  const o = numOpts(ans, [f.reduce((s, [, e]) => s * e, 1), f.reduce((s, [, e]) => s + e + 1, 0), ans - 2]);
  const prompt = r.pick([`How many positive divisors does ${num(N)} have?`, `Find the total number of factors of ${num(N)}.`]);
  return mk(
    prompt,
    o,
    2,
    true,
    "If N = p^a × q^b × r^c, the number of positive divisors is (a+1)(b+1)(c+1).",
    `${num(N)} = ${fstr(f)}. Each divisor picks an exponent from 0 up to the full exponent for every prime, so the count is ${f.map(([, e]) => `(${e}+1)`).join(" × ")} = ${ans}.`,
    ["Multiplying the exponents themselves and forgetting the +1 (exponent 0 is allowed).", "Adding the (exponent + 1) terms instead of multiplying them."],
  );
};

const oddEvenDivisors: Template = (r) => {
  const a = r.int(1, 5);
  const b = r.int(1, 3);
  const c = r.int(0, 2);
  const N = 2 ** a * 3 ** b * 5 ** c;
  if (N > 30000 || N < 60) return null;
  const f = factorize(N);
  const total = f.reduce((s, [, e]) => s * (e + 1), 1);
  const odd = f.filter(([p]) => p !== 2).reduce((s, [, e]) => s * (e + 1), 1);
  const kind = r.pick(["odd", "even"]);
  const ans = kind === "odd" ? odd : total - odd;
  const o = numOpts(ans, [kind === "odd" ? total - odd : odd, total, total / 2, ans + (a + 1)]);
  return mk(
    `How many ${kind} divisors does ${num(N)} have?`,
    o,
    3,
    false,
    "Odd divisors ignore the factor 2 entirely: count divisors of the odd part. Even divisors = total − odd.",
    `${num(N)} = ${fstr(f)}. Total divisors = ${f.map(([, e]) => `(${e}+1)`).join(" × ")} = ${total}. Odd divisors use 2^0 only: ${odd}. ${kind === "odd" ? `So there are ${odd} odd divisors.` : `Even divisors = ${total} − ${odd} = ${ans}.`}`,
    ["Halving the total number of divisors.", "Including the factor 2 when counting odd divisors."],
  );
};

const sumDivisors: Template = (r) => {
  const a = r.int(1, 4);
  const b = r.int(1, 2);
  const c = r.int(0, 1);
  const N = 2 ** a * 3 ** b * 5 ** c;
  if (N > 2000) return null;
  const f = factorize(N);
  const ans = f.reduce((s, [p, e]) => s * ((p ** (e + 1) - 1) / (p - 1)), 1);
  const o = numOpts(ans, [ans - N, ans - N - 1, f.reduce((s, [p, e]) => s * (p ** e + 1), 1)]);
  return mk(
    `What is the sum of all positive divisors of ${num(N)}, including 1 and ${num(N)}?`,
    o,
    3,
    false,
    "Sum of divisors of p^a × q^b = (1 + p + … + p^a)(1 + q + … + q^b).",
    `${num(N)} = ${fstr(f)}. Sum = ${f.map(([p, e]) => `(${Array.from({ length: e + 1 }, (_, i) => p ** i).join(" + ")})`).join(" × ")} = ${f.map(([p, e]) => (p ** (e + 1) - 1) / (p - 1)).join(" × ")} = ${num(ans)}.`,
    ["Excluding the number itself when the question asks for all divisors.", "Using (p^a + 1) instead of the full geometric sum 1 + p + … + p^a."],
  );
};

const apSum: Template = (r) => {
  const k = r.int(6, 19);
  const A = r.int(50, 300);
  const B = A + r.int(150, 600);
  if (A % k === 0 || B % k === 0) return null;
  const first = Math.ceil(A / k) * k;
  const last = fl(B / k) * k;
  const n = (last - first) / k + 1;
  const Sm = (n * (first + last)) / 2;
  const o = numOpts(Sm, [Sm - last, Sm + last + k, ((n - 1) * (first + last)) / 2]);
  const prompt = r.pick([
    `What is the sum of all multiples of ${k} lying between ${A} and ${B}?`,
    `Find the sum of all numbers between ${A} and ${B} that are divisible by ${k}.`,
  ]);
  return mk(
    prompt,
    o,
    3,
    false,
    "Multiples of k form an AP: n = (last − first)/k + 1 terms, sum = n × (first + last)/2.",
    `First multiple of ${k} after ${A} is ${first}; last before ${B} is ${last}. Number of terms = (${last} − ${first}) ÷ ${k} + 1 = ${n}. Sum = ${n} × (${first} + ${last}) ÷ 2 = ${num(Sm)}.`,
    ["Forgetting the +1 when counting terms of an AP.", "Using the given bounds instead of the first and last actual multiples."],
  );
};

const inclExcl: Template = (r) => {
  const a = r.int(3, 9);
  const b = r.int(4, 15);
  if (a >= b || b % a === 0) return null;
  const N = r.int(200, 1000);
  const L = lcm(a, b);
  const na = fl(N / a);
  const nb = fl(N / b);
  const nl = fl(N / L);
  const either = na + nb - nl;
  const mode = r.pick(["or", "neither"]);
  const ans = mode === "or" ? either : N - either;
  const cands = mode === "or" ? [na + nb, na + nb - 2 * nl, na + nb - fl(N / (a * b))] : [N - na - nb, either, N - na - nb + 2 * nl];
  const o = numOpts(ans, cands);
  const prompt =
    mode === "or"
      ? `How many integers from 1 to ${N} are divisible by ${a} or ${b} (or both)?`
      : `How many integers from 1 to ${N} are divisible by neither ${a} nor ${b}?`;
  return mk(
    prompt,
    o,
    2,
    true,
    "Inclusion–exclusion: |A ∪ B| = |A| + |B| − |A ∩ B|, where numbers divisible by both are multiples of LCM(a, b).",
    `Multiples of ${a}: ⌊${N}/${a}⌋ = ${na}. Multiples of ${b}: ${nb}. Multiples of both = multiples of LCM ${L}: ${nl}. Divisible by ${a} or ${b} = ${na} + ${nb} − ${nl} = ${either}.${mode === "neither" ? ` Neither = ${N} − ${either} = ${ans}.` : ""}`,
    ["Forgetting to subtract the numbers counted twice.", gcd(a, b) > 1 ? `Using ${a} × ${b} instead of the LCM ${L} for "both".` : "Subtracting the overlap twice."],
  );
};

const legendre: Template = (r) => {
  const p = r.pick([2, 3, 7]);
  const n = r.int(30, 200);
  const ans = tz(n, p);
  const o = numOpts(ans, [fl(n / p), fl(n / p) + fl(n / (p * p)), fl(n / (p - 1 || 1)) - 1]);
  const prompt = r.pick([`What is the highest power of ${p} that divides ${n}! exactly?`, `Find the largest k such that ${p}^k divides ${n}!.`]);
  return mk(
    prompt,
    o,
    3,
    false,
    "Legendre's formula: the exponent of a prime p in n! is ⌊n/p⌋ + ⌊n/p²⌋ + ⌊n/p³⌋ + … .",
    `Exponent of ${p} in ${n}! = ${tzTerms(n, p).join(" + ")} = ${ans}. Multiples of ${p * p}, ${p ** 3}, … each contribute an extra factor of ${p}.`,
    ["Stopping after ⌊n/p⌋.", "Applying the formula to a composite number directly."],
  );
};

const COMPOSITES: [number, [number, number][]][] = [
  [6, [[2, 1], [3, 1]]],
  [12, [[2, 2], [3, 1]]],
  [15, [[3, 1], [5, 1]]],
  [18, [[2, 1], [3, 2]]],
  [20, [[2, 2], [5, 1]]],
  [24, [[2, 3], [3, 1]]],
  [45, [[3, 2], [5, 1]]],
];
const legendreComposite: Template = (r) => {
  const [c, f] = r.pick(COMPOSITES);
  const n = r.int(25, 120);
  const parts = f.map(([p, e]) => ({ p, e, ex: tz(n, p), k: fl(tz(n, p) / e) }));
  const ans = Math.min(...parts.map((x) => x.k));
  const o = numOpts(ans, [...parts.map((x) => x.k), ...parts.map((x) => x.ex)]);
  return mk(
    `What is the largest power of ${c} that divides ${n}! exactly?`,
    o,
    4,
    false,
    "For a composite divisor, factor it into primes, find each prime's exponent in n! with Legendre's formula, divide by the prime's power in the divisor and take the minimum.",
    `${c} = ${fstr(f)}. ${parts.map((x) => `Exponent of ${x.p} in ${n}! is ${x.ex}, giving ⌊${x.ex}/${x.e}⌋ = ${x.k}`).join("; ")}. The scarcer prime limits the power, so the answer is ${ans}.`,
    ["Taking the larger value instead of the minimum.", "Forgetting to divide by the prime's exponent in the composite (e.g. 4 = 2² in 12)."],
  );
};

// =================================================================== HCF and LCM

const hcfLcmBasic: Template = (r) => {
  const h = r.int(2, 12);
  const k = r.int(2, 3);
  const ms = r.pickN([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 14, 15], k);
  const nums = ms.map((m) => h * m).sort((x, y) => x - y);
  if (nums[k - 1] > 300 || nums[0] < 6) return null;
  const H = gcdAll(nums);
  const L = lcmAll(nums);
  const ask = r.pick(["HCF", "LCM"]);
  const list = nums.slice(0, -1).join(", ") + " and " + nums[k - 1];
  const prod = nums.reduce((a, b) => a * b, 1);
  const o = ask === "LCM" ? numOpts(L, [H, L * 2, k === 2 ? prod : L / 2, nums[k - 1] * 2]) : numOpts(H, [L, H * 2, nums[0], H / 2], num, { min: 1 });
  const fs = nums.map((n) => `${n} = ${fstr(factorize(n))}`).join("; ");
  return mk(
    r.pick([`Find the ${ask} of ${list}.`, `What is the ${ask === "HCF" ? "highest common factor" : "least common multiple"} of ${list}?`]),
    o,
    1,
    true,
    "HCF = product of common primes with the lowest powers; LCM = product of all primes with the highest powers.",
    `${fs}. HCF takes common primes at their lowest powers: ${H}. LCM takes every prime at its highest power: ${L}. So the ${ask} is ${ask === "HCF" ? H : L}.`,
    ["Swapping HCF and LCM.", "Multiplying the numbers instead of taking the highest powers."],
  );
};

const coprimePair = (r: Rng, lo: number, hi: number): [number, number] | null => {
  const m = r.int(lo, hi);
  const n = r.int(lo, hi);
  return m !== n && gcd(m, n) === 1 ? [m, n] : null;
};

const productRule: Template = (r) => {
  const h = r.int(4, 25);
  const p = coprimePair(r, 2, 15);
  if (!p) return null;
  const [m, n] = p;
  const a = h * m;
  const b = h * n;
  const L = h * m * n;
  const o = numOpts(b, [m * n, L - a, n, (h * L) / (2 * a)]);
  return mk(
    r.pick([
      `The HCF of two numbers is ${h} and their LCM is ${L}. If one of the numbers is ${a}, what is the other?`,
      `Two numbers have LCM ${L} and HCF ${h}. One of them is ${a}. Find the other number.`,
    ]),
    o,
    2,
    true,
    "For any two numbers, HCF × LCM = product of the two numbers.",
    `Other number = HCF × LCM ÷ given number = ${h} × ${L} ÷ ${a} = ${b}. Check: HCF(${a}, ${b}) = ${h} and LCM = ${L}.`,
    ["Dividing LCM by HCF, which gives the product of the co-prime parts, not the number.", "Using HCF × LCM = product for three numbers, where it does not hold."],
  );
};

const ratioHcf: Template = (r) => {
  const h = r.int(3, 20);
  const p = coprimePair(r, 2, 9);
  if (!p) return null;
  const [m, n] = p;
  const ask = r.pick(["LCM", "sum"]);
  const ans = ask === "LCM" ? h * m * n : h * (m + n);
  const o = numOpts(ans, ask === "LCM" ? [h * (m + n), m * n, h * h * m * n] : [h * m * n, m + n, h * (m + n) * 2]);
  return mk(
    ask === "LCM"
      ? `Two numbers are in the ratio ${m} : ${n} and their HCF is ${h}. What is their LCM?`
      : `Two numbers are in the ratio ${m} : ${n} and their HCF is ${h}. What is the sum of the numbers?`,
    o,
    2,
    false,
    "If two numbers are in the ratio m : n (co-prime) with HCF h, the numbers are hm and hn, and their LCM is hmn.",
    `The numbers are ${h} × ${m} = ${h * m} and ${h} × ${n} = ${h * n}. ${ask === "LCM" ? `LCM = ${h} × ${m} × ${n} = ${ans}.` : `Sum = ${h * m} + ${h * n} = ${ans}.`}`,
  );
};

const INTERVALS = [4, 5, 6, 8, 9, 10, 12, 15, 16, 18, 20, 24, 25, 30, 36, 40, 45];
const bells: Template = (r) => {
  const iv = r.pickN(INTERVALS, 3).sort((a, b) => a - b);
  const L = lcmAll(iv);
  if (L > 360 || L < 30 || L === iv[2]) return null;
  const start = r.pick([6, 7, 8, 9, 10]) * 60 + r.pick([0, 15, 30]);
  const ctx = r.pick([
    `Three bells toll at intervals of ${iv[0]}, ${iv[1]} and ${iv[2]} minutes. They toll together at ${clock12(start)}. When will they next toll together?`,
    `Three buses leave a depot every ${iv[0]}, ${iv[1]} and ${iv[2]} minutes respectively. If all three leave together at ${clock12(start)}, at what time will they next leave together?`,
    `Three runners complete a lap of a circular track in ${iv[0]}, ${iv[1]} and ${iv[2]} minutes. They start together from the starting line at ${clock12(start)}. When will they next be together at the starting line?`,
  ]);
  const sum = iv[0] + iv[1] + iv[2];
  const prod2 = iv[0] * iv[1];
  const o = textOpts(clock12(start + L), [clock12(start + sum), clock12(start + L / 2), clock12(start + (prod2 <= 600 ? prod2 : L + 60)), clock12(start + 2 * L)]);
  return mk(
    ctx,
    o,
    2,
    true,
    "Events repeating at fixed intervals coincide again after the LCM of the intervals.",
    `They coincide after LCM(${iv.join(", ")}) = ${L} minutes = ${fl(L / 60)} h ${L % 60} min after ${clock12(start)}, i.e. at ${clock12(start + L)}.`,
    ["Adding the intervals instead of taking their LCM.", "Using the HCF, which gives a common divisor, not the next common time."],
  );
};

const bellsCount: Template = (r) => {
  const iv = r.pickN([2, 3, 4, 5, 6, 8, 9, 10, 12, 15, 16, 18, 20], 3).sort((a, b) => a - b);
  const L = lcmAll(iv);
  if (L < 20 || L > 400 || L === iv[2]) return null;
  const T = r.pick([30, 45, 60]);
  const ans = fl((T * 60) / L);
  if (ans < 3) return null;
  const o = numOpts(ans, [ans + 1, fl((T * 60) / (iv[0] * iv[1] * iv[2])) || ans + 3, fl((T * 60) / (iv[0] + iv[1] + iv[2]))]);
  return mk(
    `Three lights blink every ${iv[0]}, ${iv[1]} and ${iv[2]} seconds. They blink together at the start. How many times will they blink together in the next ${T} minutes (not counting the start)?`,
    o,
    3,
    false,
    "Coincidences happen every LCM of the intervals; count how many whole LCM periods fit in the time window.",
    `LCM(${iv.join(", ")}) = ${L} s. In ${T} minutes = ${T * 60} s they coincide ⌊${T * 60}/${L}⌋ = ${ans} times after the start.`,
    ["Adding 1 for the starting blink when the question excludes it."],
  );
};

const greatestDivRem: Template = (r) => {
  const h = r.int(11, 60);
  const rs = [r.int(1, h - 1), r.int(1, h - 1), r.int(1, h - 1)];
  const xs = rs.map((x) => h * r.int(5, 60) + x);
  if (new Set(xs).size < 3) return null;
  const ans = gcdAll(xs.map((x, i) => x - rs[i]));
  if (ans <= Math.max(...rs)) return null;
  const o = numOpts(ans, [gcdAll(xs), gcdAll(xs.map((x, i) => x + rs[i])), ans * 2, fl(ans / 2)]);
  return mk(
    `What is the greatest number that divides ${xs[0]}, ${xs[1]} and ${xs[2]}, leaving remainders ${rs[0]}, ${rs[1]} and ${rs[2]} respectively?`,
    o,
    2,
    true,
    "Subtract each remainder from its number; the required divisor is the HCF of the results.",
    `${xs[0]} − ${rs[0]} = ${xs[0] - rs[0]}, ${xs[1]} − ${rs[1]} = ${xs[1] - rs[1]}, ${xs[2]} − ${rs[2]} = ${xs[2] - rs[2]}. HCF of these = ${ans}, which is larger than every remainder, so it is valid.`,
    ["Taking the HCF of the original numbers without removing the remainders.", "Adding the remainders instead of subtracting them."],
  );
};

const sameRemainder: Template = (r) => {
  const h = r.int(7, 40);
  const rem = r.int(1, h - 1);
  const ks = r.pickN(Array.from({ length: 80 }, (_, i) => i + 10), 3).sort((a, b) => a - b);
  const xs = ks.map((k) => h * k + rem);
  const ans = gcd(xs[1] - xs[0], xs[2] - xs[1]);
  const o = numOpts(ans, [gcdAll(xs), xs[1] - xs[0], ans * 2, rem]);
  return mk(
    r.pick([
      `Find the greatest number that divides ${xs[0]}, ${xs[1]} and ${xs[2]} leaving the same remainder in each case.`,
      `What is the largest number which, when it divides ${xs[0]}, ${xs[1]} and ${xs[2]}, leaves the same remainder each time?`,
    ]),
    o,
    3,
    false,
    "If numbers leave the same remainder on division by d, then d divides all their pairwise differences: d = HCF of the differences.",
    `Differences: ${xs[1]} − ${xs[0]} = ${xs[1] - xs[0]}, ${xs[2]} − ${xs[1]} = ${xs[2] - xs[1]}. HCF(${xs[1] - xs[0]}, ${xs[2] - xs[1]}) = ${ans}. Each number leaves remainder ${xs[0] % ans} on division by ${ans}.`,
    ["Taking the HCF of the numbers themselves.", "Using only one difference."],
  );
};

const leastRemainder: Template = (r) => {
  const ds = r.pickN([4, 5, 6, 8, 9, 10, 12, 15, 16, 18, 20], 3).sort((a, b) => a - b);
  const L = lcmAll(ds);
  if (L > 500 || L === ds[2]) return null;
  const mode = r.pick(["same", "short"]);
  if (mode === "same") {
    const rem = r.int(1, ds[0] - 1);
    const ans = L + rem;
    const o = numOpts(ans, [L, L - rem, 2 * L + rem, ds[0] * ds[1] * ds[2] + rem]);
    return mk(
      `What is the smallest number which, when divided by ${ds[0]}, ${ds[1]} and ${ds[2]}, leaves a remainder of ${rem} in each case?`,
      o,
      3,
      true,
      "A number leaving the same remainder r on division by several divisors is LCM × k + r; the smallest (above r) is LCM + r.",
      `LCM(${ds.join(", ")}) = ${L}. Add the common remainder: ${L} + ${rem} = ${ans}.`,
      ["Subtracting the remainder instead of adding it.", "Multiplying the divisors instead of taking their LCM."],
    );
  }
  const k = r.int(1, ds[0] - 1);
  const ans = L - k;
  const o = numOpts(ans, [L + k, L, 2 * L - k, L - 2 * k]);
  return mk(
    `Find the least number which, when divided by ${ds[0]}, ${ds[1]} and ${ds[2]}, leaves remainders ${ds[0] - k}, ${ds[1] - k} and ${ds[2] - k} respectively.`,
    o,
    3,
    true,
    "When each remainder is short of its divisor by the same k, the number is LCM × n − k; the least is LCM − k.",
    `Each divisor minus its remainder is ${k}, so the number + ${k} is a common multiple. LCM(${ds.join(", ")}) = ${L}, hence the number is ${L} − ${k} = ${ans}.`,
    ["Adding the constant gap instead of subtracting it.", "Taking LCM + remainder for unequal remainders."],
  );
};

const leastRemDivisible: Template = (r) => {
  const ds = r.pickN([2, 3, 4, 5, 6, 8, 9, 10, 12, 15], 3).sort((a, b) => a - b);
  const L = lcmAll(ds);
  const p = r.pick([7, 11, 13]);
  if (L > 200 || gcd(L, p) !== 1 || L === ds[2]) return null;
  const rem = r.int(1, ds[0] - 1);
  let t = 1;
  while ((L * t + rem) % p !== 0) t++;
  const ans = L * t + rem;
  const o = numOpts(ans, [L + rem, L * p + rem, L * (t + 1) + rem, L * t]);
  return mk(
    `Find the least number which leaves a remainder of ${rem} when divided by ${ds[0]}, ${ds[1]} or ${ds[2]}, but is exactly divisible by ${p}.`,
    o,
    4,
    false,
    "Numbers leaving remainder r on division by each divisor have the form LCM·k + r; test k = 1, 2, 3, … for divisibility by the extra number.",
    `LCM(${ds.join(", ")}) = ${L}, so the number is ${L}k + ${rem}. Trying k = 1, 2, … the first value divisible by ${p} is k = ${t}: ${L} × ${t} + ${rem} = ${ans} = ${p} × ${ans / p}.`,
    ["Stopping at LCM + remainder without checking divisibility by the extra number.", "Multiplying the LCM by the extra divisor, which is not the least solution."],
  );
};

const extremeMultiple: Template = (r) => {
  const ds = r.pickN([6, 8, 9, 10, 12, 15, 16, 18, 20, 24, 25, 30, 36], 3).sort((a, b) => a - b);
  const L = lcmAll(ds);
  if (L > 1500 || L < 60 || L === ds[2]) return null;
  const mode = r.pick(["largest 4", "smallest 4", "smallest 5", "largest 5"]);
  const [lo, hi] = mode.endsWith("4") ? [1000, 9999] : [10000, 99999];
  const ans = mode.startsWith("largest") ? fl(hi / L) * L : Math.ceil(lo / L) * L;
  const wrongBase = mode.startsWith("largest") ? hi - (hi % (ds[0] * ds[1])) : Math.ceil(lo / (ds[0] * ds[1])) * ds[0] * ds[1];
  const o = numOpts(ans, [wrongBase, mode.startsWith("largest") ? ans - L : ans + L, mode.startsWith("largest") ? hi - L : lo + L]);
  const kind = mode.endsWith("4") ? "four-digit" : "five-digit";
  return mk(
    `What is the ${mode.split(" ")[0]} ${kind} number that is exactly divisible by each of ${ds[0]}, ${ds[1]} and ${ds[2]}?`,
    o,
    3,
    false,
    "A number divisible by each of several numbers is a multiple of their LCM; find the extreme multiple in the required range.",
    `LCM(${ds.join(", ")}) = ${L}. ${mode.startsWith("largest") ? `${hi} ÷ ${L} leaves remainder ${hi % L}, so ${hi} − ${hi % L} = ${ans}.` : `${lo} ÷ ${L} leaves remainder ${lo % L}, so ${lo} + ${L - (lo % L)} = ${ans}.`}`,
    ["Using the product of two of the numbers instead of the LCM.", mode.startsWith("largest") ? "Subtracting the LCM from the largest number instead of the remainder." : "Adding the LCM instead of (LCM − remainder)."],
  );
};

const tiles: Template = (r) => {
  const h = r.pick([12, 15, 16, 18, 20, 24, 25, 30, 36, 40, 45, 48]);
  const p = coprimePair(r, 5, 20);
  if (!p) return null;
  const [m, n] = p.sort((a, b) => b - a) as [number, number];
  const Lc = h * m;
  const Wc = h * n;
  const cm = (x: number) => (x >= 100 ? `${fl(x / 100)} m ${x % 100} cm` : `${x} cm`);
  const ans = m * n;
  const o = numOpts(ans, [4 * m * n, m + n, 2 * (m + n)]);
  return mk(
    `A room floor is ${cm(Lc)} long and ${cm(Wc)} wide. What is the least number of identical square tiles needed to cover it exactly?`,
    o,
    3,
    true,
    "The largest square tile that fits exactly has side = HCF of length and breadth; least number of tiles = area ÷ tile area.",
    `In cm the floor is ${Lc} × ${Wc}. Largest tile side = HCF(${Lc}, ${Wc}) = ${h} cm. Tiles = (${Lc}/${h}) × (${Wc}/${h}) = ${m} × ${n} = ${ans}.`,
    ["Mixing metres and centimetres before taking the HCF.", "Adding the tile counts along length and breadth instead of multiplying them."],
  );
};

const fracHcfLcm: Template = (r) => {
  const f1 = q(r.int(1, 12), r.int(2, 15));
  const f2 = q(r.int(1, 12), r.int(2, 15));
  if (f1[1] === 1 || f2[1] === 1 || f1[1] === f2[1] || f1[0] === f2[0]) return null;
  const ask = r.pick(["HCF", "LCM"]);
  const H: Q = q(gcd(f1[0], f2[0]), lcm(f1[1], f2[1]));
  const L: Q = q(lcm(f1[0], f2[0]), gcd(f1[1], f2[1]));
  const ans = ask === "HCF" ? H : L;
  const s = (x: Q) => frac(x[0], x[1]);
  const o = textOpts(s(ans), [s(ask === "HCF" ? L : H), s(q(gcd(f1[0], f2[0]), gcd(f1[1], f2[1]))), s(q(lcm(f1[0], f2[0]), lcm(f1[1], f2[1]))), s(qmul(ans, q(2)))]);
  return mk(
    `What is the ${ask} of the fractions ${s(f1)} and ${s(f2)}?`,
    o,
    3,
    false,
    "HCF of fractions = HCF of numerators ÷ LCM of denominators; LCM of fractions = LCM of numerators ÷ HCF of denominators (fractions in lowest terms).",
    `Numerators ${f1[0]}, ${f2[0]}: HCF ${gcd(f1[0], f2[0])}, LCM ${lcm(f1[0], f2[0])}. Denominators ${f1[1]}, ${f2[1]}: HCF ${gcd(f1[1], f2[1])}, LCM ${lcm(f1[1], f2[1])}. ${ask} = ${ask === "HCF" ? `${gcd(f1[0], f2[0])}/${lcm(f1[1], f2[1])}` : `${lcm(f1[0], f2[0])}/${gcd(f1[1], f2[1])}`} = ${s(ans)}.`,
    ["Taking HCF of numerators over HCF of denominators.", "Swapping the HCF and LCM formulas for fractions."],
  );
};

// =================================================================== Simplification

const bodmas: Template = (r) => {
  const form = r.int(0, 2);
  if (form === 0) {
    const b = r.int(2, 9);
    const c = r.int(2, 6);
    const a = b * c * r.int(2, 12);
    const d = r.int(5, 60);
    const e = r.int(2, 9);
    const f = r.int(2, 9);
    const ans = (a / b) * c + d - e * f;
    if (ans <= 0) return null;
    const o = numOpts(ans, [a / (b * c) + d - e * f, ((a / b) * c + d - e) * f, (a / b) * c + (d - e) * f], num, { min: -1e9 });
    return mk(
      `Simplify: ${a} ÷ ${b} × ${c} + ${d} − ${e} × ${f}`,
      o,
      1,
      true,
      "BODMAS: brackets, orders, then division and multiplication left to right, then addition and subtraction left to right.",
      `Left to right for ÷ and ×: ${a} ÷ ${b} = ${a / b}, × ${c} = ${(a / b) * c}. Then ${e} × ${f} = ${e * f}. Finally ${(a / b) * c} + ${d} − ${e * f} = ${ans}.`,
      ["Doing the multiplication before the division (÷ and × have equal priority, left to right).", "Working strictly left to right and ignoring that × comes before + and −."],
    );
  }
  if (form === 1) {
    const d = r.int(2, 9);
    const c = d * r.int(1, 6);
    const b = r.int(2, 12);
    const a = r.int(60, 200);
    const e = r.int(3, 40);
    const ans = a - (b * c) / d + e;
    if (ans <= 0) return null;
    const o = numOpts(ans, [((a - b) * c) / d + e, a - (b * c) / d - e, a - (b * c) / (d + e)], num, { min: -1e9 });
    return mk(
      `Simplify: ${a} − ${b} × ${c} ÷ ${d} + ${e}`,
      o,
      1,
      true,
      "BODMAS: × and ÷ are done before + and −; a minus sign applies only to the term right after it.",
      `${b} × ${c} = ${b * c}; ÷ ${d} = ${(b * c) / d}. Then ${a} − ${(b * c) / d} + ${e} = ${ans}.`,
      ["Subtracting before multiplying.", "Treating − … + e as −(… + e)."],
    );
  }
  const a = r.int(2, 9);
  const b = r.int(10, 40);
  const c = r.int(2, 9);
  const d = r.int(2, 9);
  if (b <= c) return null;
  const e = r.int(2, 6);
  const inner = (b - c) * d;
  if (inner % e) return null;
  const ans = a + inner / e;
  const o = numOpts(ans, [((a + b - c) * d) / e, a + b - (c * d) / e, (a + b - c * d) / e], num, { min: -1e9 });
  return mk(
    `Simplify: ${a} + (${b} − ${c}) × ${d} ÷ ${e}`,
    o,
    1,
    false,
    "Brackets first, then × and ÷ left to right, then + and −.",
    `Bracket: ${b} − ${c} = ${b - c}. Then × ${d} = ${inner}, ÷ ${e} = ${inner / e}. Finally ${a} + ${inner / e} = ${ans}.`,
    ["Adding the number in front of the bracket before multiplying."],
  );
};

const fractionExpr: Template = (r) => {
  const A = q(r.int(1, 5), r.int(2, 6));
  const C = q(r.int(1, 9), r.int(2, 9));
  const B = q(r.int(1, 5), r.int(2, 7));
  const Dd = q(r.int(1, 5), r.int(2, 7));
  if (A[1] === 1 || C[1] === 1 || B[1] === 1 || Dd[1] === 1) return null;
  const ans = qadd(A, qdiv(C, qmul(B, Dd)));
  if (ans[1] > 200) return null;
  const s = (x: Q) => frac(x[0], x[1]);
  const o = qOpts(ans, [qadd(A, qmul(qdiv(C, B), Dd)), qdiv(qadd(A, C), qmul(B, Dd)), qadd(A, qadd(qdiv(C, B), Dd))]);
  return mk(
    `Simplify: ${s(A)} + ${s(C)} ÷ ${s(B)} of ${s(Dd)}`,
    o,
    2,
    false,
    `"of" means multiplication and is done before ordinary ÷ and × (the O in BODMAS).`,
    `First "of": ${s(B)} of ${s(Dd)} = ${s(qmul(B, Dd))}. Then ${s(C)} ÷ ${s(qmul(B, Dd))} = ${s(qdiv(C, qmul(B, Dd)))}. Finally ${s(A)} + ${s(qdiv(C, qmul(B, Dd)))} = ${qstr(ans)}.`,
    ["Dividing first and then multiplying, ignoring that 'of' binds first.", "Adding before dividing."],
  );
};

const identity: Template = (r) => {
  const a = r.int(31, 97);
  const b = r.int(11, a - 7);
  const form = r.int(0, 1);
  if (form === 0) {
    const o = numOpts(a + b, [a - b, a * b - (a + b) > 0 && a * b < 5000 ? a * b : 2 * a, a + b + 2 * b]);
    return mk(
      `Simplify: (${a} × ${a} − ${b} × ${b}) ÷ (${a} − ${b})`,
      o,
      2,
      false,
      "a² − b² = (a + b)(a − b), so (a² − b²) ÷ (a − b) = a + b.",
      `${a}² − ${b}² = (${a} + ${b})(${a} − ${b}). Dividing by (${a} − ${b}) leaves ${a} + ${b} = ${a + b}. No need to square anything.`,
      ["Squaring and dividing by hand and making an arithmetic slip.", "Thinking the result is a − b."],
    );
  }
  const sq = (a + b) ** 2 + (a - b) ** 2;
  const o = numOpts(sq, [2 * a * a, (a + b) ** 2 - (a - b) ** 2, a * a + b * b]);
  return mk(
    `What is the value of (${a} + ${b})² + (${a} − ${b})²?`,
    o,
    2,
    false,
    "(a + b)² + (a − b)² = 2(a² + b²); (a + b)² − (a − b)² = 4ab.",
    `(a + b)² + (a − b)² = 2(a² + b²) = 2(${a * a} + ${b * b}) = ${num(sq)}.`,
    ["Forgetting the factor 2.", "Using the identity for the difference, 4ab."],
  );
};

const pctOfSum: Template = (r) => {
  const p1 = r.pick([5, 8, 12, 15, 16, 24, 25, 35, 45, 60, 75]);
  const p2 = r.pick([10, 12.5, 20, 30, 40, 62.5, 37.5]);
  const x = r.step(40, 900, 20);
  const y = r.step(80, 960, 40);
  const ans = (p1 * x) / 100 + (p2 * y) / 100;
  if (!isInt(ans)) return null;
  const o = numOpts(ans, [((p1 + p2) * (x + y)) / 100, (p1 * (x + y)) / 100, (p1 * x + p2 * y) / 10]);
  return mk(
    `What is ${num(p1)}% of ${x} + ${num(p2)}% of ${y}?`,
    o,
    1,
    false,
    "x% of y = x × y ÷ 100; fraction equivalents (12.5% = 1/8, 37.5% = 3/8, 62.5% = 5/8) speed this up.",
    `${num(p1)}% of ${x} = ${num((p1 * x) / 100)}; ${num(p2)}% of ${y} = ${num((p2 * y) / 100)}. Sum = ${num(ans)}.`,
    ["Adding the percentages and the numbers separately, then multiplying."],
  );
};

const approx: Template = (r) => {
  const form = r.int(0, 1);
  if (form === 0) {
    const p = r.pick([20, 25, 40, 50, 60, 75]);
    const X = r.step(400, 2400, 40);
    const Z = r.int(3, 9);
    const Y = Z * r.int(20, 90);
    const ans = (p * X) / 100 + Y / Z;
    if (!isInt(ans)) return null;
    const step = ans > 400 ? 20 : 10;
    const o = numOpts(ans, [ans + step, ans - step, ans + 2 * step]);
    return mk(
      `What is the approximate value of ${(p - 0.02).toFixed(2)}% of ${(X + 0.03).toFixed(2)} + ${(Y - 0.1).toFixed(1)} ÷ ${(Z + 0.01).toFixed(2)}?`,
      o,
      3,
      true,
      "Approximation: round each number to the nearest convenient value, then apply BODMAS.",
      `Round: ${p}% of ${X} + ${Y} ÷ ${Z} = ${(p * X) / 100} + ${Y / Z} = ${ans}. The tiny adjustments do not change the nearest option.`,
    );
  }
  const s = r.int(12, 45);
  const m = r.int(3, 12);
  const k = r.int(10, 80);
  const ans = s * m + k;
  const o = numOpts(ans, [ans + 10, ans - 10, ans + 20]);
  return mk(
    `Find the approximate value of √${s * s + r.pick([-2, -1, 1, 2])} × ${(m - 0.02).toFixed(2)} + ${(k + 0.04).toFixed(2)}.`,
    o,
    3,
    true,
    "Replace a square root of a near-perfect square by the nearby integer root, then round the other numbers.",
    `√${s * s} = ${s}, so the value ≈ ${s} × ${m} + ${k} = ${s * m} + ${k} = ${ans}.`,
  );
};

const missingX: Template = (r) => {
  const a = r.int(3, 25);
  const p = r.pick([10, 15, 20, 25, 30, 40, 45, 60, 75]);
  const x = r.int(4, 40);
  const b = (a * x * 100) / p;
  if (!isInt(b) || b > 20000) return null;
  const o = numOpts(x, [(p * b) / 100 - a, (p * b) / (100 * a) + a > 0 ? x + a : x * 2, (b * a) / p / 10]);
  return mk(
    `What number should replace ? in: ${a} × ? = ${p}% of ${num(b)}`,
    o,
    1,
    false,
    "Evaluate the known side first, then divide to isolate the unknown.",
    `${p}% of ${num(b)} = ${num((p * b) / 100)}. So ? = ${num((p * b) / 100)} ÷ ${a} = ${x}.`,
  );
};

const recurring: Template = (r) => {
  const form = r.int(0, 2);
  if (form === 0) {
    const ab = r.int(10, 98);
    if (ab % 11 === 0) return null;
    const a = fl(ab / 10);
    const b = ab % 10;
    const shown = `0.${a}${b}${a}${b}${a}${b}…`;
    const o = fracOpts([ab, 99], [[ab, 100], [ab, 90], [ab, 999]]);
    return mk(
      `Express the recurring decimal ${shown} (with "${a}${b}" repeating) as a fraction in lowest terms.`,
      o,
      3,
      false,
      "A pure recurring decimal 0.(ab)(ab)… = ab/99: the repeating block over as many 9s as it has digits.",
      `Let x = ${shown}. Then 100x = ${ab}.${a}${b}${a}${b}…, so 99x = ${ab} and x = ${ab}/99 = ${frac(ab, 99)}.`,
      ["Writing ab/100, which is the terminating decimal 0.ab.", "Using 90 in the denominator, which is for mixed recurring decimals."],
    );
  }
  if (form === 1) {
    const a = r.int(1, 8);
    const b = r.int(1, 9);
    if (a === b) return null;
    const shown = `0.${a}${b}${b}${b}${b}…`;
    const ans: [number, number] = [10 * a + b - a, 90];
    const o = fracOpts(ans, [[10 * a + b, 90], [10 * a + b, 99], [10 * a + b - a, 99]]);
    return mk(
      `Convert ${shown} (only the digit ${b} repeats) into a fraction.`,
      o,
      3,
      false,
      "Mixed recurring decimal: (whole digit string − non-repeating part) ÷ (as many 9s as repeating digits followed by as many 0s as non-repeating digits).",
      `Let x = ${shown}. 100x = ${a}${b}.${b}${b}… and 10x = ${a}.${b}${b}…, so 90x = ${10 * a + b} − ${a} = ${10 * a + b - a} and x = ${10 * a + b - a}/90 = ${frac(ans[0], ans[1])}.`,
      ["Forgetting to subtract the non-repeating part.", "Using 99 as the denominator."],
    );
  }
  const w = r.int(1, 5);
  const ab = r.int(10, 98);
  if (ab % 11 === 0) return null;
  const a = fl(ab / 10);
  const b = ab % 10;
  const shown = `${w}.${a}${b}${a}${b}${a}${b}…`;
  const ans = mixed(99 * w + ab, 99);
  const o = textOpts(ans, [mixed(100 * w + ab, 100), mixed(90 * w + ab, 90), mixed(99 * w + ab + 99, 99)]);
  return mk(
    `Write ${shown} (with "${a}${b}" repeating) as a mixed fraction.`,
    o,
    3,
    false,
    "Separate the whole number and convert the recurring part: 0.(ab)(ab)… = ab/99.",
    `${shown} = ${w} + 0.${a}${b}${a}${b}… = ${w} + ${ab}/99 = ${ans}.`,
  );
};

const continued: Template = (r) => {
  const a = r.int(1, 4);
  const b = r.int(1, 4);
  const c = r.int(1, 4);
  const d = r.int(2, 5);
  const inner = qadd(q(c), q(1, d));
  const mid = qadd(q(b), qdiv(q(1), inner));
  const ans = qadd(q(a), qdiv(q(1), mid));
  const wrong1 = qadd(q(a), qadd(q(1, b), qadd(q(1, c), q(1, d))));
  const wrong2 = qadd(q(a), qdiv(q(1), qadd(q(b), q(1, c))));
  const wrong3 = qadd(q(a), qdiv(q(1), qadd(q(b), qdiv(q(1), q(c + d)))));
  const o = qOpts(ans, [wrong1, wrong2, wrong3]);
  return mk(
    `Simplify: ${a} + 1 ÷ (${b} + 1 ÷ (${c} + 1 ÷ ${d}))`,
    o,
    3,
    false,
    "Continued fractions are simplified from the innermost bracket outwards.",
    `Innermost: ${c} + 1/${d} = ${qstr(inner)}. Next: ${b} + 1 ÷ ${qstr(inner)} = ${qstr(mid)}. Finally ${a} + 1 ÷ ${qstr(mid)} = ${qstr(ans)}.`,
    ["Splitting 1 ÷ (b + 1/c) into 1/b + c, which is not allowed.", "Starting from the outside instead of the innermost bracket."],
  );
};

const telescoping: Template = (r) => {
  const d = r.int(1, 4);
  const a = r.int(1, 6);
  const n = r.int(5, 12);
  const L = a + (n - 1) * d;
  const ans = qmul(q(1, d), qsub(q(1, a), q(1, L + d)));
  const o = qOpts(ans, [qsub(q(1, a), q(1, L + d)), qmul(q(1, d), qsub(q(1, a), q(1, L))), q(n, a * (L + d))].filter((x) => x[0] > 0));
  const t = (x: number) => `1/(${x}×${x + d})`;
  return mk(
    `Find the sum: ${t(a)} + ${t(a + d)} + ${t(a + 2 * d)} + … + ${t(L)}`,
    o,
    4,
    false,
    "Telescoping: 1/(x(x + d)) = (1/d)(1/x − 1/(x + d)); consecutive terms cancel, leaving the first and the last.",
    `Each term ${t(a)} = (1/${d})(1/${a} − 1/${a + d}). Adding all ${n} terms, the middle parts cancel: sum = (1/${d})(1/${a} − 1/${L + d}) = ${qstr(ans)}.`,
    [d > 1 ? `Forgetting the factor 1/${d} in front.` : "Ending at 1/L instead of 1/(L + d).", "Counting the number of terms wrongly."],
  );
};

const sqrtDec: Template = (r) => {
  const a = r.int(11, 29);
  const b = r.int(11, 19);
  if (a % 10 === 0 || b % 10 === 0) return null;
  const s1 = ((a * a) / 10000).toFixed(4);
  const s2 = ((b * b) / 100).toFixed(2);
  const ans = (a + 10 * b) / 100;
  const o = numOpts(ans, [(a + b) / 10, (a + b) / 100, (10 * a + b) / 100]);
  return mk(
    `What is √${s1} + √${s2}?`,
    o,
    2,
    false,
    "√ of a decimal: the number of decimal places halves, so √0.0169 = 0.13 and √1.44 = 1.2.",
    `√${s1} = ${a / 100} (4 decimal places → 2) and √${s2} = ${b / 10} (2 → 1). Sum = ${num(ans)}.`,
    ["Misplacing the decimal point in a square root."],
  );
};

// =================================================================== Percentages

const reversePct: Template = (r) => {
  const p = r.pick([12, 15, 18, 24, 35, 45, 55, 64, 72, 85]);
  const N = r.step(100, 3000, 20);
  const v = (N * p) / 100;
  if (!isInt(v)) return null;
  const o = numOpts(N, [(v * p) / 100, (v * 100) / (100 - p), v + (v * p) / 100].map((x) => Math.round(x)));
  return mk(
    r.pick([`If ${p}% of a number is ${num(v)}, what is the number?`, `${num(v)} is ${p}% of which number?`, `A number's ${p}% equals ${num(v)}. Find the number.`]),
    o,
    1,
    true,
    "If p% of N = v, then N = v × 100 ÷ p.",
    `N × ${p}/100 = ${num(v)}, so N = ${num(v)} × 100 ÷ ${p} = ${num(N)}.`,
    ["Taking p% of v instead of dividing by p%.", "Dividing by (100 − p)% instead of p%."],
  );
};

const signed = (x: number) => (x > 0 ? `${num(x)}% increase` : x < 0 ? `${num(-x)}% decrease` : "no net change");
const successive: Template = (r) => {
  const a = r.pick([10, 20, 25, 30, 40, 50, 15]) * (r.chance(0.6) ? 1 : -1);
  const b = r.pick([10, 20, 25, 30, 40, 50, 15]) * (r.chance(0.5) ? -1 : 1);
  const net = a + b + (a * b) / 100;
  if (net === 0 || (a > 0 && b > 0 && r.chance(0.5))) return null;
  const [ctxA, ctxB] = r.pick([
    ["The price of a phone is", "and later"],
    ["A town's population is", "the next year it is"],
    ["An employee's salary is", "a year later it is"],
    ["The rent of a flat is", "and the next year it is"],
    ["The monthly sales of a shop are", "and the following month they are"],
  ]);
  const ch = (x: number) => (x > 0 ? `increased by ${x}%` : `decreased by ${-x}%`);
  const o = textOpts(signed(net), [signed(a + b), signed(-net), signed(a - b === 0 ? net / 2 : a - b), signed(net * 2)]);
  return mk(
    `${ctxA} ${ch(a)}, ${ctxB} ${ch(b)}. What is the net percentage change?`,
    o,
    2,
    true,
    "Successive changes a% and b% give a net change of a + b + ab/100 (use negative signs for decreases).",
    `Net = ${a} + (${b}) + (${a} × ${b})/100 = ${num(net)}%, i.e. ${signed(net)}. Equivalently 100 → ${num(100 + a)} → ${num(((100 + a) * (100 + b)) / 100)}.`,
    ["Simply adding the two percentages; the second change applies to the new value, not the original."],
  );
};

const consumption: Template = (r) => {
  const p = r.pick([10, 20, 30, 40, 50, 60, 75, 15]);
  const rise = r.chance(0.6);
  const item = r.pick(["petrol", "rice", "cooking oil", "milk", "electricity", "onions", "tea"]);
  const ans = rise ? pctQ(q(100 * p, 100 + p)) : pctQ(q(100 * p, 100 - p));
  const o = textOpts(ans, [`${p}%`, rise ? pctQ(q(100 * p, 100 - p)) : pctQ(q(100 * p, 100 + p)), `${num(p / 2)}%`, pctQ(q(p * p, 100))]);
  return mk(
    rise
      ? `The price of ${item} rises by ${p}%. By what percentage must a household reduce its consumption so that its expenditure on ${item} stays the same?`
      : `The price of ${item} falls by ${p}%. By what percentage can a household increase its consumption while keeping its expenditure unchanged?`,
    o,
    2,
    true,
    "Expenditure = price × quantity. If price rises by p%, cut consumption by p/(100 + p) × 100%; if it falls by p%, raise consumption by p/(100 − p) × 100%.",
    rise
      ? `Price goes 100 → ${100 + p}. To keep spending fixed, quantity must go 100 → 100 × 100/${100 + p}; the cut is ${p}/${100 + p} × 100 = ${ans}.`
      : `Price goes 100 → ${100 - p}. Quantity can go up by ${p}/${100 - p} × 100 = ${ans}.`,
    ["Answering the same p% (the base changes).", "Using 100 − p in the denominator for a price rise (that formula is for a fall)."],
  );
};

const election: Template = (r) => {
  const w = r.int(52, 70);
  const V = r.step(2000, 60000, 500);
  const margin = (V * (2 * w - 100)) / 100;
  if (!isInt(margin)) return null;
  const invalid = r.pick([0, 0, 10, 20, 25]);
  if (!invalid) {
    const o = numOpts(V, [Math.round((margin * 100) / w), Math.round((margin * 100) / (100 - w)), Math.round((margin * 100) / (w - 50))]);
    return mk(
      `In an election between two candidates, the winner received ${w}% of the votes and won by ${num(margin)} votes. How many votes were polled in all? (All votes were valid.)`,
      o,
      2,
      true,
      "In a two-candidate contest the margin is (winner% − loser%) of the valid votes.",
      `Loser got ${100 - w}%, so the margin is ${w} − ${100 - w} = ${2 * w - 100}% of the votes. Total = ${num(margin)} × 100 ÷ ${2 * w - 100} = ${num(V)}.`,
      ["Dividing the margin by the winner's percentage.", "Taking the margin as the winner's share minus 50%."],
    );
  }
  const T = (V * 100) / (100 - invalid);
  if (!isInt(T)) return null;
  const o = numOpts(T, [V, Math.round((margin * 100) / w), Math.round((T * (100 + invalid)) / 100)]);
  return mk(
    `In an election, ${invalid}% of the votes cast were invalid. Of the valid votes, the winning candidate got ${w}% and won by ${num(margin)} votes over the only other candidate. How many votes were cast?`,
    o,
    3,
    false,
    "Work in two layers: the margin is a percentage of valid votes, and valid votes are (100 − invalid)% of all votes cast.",
    `Margin = (${w} − ${100 - w})% = ${2 * w - 100}% of valid votes, so valid votes = ${num(margin)} × 100 ÷ ${2 * w - 100} = ${num(V)}. These are ${100 - invalid}% of the total, so total = ${num(V)} × 100 ÷ ${100 - invalid} = ${num(T)}.`,
    ["Stopping at the number of valid votes.", "Adding the invalid percentage to the valid votes instead of dividing."],
  );
};

const compare: Template = (r) => {
  const p = r.pick([10, 20, 25, 40, 50, 60, 75, 30]);
  const [A, B] = names(r, 2);
  const more = r.chance(0.6);
  const what = r.pick(["salary", "monthly income", "score", "height", "weight"]);
  const ans = more ? pctQ(q(100 * p, 100 + p)) : pctQ(q(100 * p, 100 - p));
  const o = textOpts(ans, [`${p}%`, more ? pctQ(q(100 * p, 100 - p)) : pctQ(q(100 * p, 100 + p)), `${num(p + p / 10)}%`]);
  return mk(
    more
      ? `${A}'s ${what} is ${p}% more than ${B}'s. By what percentage is ${B}'s ${what} less than ${A}'s?`
      : `${A}'s ${what} is ${p}% less than ${B}'s. By what percentage is ${B}'s ${what} more than ${A}'s?`,
    o,
    1,
    true,
    "Percentage comparisons depend on the base: if A is p% more than B, B is p/(100 + p) × 100% less than A.",
    more
      ? `Take ${B} = 100, so ${A} = ${100 + p}. ${B} is ${p} less than ${A}, and ${p}/${100 + p} × 100 = ${ans}.`
      : `Take ${B} = 100, so ${A} = ${100 - p}. ${B} is ${p} more than ${A}, and ${p}/${100 - p} × 100 = ${ans}.`,
    ["Answering the same percentage; the comparison base has changed."],
  );
};

const passMarks: Template = (r) => {
  const p = r.pick([30, 33, 35, 36, 40, 45]);
  const M = r.step(200, 1200, 50);
  const pass = (M * p) / 100;
  if (!isInt(pass)) return null;
  const f = r.int(5, 40);
  const got = pass - f;
  const o = numOpts(M, [Math.round((got * 100) / p), Math.round(((got - f) * 100) / p), Math.round(((got + f) * 100) / (100 - p))]);
  const n = r.pick([...MALE, ...FEMALE]);
  return mk(
    `To pass an exam a student needs ${p}% of the maximum marks. ${n} scored ${got} marks and failed by ${f} marks. What are the maximum marks?`,
    o,
    2,
    false,
    "Pass mark = marks obtained + shortfall; this equals p% of the maximum.",
    `Pass mark = ${got} + ${f} = ${pass}. This is ${p}% of the maximum, so maximum = ${pass} × 100 ÷ ${p} = ${M}.`,
    ["Using the marks obtained as the pass mark.", "Subtracting the shortfall instead of adding it."],
  );
};

const twoYears: Template = (r) => {
  const a = r.pick([5, 10, 20, 15, 4, 8]);
  const b = r.pick([5, 10, 20, 15, 4, 8, -5, -10]);
  const P = r.step(10000, 90000, 2000);
  const A = (P * (100 + a) * (100 + b)) / 10000;
  if (!isInt(A)) return null;
  const ctx = r.pick(["The population of a town is", "The number of members of a club is", "A town's registered voters number"]);
  const ch = (x: number) => (x > 0 ? `increases by ${x}%` : `decreases by ${-x}%`);
  const o = numOpts(A, [(P * (100 + a + b)) / 100, (P * (100 + a) * (100 + a)) / 10000, A - P]);
  return mk(
    `${ctx} ${num(P)}. It ${ch(a)} in the first year and ${ch(b)} in the second year. What is it after two years?`,
    o,
    3,
    false,
    "Successive percentage changes multiply: P × (1 + a/100) × (1 + b/100).",
    `After year 1: ${num(P)} × ${100 + a}/100 = ${num((P * (100 + a)) / 100)}. After year 2: × ${100 + b}/100 = ${num(A)}.`,
    ["Adding the two rates to get a single change.", "Reporting only the change instead of the final figure."],
  );
};

const mixWater: Template = (r) => {
  const w1 = r.pick([10, 20, 25, 30]);
  const w2 = r.pick([20, 25, 30, 40, 50, 60]);
  if (w2 <= w1) return null;
  const T = r.step(20, 200, 10);
  const milk = (T * (100 - w1)) / 100;
  const newT = (milk * 100) / (100 - w2);
  const add = newT - T;
  if (!isInt(milk) || !isInt(add) || add <= 0) return null;
  const liquid = r.pick([["milk", "water"], ["juice", "water"], ["alcohol", "water"]]);
  const o = numOpts(add, [(T * (w2 - w1)) / 100, newT, (newT * w2) / 100]);
  return mk(
    `A ${T}-litre mixture of ${liquid[0]} and ${liquid[1]} contains ${w1}% ${liquid[1]}. How many litres of ${liquid[1]} must be added so that ${liquid[1]} becomes ${w2}% of the mixture?`,
    o,
    3,
    false,
    "When only one component is added, the other component's quantity stays fixed; use it to find the new total.",
    `${cap1(liquid[0])} = ${100 - w1}% of ${T} = ${num(milk)} L and stays unchanged. In the new mixture it is ${100 - w2}%, so the new total = ${num(milk)} × 100 ÷ ${100 - w2} = ${num(newT)} L. ${cap1(liquid[1])} to add = ${num(newT)} − ${T} = ${num(add)} L.`,
    ["Taking the percentage-point difference of the old volume.", "Answering with the new total volume."],
  );
};
const cap1 = (s: string) => s.charAt(0).toUpperCase() + s.slice(1);

const vennPct: Template = (r) => {
  const T = r.step(400, 5000, 100);
  const x = r.int(35, 70);
  const y = r.int(25, 60);
  const z = r.int(10, Math.min(x, y) - 5);
  const nonePct = 100 - x - y + z;
  if (nonePct <= 2 || nonePct >= 40) return null;
  const N = (T * nonePct) / 100;
  if (!isInt(N)) return null;
  const [l1, l2] = r.pick([["English", "Hindi"], ["tea", "coffee"], ["cricket", "football"], ["Java", "Python"]]);
  const verb = l1 === "English" ? "speak" : l1 === "tea" ? "drink" : l1 === "cricket" ? "play" : "know";
  const o = numOpts(T, [Math.round((N * 100) / (x + y - z)), Math.round((N * 100) / (100 - z)), Math.round((N * 100) / Math.max(1, 100 - x))]);
  return mk(
    `In a group, ${x}% of the people ${verb} ${l1}, ${y}% ${verb} ${l2} and ${z}% ${verb} both. If ${num(N)} people ${verb} neither, how many people are in the group?`,
    o,
    4,
    false,
    "Percentage Venn problems: % in at least one = a + b − both; % in neither = 100 − that.",
    `At least one: ${x} + ${y} − ${z} = ${x + y - z}%. Neither: 100 − ${x + y - z} = ${nonePct}%. So ${nonePct}% = ${num(N)}, total = ${num(N)} × 100 ÷ ${nonePct} = ${num(T)}.`,
    ["Forgetting to subtract the 'both' group, which is counted twice.", "Treating the 'at least one' percentage as the 'neither' percentage."],
  );
};

const incomeSpend: Template = (r) => {
  const a = r.pick([20, 25, 30, 40]);
  const b = r.pick([10, 20, 25, 50]);
  const c = r.pick([10, 20, 25]);
  const I = r.step(10000, 120000, 1000);
  const s1 = (I * (100 - a)) / 100;
  const s2 = (s1 * (100 - b)) / 100;
  const Sv = (s2 * (100 - c)) / 100;
  if (![s1, s2, Sv].every(isInt)) return null;
  const n = r.pick([...MALE, ...FEMALE]);
  const o = numOpts(I, [Math.round((Sv * 100) / (100 - a - b - c)), Math.round((Sv * 100) / (100 - c)), Math.round(Sv + (I * (a + b + c)) / 100)].filter((x) => x > 0));
  return mk(
    `${n} spends ${a}% of the monthly income on rent, ${b}% of the remainder on food and ${c}% of what is then left on travel, and saves the rest, which is ${inr(Sv)}. What is the monthly income?`,
    o,
    3,
    true,
    "When each percentage is of the remainder, multiply the remaining fractions: savings = I × (1 − a)(1 − b)(1 − c).",
    `Savings = I × ${100 - a}/100 × ${100 - b}/100 × ${100 - c}/100. So I = ${inr(Sv)} ÷ (${(100 - a) / 100} × ${(100 - b) / 100} × ${(100 - c) / 100}) = ${inr(I)}. Check: after rent ${inr(s1)}, after food ${inr(s2)}, after travel ${inr(Sv)}.`,
    ["Taking every percentage of the full income (subtracting a + b + c from 100)."],
  );
};

const pctChange: Template = (r) => {
  const X = r.step(200, 5000, 50);
  const p = r.pick([10, 12.5, 15, 20, 25, 30, 40, 60, 75, 80]);
  const Y = (X * (100 + p)) / 100;
  if (!isInt(Y)) return null;
  const back = r.chance(0.5);
  const what = r.pick(["fare", "fee", "price", "membership charge"]);
  if (!back) {
    const o = textOpts(`${num(p)}%`, [pctQ(q(100 * (Y - X), Y)), `${num(Y - X)}%`.length < 8 ? `${num((Y - X) / 10)}%` : `${num(p / 2)}%`, `${num(p + 5)}%`]);
    return mk(
      `A ${what} goes up from ${inr(X)} to ${inr(Y)}. What is the percentage increase?`,
      o,
      1,
      false,
      "Percentage change = (new − old) ÷ old × 100; the base is always the original value.",
      `Increase = ${inr(Y - X)}. ${num(Y - X)} ÷ ${num(X)} × 100 = ${num(p)}%.`,
      ["Dividing by the new value instead of the old one."],
    );
  }
  const ans = pctQ(q(100 * (Y - X), Y));
  const o = textOpts(ans, [`${num(p)}%`, pctQ(q(100 * (Y - X), X + Y)), `${num(p + 5)}%`]);
  return mk(
    `A ${what} that had gone up from ${inr(X)} to ${inr(Y)} is brought back down to ${inr(X)}. By what percentage was it reduced?`,
    o,
    1,
    false,
    "A decrease is measured on the value before the decrease, so undoing a p% rise needs a smaller percentage cut.",
    `The cut is ${inr(Y - X)} on a base of ${inr(Y)}: ${num(Y - X)}/${num(Y)} × 100 = ${ans}.`,
    ["Assuming the cut must equal the earlier rise."],
  );
};

// =================================================================== Profit, Loss and Discount

const plBasic: Template = (r) => {
  const CP = r.step(200, 5000, 20);
  const k = r.pick([5, 8, 10, 12, 15, 20, 25, 30, 35, 40]) * (r.chance(0.7) ? 1 : -1);
  const SP = (CP * (100 + k)) / 100;
  if (!isInt(SP)) return null;
  const word = k > 0 ? "profit" : "loss";
  const item = r.pick(["a bicycle", "a watch", "a table", "a phone cover", "a set of books", "a mixer"]);
  const o = textOpts(`${num(Math.abs(k))}% ${word}`, [
    `${num((Math.abs(SP - CP) / SP) * 100)}% ${word}`,
    `${num(Math.abs(k))}% ${word === "profit" ? "loss" : "profit"}`,
    `${num(Math.abs(k) + 5)}% ${word}`,
  ]);
  return mk(
    `A trader buys ${item} for ${inr(CP)} and sells it for ${inr(SP)}. What is the profit or loss percentage?`,
    o,
    1,
    true,
    "Profit% or loss% is always calculated on the cost price: (SP − CP)/CP × 100.",
    `${word === "profit" ? "Profit" : "Loss"} = ${inr(Math.abs(SP - CP))}. ${num(Math.abs(SP - CP))}/${num(CP)} × 100 = ${num(Math.abs(k))}% ${word}.`,
    ["Dividing by the selling price instead of the cost price."],
  );
};

const markupDiscount: Template = (r) => {
  const m = r.pick([20, 25, 30, 40, 50, 60]);
  const d = r.pick([10, 15, 20, 25, 30]);
  const net = ((100 + m) * (100 - d)) / 100 - 100;
  if (net === 0) return null;
  const pl = (x: number) => (x > 0 ? `${num(x)}% profit` : `${num(-x)}% loss`);
  const o = textOpts(pl(net), [pl(m - d), pl(-net), pl(net + 5)]);
  return mk(
    r.pick([
      `A shopkeeper marks his goods ${m}% above cost price and then allows a discount of ${d}% on the marked price. What is his profit or loss percentage?`,
      `An item is marked up by ${m}% over its cost and sold at a ${d}% discount. Find the overall profit or loss percentage.`,
    ]),
    o,
    2,
    true,
    "Marked price = CP × (1 + m%); selling price = MP × (1 − d%). Net = (1 + m)(1 − d) − 1, not m − d.",
    `Let CP = 100. MP = ${100 + m}. Discount of ${d}% leaves ${num(((100 + m) * (100 - d)) / 100)}. So the result is ${pl(net)}.`,
    ["Subtracting the discount from the markup percentage directly; the discount is on the marked price, not on the cost."],
  );
};

const successiveDiscount: Template = (r) => {
  const d1 = r.pick([10, 15, 20, 25, 30, 40]);
  const d2 = r.pick([5, 10, 15, 20, 25]);
  const eq = d1 + d2 - (d1 * d2) / 100;
  const withPrice = r.chance(0.5);
  if (withPrice) {
    const LP = r.step(400, 20000, 200);
    const SP = (LP * (100 - d1) * (100 - d2)) / 10000;
    if (!isInt(SP)) return null;
    const o = numOpts(SP, [(LP * (100 - d1 - d2)) / 100, (LP * (100 - d1)) / 100, LP - (LP * d1 * d2) / 10000]);
    return mk(
      `An article listed at ${inr(LP)} is sold after two successive discounts of ${d1}% and ${d2}%. What is the selling price?`,
      o,
      2,
      true,
      "Successive discounts multiply: SP = LP × (1 − d1/100)(1 − d2/100).",
      `After ${d1}%: ${inr(LP)} × ${100 - d1}/100 = ${inr((LP * (100 - d1)) / 100)}. After ${d2}% on that: × ${100 - d2}/100 = ${inr(SP)}.`,
      ["Adding the two discounts and applying one combined discount."],
    );
  }
  const o = textOpts(`${num(eq)}%`, [`${d1 + d2}%`, `${num((d1 * d2) / 10)}%`, `${num(eq + (d1 * d2) / 200)}%`]);
  return mk(
    `Two successive discounts of ${d1}% and ${d2}% are equivalent to a single discount of how much?`,
    o,
    2,
    true,
    "Single equivalent discount of d1% then d2% = d1 + d2 − d1·d2/100.",
    `${d1} + ${d2} − (${d1} × ${d2})/100 = ${num(eq)}%. Check with 100: 100 → ${100 - d1} → ${num(((100 - d1) * (100 - d2)) / 100)}.`,
    ["Adding the discounts: the second discount is on the reduced price."],
  );
};

const sameSP: Template = (r) => {
  const x = r.pick([5, 10, 12, 15, 20, 25, 30]);
  const askAmount = r.chance(0.35);
  if (!askAmount) {
    const o = textOpts(`${num((x * x) / 100)}% loss`, ["no profit, no loss", `${num((x * x) / 100)}% profit`, `${num((2 * x) / 10)}% loss`]);
    return mk(
      `A dealer sells two machines at the same selling price. On one he gains ${x}% and on the other he loses ${x}%. What is his overall gain or loss percentage?`,
      o,
      3,
      true,
      "Same SP with x% gain on one and x% loss on the other always gives an overall loss of x²/100 %.",
      `The loss-making item cost more (its CP = SP ÷ ${(100 - x) / 100}) than the profitable one (CP = SP ÷ ${(100 + x) / 100}), so the loss outweighs the gain. Overall loss% = x²/100 = ${x * x}/100 = ${num((x * x) / 100)}%.`,
      ["Assuming the gain and loss cancel out because the percentages are equal."],
    );
  }
  const base = ((100 + x) * (100 - x)) / gcd((100 + x) * (100 - x), 100);
  const SPv = base * r.int(1, 3);
  const c1 = (SPv * 100) / (100 + x);
  const c2 = (SPv * 100) / (100 - x);
  if (!isInt(c1) || !isInt(c2) || SPv > 200000) return null;
  const loss = c1 + c2 - 2 * SPv;
  const o = numOpts(loss, [(2 * SPv * x * x) / 10000, (SPv * x) / 100, c2 - SPv]);
  return mk(
    `Two scooters were sold for ${inr(SPv)} each, one at a gain of ${x}% and the other at a loss of ${x}%. What is the overall loss in rupees?`,
    o,
    4,
    false,
    "Find each cost price from its selling price: CP = SP × 100/(100 ± x); total loss = total CP − total SP.",
    `CP1 = ${num(SPv)} × 100/${100 + x} = ${num(c1)}; CP2 = ${num(SPv)} × 100/${100 - x} = ${num(c2)}. Total CP = ${num(c1 + c2)}, total SP = ${num(2 * SPv)}, loss = ${inr(loss)}.`,
    ["Applying x²/100 % to the total selling price instead of the total cost price."],
  );
};

const falseWeight: Template = (r) => {
  const w = r.pick([800, 840, 850, 875, 900, 920, 950, 960]);
  const p = r.pick([0, 0, 10, 20]);
  const ans = q(100 * (1000 * (100 + p) - 100 * w), 100 * w);
  const o = textOpts(pctQ(ans), [`${(1000 - w) / 10 + p}%`, pctQ(q(100 * (1000 - w), 1000)), pctQ(q(100 * (1000 - w) + p * w, w + 1000))]);
  return mk(
    p === 0
      ? `A shopkeeper claims to sell rice at cost price but uses a weight of ${w} g instead of 1 kg. What is his gain percentage?`
      : `A dishonest trader marks up his goods by ${p}% over cost and also uses a ${w} g weight in place of 1 kg. What is his overall gain percentage?`,
    o,
    p === 0 ? 3 : 4,
    p === 0,
    "False weight: gain% = (true weight − false weight)/false weight × 100; combine with a markup by multiplying (1 + p)(1000/w).",
    p === 0
      ? `He gives ${w} g but charges for 1000 g. Gain = ${1000 - w} on ${w}: ${1000 - w}/${w} × 100 = ${pctQ(ans)}.`
      : `For ${w} g worth CP ${w}, he charges ${1000} × ${(100 + p) / 100} = ${10 * (100 + p)}. Gain = ${10 * (100 + p) - w} on ${w}, i.e. ${pctQ(ans)}.`,
    ["Dividing the shortfall by 1000 g (the claimed weight) instead of the weight actually given.", "Adding the markup percentage and the weight percentage."],
  );
};

const lossToGain: Template = (r) => {
  const CP = r.step(200, 8000, 40);
  const l = r.pick([5, 10, 12, 15, 20, 25]);
  const g = r.pick([5, 10, 12, 15, 20, 25, 30]);
  const X = (CP * (100 - l)) / 100;
  const ans = (CP * (100 + g)) / 100;
  if (!isInt(X) || !isInt(ans)) return null;
  const o = numOpts(ans, [(X * (100 + g + l)) / 100, (X * (100 + g)) / 100, (CP * (100 + g - l)) / 100].map((v) => Math.round(v)));
  return mk(
    r.pick([
      `By selling a fan for ${inr(X)}, a shopkeeper loses ${l}%. At what price should he sell it to gain ${g}%?`,
      `A lamp sold for ${inr(X)} results in a loss of ${l}%. What selling price would give a profit of ${g}%?`,
    ]),
    o,
    2,
    true,
    "Recover the cost price first: CP = SP × 100/(100 − loss%); then SP for gain g% = CP × (100 + g)/100.",
    `CP = ${num(X)} × 100/${100 - l} = ${inr(CP)}. Required SP = ${num(CP)} × ${100 + g}/100 = ${inr(ans)}.`,
    ["Adding the loss% and gain% and applying it to the old selling price."],
  );
};

const articleRatio: Template = (r) => {
  const a = r.int(10, 30);
  const b = r.int(8, 35);
  if (a === b || Math.abs(a - b) > 10) return null;
  const profit = a > b;
  const ans = profit ? pctQ(q(100 * (a - b), b)) : pctQ(q(100 * (b - a), b));
  const word = profit ? "profit" : "loss";
  const o = textOpts(`${ans} ${word}`, [`${profit ? pctQ(q(100 * (a - b), a)) : pctQ(q(100 * (b - a), a))} ${word}`, `${ans} ${profit ? "loss" : "profit"}`, `${Math.abs(a - b)}% ${word}`]);
  return mk(
    `The cost price of ${a} articles is equal to the selling price of ${b} articles. What is the profit or loss percentage?`,
    o,
    2,
    false,
    "If CP of a articles = SP of b articles, then profit% = (a − b)/b × 100 (a loss if b > a); the base is the b articles sold.",
    `Let each article cost ₹1. Then ${b} articles sell for ₹${a}, so SP per article = ${a}/${b}. ${profit ? "Profit" : "Loss"} = |${a} − ${b}|/${b} × 100 = ${ans}.`,
    ["Dividing by a instead of b.", "Treating the difference in counts as the percentage."],
  );
};

const cpEqProfit: Template = (r) => {
  const c = r.pick([10, 20, 25, 30, 40, 50, 60, 70, 80, 90]);
  const SPv = c + (c * c) / 100;
  if (!isInt(SPv)) return null;
  const o = numOpts(c, [Math.round(SPv / 2), Math.round(SPv - 10), Math.round((SPv * 100) / (100 + c / 2))]);
  return mk(
    `A man sells an article for ${inr(SPv)} and makes a profit percentage that is numerically equal to the cost price in rupees. What is the cost price?`,
    o,
    4,
    false,
    "Set up the equation: SP = CP + CP × (CP/100), and solve (or test the options).",
    `If CP = x, profit% = x, so SP = x + x²/100. x + x²/100 = ${SPv} gives x = ${c}: ${c} + ${c * c}/100 = ${num(SPv)}.`,
  );
};

const markTarget: Template = (r) => {
  const CP = r.step(200, 6000, 40);
  const g = r.pick([10, 20, 25, 30, 35, 50]);
  const d = r.pick([10, 20, 25, 40]);
  const MP = (CP * (100 + g)) / (100 - d);
  if (!isInt(MP)) return null;
  const o = numOpts(MP, [(CP * (100 + g + d)) / 100, (CP * (100 + g) * (100 + d)) / 10000, (CP * (100 + g)) / 100].map(Math.round));
  return mk(
    `An article costs ${inr(CP)}. The shopkeeper wants a profit of ${g}% even after giving a discount of ${d}%. What should the marked price be?`,
    o,
    3,
    false,
    "Required SP = CP × (100 + g)/100, and SP = MP × (100 − d)/100, so MP = SP × 100/(100 − d).",
    `Required SP = ${num(CP)} × ${100 + g}/100 = ${inr((CP * (100 + g)) / 100)}. This is ${100 - d}% of MP, so MP = ${num((CP * (100 + g)) / 100)} × 100/${100 - d} = ${inr(MP)}.`,
    ["Adding the discount to the profit percentage (marking up by g + d %).", "Multiplying by (1 + d) instead of dividing by (1 − d)."],
  );
};

const buyFree: Template = (r) => {
  const a = r.int(2, 5);
  const b = r.int(1, 2);
  const c = r.pick([0, 0, 10, 20]);
  const ans = qsub(q(1), qmul(q(a, a + b), q(100 - c, 100)));
  const ansP = qmul(ans, q(100));
  const o = textOpts(pctQ(ansP), [pctQ(q(100 * b, a)), pctQ(qadd(q(100 * b, a + b), q(c))), pctQ(qmul(qsub(q(1), qmul(q(a, a + b), q(100 - c, 100))), q(110)))]);
  return mk(
    c
      ? `A store offers "buy ${a}, get ${b} free" and then a further ${c}% off the bill. What is the effective discount on the items taken home?`
      : `A store offers "buy ${a}, get ${b} free". What is the effective percentage discount on the items taken home?`,
    o,
    3,
    false,
    "Buy a get b free means paying for a out of (a + b) items: discount = b/(a + b). Further discounts multiply on what is paid.",
    `You take ${a + b} items and pay for ${a}: you pay ${a}/${a + b} of the list value.${c ? ` A further ${c}% off leaves ${a}/${a + b} × ${(100 - c) / 100} = ${frac(a * (100 - c), (a + b) * 100)}.` : ""} Effective discount = 1 − that = ${pctQ(ansP)}.`,
    ["Dividing the free items by the paid items (b/a) instead of by all items taken.", "Adding the extra discount to the free-item discount."],
  );
};

const discountMP: Template = (r) => {
  const MP = r.step(500, 20000, 100);
  const d = r.pick([5, 8, 10, 12, 15, 20, 25, 30, 35, 40]);
  const SPv = (MP * (100 - d)) / 100;
  if (!isInt(SPv)) return null;
  const o = textOpts(`${d}%`, [pctQ(q(100 * (MP - SPv), SPv)), `${d + 5}%`, pctQ(q(100 * SPv, MP)).length < 12 ? `${100 - d}%` : `${d - 2}%`]);
  return mk(
    r.pick([`A jacket marked at ${inr(MP)} is sold for ${inr(SPv)}. What is the rate of discount?`, `A sofa with a tag price of ${inr(MP)} is sold for ${inr(SPv)}. Find the discount percentage.`]),
    o,
    1,
    true,
    "Discount% is always on the marked (list) price: (MP − SP)/MP × 100.",
    `Discount = ${inr(MP - SPv)}. ${num(MP - SPv)}/${num(MP)} × 100 = ${d}%.`,
    ["Dividing by the selling price instead of the marked price."],
  );
};

// =================================================================== Interest

const siBasic: Template = (r) => {
  const P = r.step(2000, 50000, 500);
  const R = r.int(4, 15);
  const T = r.int(2, 8);
  const SI = (P * R * T) / 100;
  if (!isInt(SI)) return null;
  const askAmt = r.chance(0.4);
  const CI = Math.round(P * ((1 + R / 100) ** T - 1));
  const o = askAmt ? numOpts(P + SI, [SI, P + CI, P + (P * R) / 100]) : numOpts(SI, [P + SI, CI, (P * R) / 100]);
  return mk(
    askAmt
      ? `What amount will ${inr(P)} become in ${T} years at ${R}% per annum simple interest?`
      : `Find the simple interest on ${inr(P)} at ${R}% per annum for ${T} years.`,
    o,
    1,
    true,
    "Simple interest SI = P × R × T / 100; amount = P + SI.",
    `SI = ${num(P)} × ${R} × ${T} / 100 = ${inr(SI)}.${askAmt ? ` Amount = ${num(P)} + ${num(SI)} = ${inr(P + SI)}.` : ""}`,
    ["Confusing interest with amount.", "Compounding when the question says simple interest."],
  );
};

const principalSI: Template = (r) => {
  const P = r.step(1000, 40000, 500);
  const R = r.pick([4, 5, 6, 8, 10, 12, 12.5]);
  const T = r.int(2, 6);
  const SI = (P * R * T) / 100;
  if (!isInt(SI)) return null;
  const o = numOpts(P, [(SI * R * T) / 100, (SI * 100) / R, (SI * 100) / T].map(Math.round));
  return mk(
    `A sum of money earns ${inr(SI)} as simple interest in ${T} years at ${num(R)}% per annum. What is the sum?`,
    o,
    1,
    false,
    "Rearrange SI = PRT/100 to P = 100 × SI / (R × T).",
    `P = 100 × ${num(SI)} / (${num(R)} × ${T}) = ${inr(P)}.`,
    ["Dividing by R or T only, not by their product."],
  );
};

const ciAmount: Template = (r) => {
  const R = r.pick([5, 10, 20, 4, 8, 12, 15, 25]);
  const n = r.pick([2, 2, 3]);
  const P = r.step(1000, 100000, 1000);
  const A = (P * (100 + R) ** n) / 100 ** n;
  if (!isInt(A)) return null;
  const SI = (P * R * n) / 100;
  const askCI = r.chance(0.6);
  const o = askCI ? numOpts(A - P, [SI, A, (P * R * R * n) / 10000]) : numOpts(A, [P + SI, A - P, (P * (100 + R * n + R)) / 100]);
  return mk(
    askCI
      ? `What is the compound interest on ${inr(P)} for ${n} years at ${R}% per annum, compounded annually?`
      : `${inr(P)} is invested at ${R}% per annum compound interest (compounded annually). What is the amount after ${n} years?`,
    o,
    2,
    true,
    "Compound amount A = P(1 + R/100)^n; compound interest = A − P.",
    `A = ${num(P)} × (${(100 + R) / 100})^${n} = ${inr(A)}. ${askCI ? `CI = ${num(A)} − ${num(P)} = ${inr(A - P)}. Simple interest would be only ${inr(SI)}.` : ""}`,
    ["Using simple interest (P × R × n / 100).", "Reporting the amount when the interest is asked, or the other way round."],
  );
};

const ciSiDiff: Template = (r) => {
  const R = r.pick([4, 5, 6, 8, 10, 12, 15, 20]);
  const n = r.pick([2, 2, 3]);
  const P = r.step(1000, 80000, 500);
  if (P === 10000 && R === 10 && n === 2) return null;
  const diff = n === 2 ? (P * R * R) / 10000 : (P * R * R * (300 + R)) / 1000000;
  if (!isInt(diff)) return null;
  const o = numOpts(diff, [(P * R) / 100, n === 3 ? (P * R * R * 3) / 10000 : (P * R * R) / 5000, n === 3 ? (P * R * R) / 10000 : (P * R * R * (200 + R)) / 1000000].map((x) => Math.round(x)));
  return mk(
    `What is the difference between compound interest and simple interest on ${inr(P)} at ${R}% per annum for ${n} years?`,
    o,
    2,
    true,
    "CI − SI for 2 years = P(R/100)²; for 3 years = P(R/100)²(3 + R/100).",
    n === 2
      ? `For 2 years the only difference is interest on the first year's interest: ${num(P)} × (${R}/100)² = ${inr(diff)}.`
      : `For 3 years: P(R/100)²(3 + R/100) = ${num(P)} × ${(R / 100) ** 2} × ${3 + R / 100} = ${inr(diff)}.`,
    ["Using the 2-year formula for 3 years.", "Giving one year's simple interest as the difference."],
  );
};

const siMultiple: Template = (r) => {
  const k = r.pick([2, 3, 4, 5]);
  const askRate = r.chance(0.5);
  if (askRate) {
    const T = r.pick([4, 5, 8, 10, 12, 15, 16, 20, 25]);
    if (k === 2 && T === 5) return null;
    const R = q(100 * (k - 1), T);
    const o = textOpts(pctQ(R), [pctQ(q(100 * k, T)), pctQ(q(100, T)), pctQ(q(100 * (k - 1), T * k))]);
    return mk(
      `At simple interest, a sum becomes ${k} times itself in ${T} years. What is the rate of interest per annum?`,
      o,
      2,
      true,
      "If a sum becomes k times at SI, the interest is (k − 1)P, so R = (k − 1) × 100 / T.",
      `Interest = ${k}P − P = ${k - 1}P = P × R × ${T}/100, so R = ${k - 1} × 100/${T} = ${pctQ(R)}.`,
      ["Using k instead of (k − 1): the interest is only the growth over the principal."],
    );
  }
  const R = r.pick([4, 5, 8, 10, 12.5, 20, 25]);
  const T = q(100 * (k - 1), R * 2);
  const Tq = q(T[0], T[1] / 2);
  const o = textOpts(`${qstr(Tq)} years`, [`${qstr(q(100 * k, R))} years`, `${qstr(q(100, R))} years`, `${qstr(qadd(Tq, q(100, R)))} years`]);
  return mk(
    `In how many years will a sum become ${k} times itself at ${num(R)}% per annum simple interest?`,
    o,
    2,
    false,
    "Becoming k times at SI means interest = (k − 1)P, so T = (k − 1) × 100 / R.",
    `T = (${k} − 1) × 100 / ${num(R)} = ${qstr(Tq)} years.`,
    ["Using k instead of (k − 1)."],
  );
};

const halfYearly: Template = (r) => {
  const R = r.pick([8, 10, 12, 20, 16]);
  const t = r.pick([1, 1, 1.5]);
  const n = t * 2;
  const P = r.step(2000, 64000, 1000);
  const A = (P * (200 + R) ** n) / 200 ** n;
  if (!isInt(A)) return null;
  const annual = t === 1 ? (P * R) / 100 : P * ((1 + R / 100) * (1 + R / 200)) - P;
  const o = numOpts(A - P, [Math.round(annual), (P * R * t) / 100, Math.round((P * (100 + R) ** n) / 100 ** n - P)]);
  return mk(
    `Find the compound interest on ${inr(P)} at ${R}% per annum for ${t === 1 ? "1 year" : "1½ years"}, compounded half-yearly.`,
    o,
    3,
    false,
    "Half-yearly compounding: rate per period = R/2 and number of periods = 2 × years.",
    `Rate per half-year = ${R / 2}%, periods = ${n}. A = ${num(P)} × (${(200 + R) / 200})^${n} = ${inr(A)}. CI = ${inr(A - P)}.`,
    ["Compounding annually instead of half-yearly.", "Halving the time instead of doubling the number of periods."],
  );
};

const rateFromAmounts: Template = (r) => {
  const R = r.pick([4, 5, 8, 10, 12, 15, 20, 25]);
  const P = r.step(1000, 50000, 500);
  const A2 = (P * (100 + R) ** 2) / 10000;
  const A3 = (P * (100 + R) ** 3) / 1000000;
  if (!isInt(A2) || !isInt(A3)) return null;
  const askP = r.chance(0.35);
  if (!askP) {
    const o = textOpts(`${R}%`, [pctQ(q(100 * (A3 - A2), A3)), `${num(R / 2)}%`, `${R + 5}%`]);
    return mk(
      `A sum invested at compound interest amounts to ${inr(A2)} after 2 years and ${inr(A3)} after 3 years. What is the annual rate of interest?`,
      o,
      3,
      false,
      "Consecutive-year amounts at CI differ by one year's interest on the earlier amount: R = (A3 − A2)/A2 × 100.",
      `Interest in year 3 = ${num(A3)} − ${num(A2)} = ${num(A3 - A2)}, earned on ${num(A2)}. R = ${num(A3 - A2)}/${num(A2)} × 100 = ${R}%.`,
      ["Dividing the difference by the later amount."],
    );
  }
  const o = numOpts(P, [A2 - (A3 - A2) * 2, A2 - (A3 - A2), Math.round(A3 / (1 + (3 * R) / 100))]);
  return mk(
    `A sum of money at compound interest becomes ${inr(A2)} in 2 years and ${inr(A3)} in 3 years. What is the sum?`,
    o,
    4,
    false,
    "Find R from consecutive amounts, then discount back: P = A2 / (1 + R/100)².",
    `R = (${num(A3)} − ${num(A2)})/${num(A2)} × 100 = ${R}%. P = ${num(A2)} ÷ (${(100 + R) / 100})² = ${inr(P)}.`,
    ["Subtracting the yearly interest twice, as if it were simple interest."],
  );
};

const pFromA2A4: Template = (r) => {
  const R = r.pick([10, 20, 5]);
  const P = r.step(10000, 160000, 10000);
  const X = (P * (100 + R) ** 2) / 10000;
  const Y = (P * (100 + R) ** 4) / 100000000;
  if (!isInt(X) || !isInt(Y)) return null;
  const o = numOpts(P, [2 * X - Y, X - (Y - X), Math.round(X / (1 + (2 * R) / 100))].filter((x) => x > 0));
  return mk(
    `A sum of money placed at compound interest amounts to ${inr(X)} in 2 years and to ${inr(Y)} in 4 years. Find the sum.`,
    o,
    4,
    false,
    "At CI, amounts after 0, 2 and 4 years form a geometric progression, so P × A4 = A2², i.e. P = A2²/A4.",
    `P, ${num(X)}, ${num(Y)} are in GP with common ratio (1 + R)². So P = ${num(X)}² / ${num(Y)} = ${inr(P)} (rate ${R}%).`,
    ["Treating the growth as simple interest (equal increments)."],
  );
};

const splitSum: Template = (r) => {
  const r1 = r.pick([4, 5, 6, 8, 10]);
  const r2 = r.pick([6, 8, 10, 12, 15]);
  if (r2 <= r1) return null;
  const T = r.step(5000, 60000, 1000);
  const x = r.step(1000, T - 1000, 500);
  const I = (x * r1 + (T - x) * r2) / 100;
  if (!isInt(I)) return null;
  const o = numOpts(x, [T - x, Math.round((I * 100) / r1), Math.round(T / 2)]);
  return mk(
    `${inr(T)} is lent in two parts, one at ${r1}% and the other at ${r2}% simple interest per annum. The total interest after one year is ${inr(I)}. How much was lent at ${r1}%?`,
    o,
    3,
    false,
    "Use one variable (or alligation on the rates): x × r1 + (T − x) × r2 = 100 × interest.",
    `Let x be lent at ${r1}%. ${r1}x + ${r2}(${num(T)} − x) = ${num(I * 100)}, so ${r2 - r1}x = ${num(T * r2 - I * 100)} and x = ${inr(x)}. The rest, ${inr(T - x)}, is at ${r2}%.`,
    ["Swapping the two parts (giving the amount at the other rate)."],
  );
};

const varRates: Template = (r) => {
  const rs = [r.pick([5, 10, 20]), r.pick([10, 20, 25]), r.pick([5, 10, 20])];
  const P = r.step(2000, 50000, 1000);
  const A = (P * (100 + rs[0]) * (100 + rs[1]) * (100 + rs[2])) / 1000000;
  if (!isInt(A)) return null;
  const o = numOpts(A, [(P * (100 + rs[0] + rs[1] + rs[2])) / 100, A - P, Math.round(P * (1 + (rs[0] + rs[1] + rs[2]) / 300) ** 3)]);
  return mk(
    `A sum of ${inr(P)} is invested at compound interest at ${rs[0]}% for the first year, ${rs[1]}% for the second year and ${rs[2]}% for the third year. What is the amount after 3 years?`,
    o,
    3,
    false,
    "With a different rate each year, multiply the growth factors: A = P(1 + r1)(1 + r2)(1 + r3).",
    `${num(P)} × ${(100 + rs[0]) / 100} × ${(100 + rs[1]) / 100} × ${(100 + rs[2]) / 100} = ${inr(A)}.`,
    ["Adding the three rates as if it were simple interest."],
  );
};

// =================================================================== Ratio, Proportion and Ages

const divideRatio: Template = (r) => {
  const [a, b, c] = [r.int(1, 9), r.int(1, 9), r.int(1, 9)];
  if (gcdAll([a, b, c]) !== 1 || a === b || b === c) return null;
  const k = r.step(50, 5000, 50);
  const N = k * (a + b + c);
  const [x, y, z] = names(r, 3);
  const o = numOpts(b * k, [Math.round((N * b) / (a + b)), a * k, c * k, k]);
  return mk(
    r.pick([
      `${inr(N)} is divided among ${x}, ${y} and ${z} in the ratio ${a} : ${b} : ${c}. What is ${y}'s share?`,
      `A prize of ${inr(N)} is shared by ${x}, ${y} and ${z} in the ratio ${a} : ${b} : ${c}. How much does ${y} get?`,
    ]),
    o,
    1,
    true,
    "To divide N in a ratio a : b : c, one part = N/(a + b + c); multiply by each term.",
    `Total parts = ${a} + ${b} + ${c} = ${a + b + c}. One part = ${num(N)} ÷ ${a + b + c} = ${num(k)}. ${y} gets ${b} parts = ${inr(b * k)}.`,
    ["Using only two of the ratio terms in the total."],
  );
};

const proportional: Template = (r) => {
  const mode = r.pick(["mean", "third", "fourth"]);
  if (mode === "mean") {
    const a = r.int(1, 6);
    const m = r.int(1, 6);
    const n = r.int(2, 9);
    if (m === n) return null;
    const x = a * m * m;
    const y = a * n * n;
    const ans = a * m * n;
    const o = numOpts(ans, [(x + y) / 2, (y * y) / x, x * y].map((v) => (isInt(v) ? v : Math.round(v))));
    return mk(
      `What is the mean proportional between ${x} and ${y}?`,
      o,
      1,
      false,
      "The mean proportional of a and b is √(ab); the third proportional to a and b is b²/a; the fourth proportional to a, b, c is bc/a.",
      `Mean proportional = √(${x} × ${y}) = √${x * y} = ${ans}.`,
      ["Taking the arithmetic mean (a + b)/2 instead of the geometric mean."],
    );
  }
  if (mode === "third") {
    const a = r.int(2, 12);
    const b = a * r.int(2, 5);
    const ans = (b * b) / a;
    const o = numOpts(ans, [Math.sqrt(a * b), 2 * b - a, (a * a) / b].map((v) => Math.round(v)));
    return mk(`Find the third proportional to ${a} and ${b}.`, o, 1, false, "If a : b = b : x, then x = b²/a is the third proportional.", `${a} : ${b} = ${b} : x, so x = ${b}² / ${a} = ${ans}.`, ["Computing the mean proportional instead."]);
  }
  const a = r.int(2, 12);
  const b = r.int(3, 20);
  const c = a * r.int(2, 6);
  const ans = (b * c) / a;
  const o = numOpts(ans, [(a * c) / b, (a * b) / c, b + c - a].map((v) => Math.round(v)));
  return mk(`Find the fourth proportional to ${a}, ${b} and ${c}.`, o, 1, false, "If a : b = c : x, then x = bc/a is the fourth proportional.", `${a} : ${b} = ${c} : x, so x = ${b} × ${c} / ${a} = ${ans}.`, ["Cross-multiplying the wrong pair."]);
};

const ageRatio: Template = (r) => {
  const a = r.int(2, 7);
  const b = r.int(3, 9);
  if (a >= b || gcd(a, b) !== 1) return null;
  const x = r.int(2, 9);
  const t = r.int(3, 12);
  const [c, d] = [a * x + t, b * x + t];
  const g = gcd(c, d);
  if (d / g > 15) return null;
  const [A, B] = names(r, 2);
  const after = r.chance(0.6);
  if (!after && (a * x <= t || b * x <= t)) return null;
  const [c2, d2] = after ? [c / g, d / g] : reduceAges(a * x - t, b * x - t);
  if (c2 === a && d2 === b) return null;
  const o = numOpts(a * x, [x, b * x, a * x + t, Math.abs(a * x - t)]);
  return mk(
    `The present ages of ${A} and ${B} are in the ratio ${a} : ${b}. ${after ? `After ${t} years` : `${t} years ago`} the ratio ${after ? "will be" : "was"} ${c2} : ${d2}. What is ${A}'s present age?`,
    o,
    2,
    true,
    "Write present ages as ax and bx; shift both by the same number of years and equate to the new ratio.",
    `Let the ages be ${a}x and ${b}x. (${a}x ${after ? "+" : "−"} ${t}) : (${b}x ${after ? "+" : "−"} ${t}) = ${c2} : ${d2} gives x = ${x}. ${A} is ${a} × ${x} = ${a * x} years old.`,
    ["Reporting x itself instead of ax.", "Adding the years to only one of the two ages."],
  );
};
const reduceAges = (u: number, v: number): [number, number] => {
  const g = gcd(u, v);
  return [u / g, v / g];
};

const ageSum: Template = (r) => {
  const y = r.int(3, 10);
  const k = r.int(2, 6);
  const son = r.int(y + 3, 25);
  const father = k * (son - y) + y;
  if (father - son < 18 || father > 80) return null;
  const S = father + son;
  const [rel1, rel2] = r.pick([["a father", "his son"], ["a mother", "her daughter"], ["an uncle", "his nephew"]]);
  const askFather = r.chance(0.5);
  const o = askFather ? numOpts(father, [son, father - y, k * son]) : numOpts(son, [father, son - y, Math.round(S / (k + 1))]);
  return mk(
    `The sum of the present ages of ${rel1} and ${rel2} is ${S} years. ${y} years ago, the elder was ${k} times as old as the younger. What is the present age of the ${askFather ? "elder" : "younger"}?`,
    o,
    2,
    true,
    "Translate each sentence into an equation in the present ages, remembering that 'n years ago' subtracts n from both.",
    `Let the younger be x now; the elder is ${S} − x. ${y} years ago: ${S} − x − ${y} = ${k}(x − ${y}), so ${S} − ${y} + ${k * y} = ${k + 1}x and x = ${son}. Elder = ${father}. Answer: ${askFather ? father : son}.`,
    ["Subtracting the years from only one person's age.", "Forgetting to convert the 'years ago' ages back to present ages."],
  );
};

const compoundRatio: Template = (r) => {
  const [p, qq] = [r.int(1, 7), r.int(2, 8)];
  const [s1, s2] = [r.int(2, 7), r.int(2, 9)];
  if (gcd(p, qq) !== 1 || gcd(s1, s2) !== 1 || qq === s1) return null;
  const A = p * s1;
  const B = qq * s1;
  const C = qq * s2;
  const g = gcdAll([A, B, C]);
  const [x, y, z] = [A / g, B / g, C / g];
  const askAC = r.chance(0.4);
  const fmt3 = (a: number, b: number, c: number) => `${a} : ${b} : ${c}`;
  const o = askAC
    ? textOpts(`${x} : ${z}`, [`${p} : ${s2}`, `${p * s2} : ${qq * s1}`.split(" : ").map(Number).every((v, i, a2) => true) ? `${reduceAges(p * s2, qq * s1).join(" : ")}` : "", `${z} : ${x}`, `${p + s1} : ${qq + s2}`])
    : textOpts(fmt3(x, y, z), [fmt3(p, qq, s2), fmt3(z, y, x), fmt3(p * s1, qq * s2, qq * s1).length < 30 ? fmt3(...(reduce3(p * s1, qq * s2, s2 * s2))) : fmt3(x + 1, y, z)]);
  return mk(
    askAC ? `If A : B = ${p} : ${qq} and B : C = ${s1} : ${s2}, what is A : C?` : `If A : B = ${p} : ${qq} and B : C = ${s1} : ${s2}, find A : B : C.`,
    o,
    2,
    false,
    "To combine ratios, make the common term equal: multiply A : B by C's partner and B : C by A's partner so both B's match.",
    `Make B equal: A : B = ${p * s1} : ${qq * s1} and B : C = ${qq * s1} : ${qq * s2}. So A : B : C = ${A} : ${B} : ${C} = ${fmt3(x, y, z)}${askAC ? `, and A : C = ${x} : ${z}` : ""}.`,
    ["Writing the terms side by side without equalising B."],
  );
};
const reduce3 = (a: number, b: number, c: number): [number, number, number] => {
  const g = gcdAll([a, b, c]);
  return [a / g, b / g, c / g];
};

const ratioChange: Template = (r) => {
  const a = r.int(3, 9);
  const b = r.int(2, 8);
  if (gcd(a, b) !== 1 || a === b) return null;
  const k = r.int(3, 15);
  const g = r.int(2, 4) * k;
  const [na, nb] = reduceAges(a * k, b * k + g);
  if (na > 20 || nb > 20) return null;
  const [X, Y] = r.pick([["boys", "girls"], ["men", "women"], ["red balls", "blue balls"], ["seniors", "juniors"]]);
  const o = numOpts(a * k, [b * k, k, a * k + g, (a + b) * k]);
  return mk(
    `In a group the ratio of ${X} to ${Y} is ${a} : ${b}. When ${g} more ${Y} join, the ratio becomes ${na} : ${nb}. How many ${X} are there?`,
    o,
    2,
    false,
    "Write the quantities as ak and bk; only the changed quantity moves, so set up (ak) : (bk + added) = new ratio.",
    `${X} = ${a}k, ${Y} = ${b}k. ${a}k : (${b}k + ${g}) = ${na} : ${nb} → ${nb * a}k = ${na * b}k + ${na * g} → k = ${k}. ${cap1(X)} = ${a} × ${k} = ${a * k}.`,
    ["Adding the new members to both groups."],
  );
};

const partnership: Template = (r) => {
  const [A, B] = names(r, 2);
  const ca = r.step(10000, 90000, 5000);
  const cb = r.step(10000, 90000, 5000);
  const tb = r.pick([12, 12, 8, 9, 6, 4, 3]);
  const wa = ca * 12;
  const wb = cb * tb;
  const g = gcd(wa, wb);
  const unit = r.step(100, 2000, 100);
  const P = ((wa + wb) / g) * unit;
  const shareB = (wb / g) * unit;
  if (P > 500000) return null;
  const o = numOpts(shareB, [Math.round((P * cb) / (ca + cb)), (wa / g) * unit, Math.round((P * tb) / 24)]);
  return mk(
    tb === 12
      ? `${A} and ${B} start a business investing ${inr(ca)} and ${inr(cb)}. At the end of the year the profit is ${inr(P)}. What is ${B}'s share?`
      : `${A} starts a business with ${inr(ca)}. ${12 - tb} months later ${B} joins with ${inr(cb)}. Out of a profit of ${inr(P)} at the end of the year, what is ${B}'s share?`,
    o,
    tb === 12 ? 2 : 3,
    true,
    "Profit is shared in the ratio of capital × time for each partner.",
    `${A}: ${num(ca)} × 12 = ${num(wa)}. ${B}: ${num(cb)} × ${tb} = ${num(wb)}. Ratio = ${wa / g} : ${wb / g}. ${B}'s share = ${num(P)} × ${wb / g}/${(wa + wb) / g} = ${inr(shareB)}.`,
    tb === 12 ? ["Splitting the profit equally."] : ["Ignoring the months the later partner was absent."],
  );
};

const coins: Template = (r) => {
  const [a, b, c] = [r.int(1, 6), r.int(1, 6), r.int(1, 8)];
  const k = r.int(4, 40);
  const val4 = 4 * a + 2 * b + c;
  const V = (val4 * k) / 4;
  if (!isInt(V) || new Set([a, b, c]).size < 2) return null;
  const o = numOpts(b * k, [(b * k) / 2, a * k, Math.round((V * b) / (a + b + c))].filter(isInt));
  return mk(
    `A bag contains ₹1, 50-paise and 25-paise coins in the ratio ${a} : ${b} : ${c}. The total value is ${inr(V)}. How many 50-paise coins are there?`,
    o,
    3,
    false,
    "Convert the count ratio into a value ratio (multiply by each coin's value), then share the total value.",
    `Values per 'unit': ${a} × ₹1 + ${b} × ₹0.50 + ${c} × ₹0.25 = ₹${num(val4 / 4)}. Units = ${num(V)} ÷ ${num(val4 / 4)} = ${k}. 50-paise coins = ${b} × ${k} = ${b * k}.`,
    ["Splitting the total value in the count ratio.", "Giving the value of the 50-paise coins instead of their number."],
  );
};

const incomes: Template = (r) => {
  const [a, b] = [r.int(3, 9), r.int(2, 8)];
  const [c, d] = [r.int(2, 8), r.int(1, 7)];
  if (a <= b || c <= d || gcd(a, b) !== 1 || gcd(c, d) !== 1 || c >= a) return null;
  const t = r.step(100, 3000, 100);
  const k = (c - d) * t;
  const m = (a - b) * t;
  const sav = a * k - c * m;
  if (sav <= 0 || b * k - d * m !== sav) return null;
  const [A, B] = names(r, 2);
  const o = numOpts(a * k, [b * k, c * m, sav * a]);
  return mk(
    `The incomes of ${A} and ${B} are in the ratio ${a} : ${b} and their expenditures in the ratio ${c} : ${d}. If each saves ${inr(sav)}, what is ${A}'s income?`,
    o,
    3,
    false,
    "Write incomes as ak, bk and expenditures as cm, dm; equal savings give ak − cm = bk − dm = savings.",
    `${a}k − ${c}m = ${b}k − ${d}m → ${a - b}k = ${c - d}m. With k = ${k}, m = ${m}: saving = ${a * k} − ${c * m} = ${num(sav)}. ${A}'s income = ${inr(a * k)}.`,
  );
};

const agesTwoTimes: Template = (r) => {
  const b = r.int(6, 30);
  const a = b + r.int(10, 35);
  const x = r.int(2, Math.min(10, b - 1));
  const y = r.int(2, 15);
  const k1 = (a - x) / (b - x);
  const k2 = (a + y) / (b + y);
  if (!isInt(k1) || !isInt(k2) || k1 === k2) return null;
  const [A, B] = names(r, 2);
  const o = numOpts(a, [b, a - x, a + y, k1 * b]);
  return mk(
    `${x} years ago, ${A} was ${k1} times as old as ${B}. ${y} years from now, ${A} will be ${k2} times as old as ${B}. What is ${A}'s present age?`,
    o,
    4,
    false,
    "Use two unknowns for present ages and form one equation for each time point.",
    `Let ${B} = b now. Then ${A} − ${x} = ${k1}(b − ${x}) and ${A} + ${y} = ${k2}(b + ${y}). Subtracting: ${x + y} = ${k1}(b − ${x}) − ${k2}(b + ${y}) + ${x + y}... solving gives b = ${b} and ${A} = ${a}. Check: ${a - x} = ${k1} × ${b - x}, ${a + y} = ${k2} × ${b + y}.`,
    ["Shifting only one person's age."],
  );
};

const addProp: Template = (r) => {
  const p = r.int(2, 6);
  const s2 = r.int(2, 5);
  const qq = r.int(p + 1, 12);
  const ps = [p, qq, p * s2, qq * s2];
  const x = r.int(2, 12);
  const sub = r.chance(0.5);
  const nums = ps.map((v) => (sub ? v + x : v - x));
  if (nums.some((v) => v <= 0)) return null;
  const [a, b, c, d] = nums;
  const den = a + d - b - c;
  if (den === 0) return null;
  const sol = (a * d - b * c) / den;
  if (!isInt(sol)) return null;
  const ans = sub ? sol : -sol;
  if (ans !== x) return null;
  const o = numOpts(x, [x + 1, x * 2, Math.abs(b - a)]);
  return mk(
    `What number must be ${sub ? "subtracted from" : "added to"} each of ${a}, ${b}, ${c} and ${d} so that the resulting numbers are in proportion?`,
    o,
    3,
    false,
    "Four numbers a, b, c, d are in proportion when a × d = b × c (product of extremes = product of means).",
    `Need (${a} ${sub ? "−" : "+"} x)(${d} ${sub ? "−" : "+"} x) = (${b} ${sub ? "−" : "+"} x)(${c} ${sub ? "−" : "+"} x). Expanding and cancelling x² gives x = ${x}, and the numbers become ${ps.join(", ")}: ${ps[0]} × ${ps[3]} = ${ps[1]} × ${ps[2]}.`,
  );
};

// =================================================================== Averages, Mixtures and Alligation

const avgInclude: Template = (r) => {
  const n = r.int(15, 40);
  const A = r.int(25, 60);
  const k = r.pick([0.5, 1, 1.5, 2]);
  const t = A + k * (n + 1);
  if (!isInt(t * 2)) return null;
  const who = r.pick([["students", "teacher's", "kg"], ["players", "coach's", "kg"], ["workers", "manager's", "years"]]);
  const o = numOpts(t, [A + k, A + k * n, A + k * (n - 1)]);
  const quant = who[2] === "kg" ? "weight" : "age";
  return mk(
    `The average ${quant} of ${n} ${who[0]} is ${A} ${who[2]}. When the ${who[1]} ${quant} is included, the average rises by ${num(k)} ${who[2]}. What is the ${who[1]} ${quant}?`,
    o,
    1,
    true,
    "New member's value = old average + (rise in average × new number of members).",
    `New total = ${n + 1} × ${num(A + k)} = ${num((n + 1) * (A + k))}; old total = ${n} × ${A} = ${n * A}. Difference = ${num(t)} ${who[2]} (= ${A} + ${num(k)} × ${n + 1}).`,
    ["Multiplying the rise by the old count n instead of n + 1."],
  );
};

const replacement: Template = (r) => {
  const n = r.int(5, 15);
  const k = r.pick([0.5, 1, 1.5, 2, 2.5, 3]);
  const w = r.int(40, 75);
  const up = r.chance(0.65);
  const nw = up ? w + n * k : w - n * k;
  if (nw <= 20) return null;
  const o = numOpts(nw, [up ? w + k : w - k, up ? w + (n - 1) * k : w - (n + 1) * k, up ? w + (n + 1) * k : w - (n - 1) * k]);
  return mk(
    `The average weight of ${n} people ${up ? "increases" : "decreases"} by ${num(k)} kg when one of them, weighing ${w} kg, is replaced by a new person. What is the weight of the new person?`,
    o,
    2,
    true,
    "On replacement, the total changes by (count × change in average); the new person's weight = old weight ± that change.",
    `Total weight ${up ? "rises" : "falls"} by ${n} × ${num(k)} = ${num(n * k)} kg, all due to the swap. New person = ${w} ${up ? "+" : "−"} ${num(n * k)} = ${num(nw)} kg.`,
    ["Adding only the change in average (k) instead of n × k."],
  );
};

const batsman: Template = (r) => {
  const n = r.int(10, 30);
  const A = r.int(20, 50);
  const k = r.int(1, 4);
  const S = A + (n + 1) * k;
  const askScore = r.chance(0.5);
  const o = askScore ? numOpts(S, [A + k, A + n * k, (n + 1) * (A + k)]) : numOpts(A + k, [A + S / (n + 1), (A + S) / 2, A + k + 1].map((v) => Math.round(v)));
  return mk(
    askScore
      ? `A batsman's average after ${n} innings is ${A}. After the next innings his average rises to ${A + k}. How many runs did he score in that innings?`
      : `A batsman has an average of ${A} runs after ${n} innings. He scores ${S} in the ${ordinalQ(n + 1)} innings. What is his new average?`,
    o,
    2,
    true,
    "Total = average × number of innings; compare totals before and after.",
    askScore
      ? `Before: ${n} × ${A} = ${n * A}. After: ${n + 1} × ${A + k} = ${(n + 1) * (A + k)}. Runs in that innings = ${S}.`
      : `New total = ${n} × ${A} + ${S} = ${n * A + S}; ÷ ${n + 1} = ${A + k}.`,
    ["Averaging the old average and the new score directly."],
  );
};
const ordinalQ = (n: number) => (n % 100 >= 11 && n % 100 <= 13 ? `${n}th` : `${n}${["th", "st", "nd", "rd"][n % 10] ?? "th"}`);

const weighted: Template = (r) => {
  const n1 = r.int(10, 50);
  const n2 = r.int(10, 50);
  const a1 = r.int(40, 80);
  const a2 = r.int(40, 90);
  if (a1 === a2) return null;
  const avg = (n1 * a1 + n2 * a2) / (n1 + n2);
  if (!isInt(avg * 100)) return null;
  const o = numOpts(avg, [(a1 + a2) / 2, (n1 * a2 + n2 * a1) / (n1 + n2), avg + 1]);
  return mk(
    `Section A has ${n1} students with an average score of ${a1}, and section B has ${n2} students averaging ${a2}. What is the average score of all the students together?`,
    o,
    1,
    false,
    "Combined average = (n1·a1 + n2·a2)/(n1 + n2); the simple mean of the two averages is wrong when group sizes differ.",
    `Total = ${n1} × ${a1} + ${n2} × ${a2} = ${n1 * a1 + n2 * a2}. Students = ${n1 + n2}. Average = ${num(avg)}.`,
    ["Taking (a1 + a2)/2."],
  );
};

const consecutive: Template = (r) => {
  const kind = r.pick(["even", "odd", "natural"]);
  const step = kind === "natural" ? 1 : 2;
  const n = r.int(4, 9);
  let x = r.int(10, 90);
  if (kind === "even" && x % 2) x++;
  if (kind === "odd" && x % 2 === 0) x++;
  const terms = Array.from({ length: n }, (_, i) => x + i * step);
  const avg = terms.reduce((a, b) => a + b, 0) / n;
  if (!isInt(avg)) return null;
  const largest = terms[n - 1];
  const o = numOpts(largest, [avg + n - 1 === largest ? avg + n : avg + n - 1, largest - step, largest + step, avg + n * step]);
  return mk(
    `The average of ${n} consecutive ${kind === "natural" ? "" : kind + " "}numbers is ${avg}. What is the largest of them?`,
    o,
    1,
    false,
    "Consecutive numbers form an AP, so the average equals the middle term; the largest is average + (n − 1)/2 × step.",
    `The ${n} numbers are evenly spaced by ${step} around the average ${avg}, so they run from ${x} to ${largest}. Largest = ${avg} + ${(n - 1) / 2} × ${step} = ${largest}.`,
    ["Adding (n − 1) steps to the average instead of half of that."],
  );
};

const alligation: Template = (r) => {
  const c1 = r.int(20, 80);
  const c2 = c1 + r.int(6, 40);
  const m = r.int(c1 + 1, c2 - 1);
  const [x, y] = reduceAges(c2 - m, m - c1);
  if (x === y) return null;
  const item = r.pick(["rice", "tea", "sugar", "pulses", "coffee powder"]);
  const o = textOpts(`${x} : ${y}`, [`${y} : ${x}`, `${reduceAges(c1, c2).join(" : ")}`, `${reduceAges(c2 - m, c2 - c1).join(" : ")}`]);
  return mk(
    `In what ratio must ${item} costing ₹${c1} per kg be mixed with ${item} costing ₹${c2} per kg so that the mixture costs ₹${m} per kg?`,
    o,
    2,
    true,
    "Alligation: cheaper : dearer = (dearer price − mean) : (mean − cheaper price).",
    `Cheaper : dearer = (${c2} − ${m}) : (${m} − ${c1}) = ${c2 - m} : ${m - c1} = ${x} : ${y}.`,
    ["Writing the differences in the reverse order."],
  );
};

const replaceMilk: Template = (r) => {
  const V = r.pick([40, 50, 60, 80, 100, 120]);
  const x = r.pick([V / 10, V / 5, V / 4, V / 20]);
  const n = r.pick([2, 3]);
  const left = V * (1 - x / V) ** n;
  if (!isInt(left * 100)) return null;
  const liquid = r.pick(["milk", "pure juice", "wine", "diesel"]);
  const o = numOpts(left, [V - n * x, V * (1 - x / V) ** (n - 1), V - left]);
  return mk(
    `A container holds ${V} litres of ${liquid}. ${num(x)} litres are taken out and replaced with water. This is done ${n === 2 ? "twice" : "three times"} in all. How much ${liquid} is left?`,
    o,
    3,
    true,
    "Repeated replacement: quantity left = V × (1 − x/V)^n, where x is drawn and replaced each time.",
    `Each operation keeps ${num(1 - x / V)} of the ${liquid}. After ${n} operations: ${V} × (${num(1 - x / V)})^${n} = ${num(left)} litres.`,
    ["Subtracting x each time (linear), forgetting later draws contain some water."],
  );
};

const mixMixtures: Template = (r) => {
  const A = q(r.int(1, 7), r.int(3, 9));
  const B = q(r.int(1, 7), r.int(3, 9));
  if (qval(A) >= 1 || qval(B) >= 1 || qval(A) <= qval(B) + 0.05) return null;
  const t = q(r.int(1, 7), r.int(2, 9));
  if (qval(t) <= qval(B) || qval(t) >= qval(A)) return null;
  const ra = qsub(t, B);
  const rb = qsub(A, t);
  const k = qdiv(ra, rb);
  const [x, y] = reduceAges(k[0], k[1]);
  if (x > 20 || y > 20) return null;
  const rs = (f: Q) => `${f[0]} : ${f[1] - f[0]}`;
  const o = textOpts(`${x} : ${y}`, [`${y} : ${x}`, `${reduceAges(A[0] * B[1], B[0] * A[1]).join(" : ")}`, `${reduceAges(x + y, y).join(" : ")}`]);
  return mk(
    `Vessel P contains milk and water in the ratio ${rs(A)} and vessel Q in the ratio ${rs(B)}. In what ratio must the contents of P and Q be mixed to get a mixture with milk and water in the ratio ${rs(t)}?`,
    o,
    4,
    false,
    "Apply alligation to the fraction of milk in each vessel: P : Q = (target − Q's fraction) : (P's fraction − target).",
    `Milk fractions: P = ${frac(A[0], A[1])}, Q = ${frac(B[0], B[1])}, target = ${frac(t[0], t[1])}. P : Q = (${frac(t[0], t[1])} − ${frac(B[0], B[1])}) : (${frac(A[0], A[1])} − ${frac(t[0], t[1])}) = ${frac(ra[0], ra[1])} : ${frac(rb[0], rb[1])} = ${x} : ${y}.`,
    ["Applying alligation to the milk:water ratios instead of to the milk fractions."],
  );
};

const milkWater: Template = (r) => {
  const g = r.pick([5, 10, 12.5, 15, 20, 25, 30, 40, 50]);
  const [x, y] = reduceAges(g * 2, 200);
  const o = textOpts(`${x} : ${y}`, [`${reduceAges(g * 2, 200 + 2 * g).join(" : ")}`, `${y} : ${x}`, `${reduceAges(2 * g, 200 - 2 * g).join(" : ")}`]);
  return mk(
    `A milkman sells milk at its cost price but mixes water into it and thereby gains ${num(g)}%. What is the ratio of water to milk in the mixture?`,
    o,
    2,
    false,
    "Water costs nothing, so the gain comes entirely from water: water : milk = gain% : 100.",
    `For every 100 units of milk he sells ${num(100 + g)} units at cost price, so ${num(g)} units are water. Water : milk = ${num(g)} : 100 = ${x} : ${y}.`,
    ["Using water : mixture instead of water : milk."],
  );
};

const excludeAvg: Template = (r) => {
  const n = r.pick([7, 9, 11, 13]);
  const h = (n + 1) / 2;
  const A = r.int(30, 60);
  const a1 = A + r.int(-6, 6);
  const a2 = A + r.int(-6, 6);
  const mid = h * a1 + h * a2 - n * A;
  if (mid <= 0 || a1 === a2) return null;
  const o = numOpts(mid, [h * a1 + h * a2 - (n - 1) * A, (a1 + a2) / 2, Math.abs(h * (a1 - a2))]);
  return mk(
    `The average of ${n} results is ${A}. The average of the first ${h} is ${a1} and that of the last ${h} is ${a2}. What is the ${ordinalQ(h)} result?`,
    o,
    3,
    false,
    "When two groups overlap in one item, that item is counted twice: overlap = sum(group 1) + sum(group 2) − overall sum.",
    `First ${h}: ${h * a1}. Last ${h}: ${h * a2}. Together ${h * a1 + h * a2}, but the ${ordinalQ(h)} result is counted twice. All ${n}: ${n * A}. So the ${ordinalQ(h)} result = ${h * a1 + h * a2} − ${n * A} = ${mid}.`,
  );
};

const mixtureRatio: Template = (r) => {
  const [a, b] = [r.int(2, 9), r.int(1, 7)];
  if (gcd(a, b) !== 1 || a <= b) return null;
  const k = r.int(2, 12);
  const T = k * (a + b);
  const [c, d] = [a, b + r.int(1, a)];
  const [c2, d2] = reduceAges(c, d);
  const needWater = (a * k * d2) / c2 - b * k;
  if (!isInt(needWater) || needWater <= 0) return null;
  const o = numOpts(needWater, [T * (d2 / (c2 + d2)) - b * k, (d2 - b) * k, needWater + k].map((v) => Math.round(v)).filter((v) => v > 0));
  return mk(
    `A ${T}-litre mixture contains milk and water in the ratio ${a} : ${b}. How much water must be added to make the ratio ${c2} : ${d2}?`,
    o,
    3,
    false,
    "Keep the unchanged component fixed and use the new ratio to find how much of the other is needed.",
    `Milk = ${a * k} L, water = ${b * k} L. Milk stays ${a * k}; for ${c2} : ${d2}, water must be ${a * k} × ${d2}/${c2} = ${num((a * k * d2) / c2)} L. Add ${num(needWater)} L.`,
  );
};

const avgFamily: Template = (r) => {
  const n = r.int(4, 7);
  const y = r.int(2, 5);
  const A = r.int(18, 35);
  const b = A - n * y;
  if (b <= 0 || b >= y + 1) return null;
  const o = numOpts(b, [y, A - y, b + n].filter((v) => v > 0));
  return mk(
    `${y} years ago the average age of a family of ${n} members was ${A} years. A baby has been born since then, and the average age of the family is still ${A} years. How old is the baby?`,
    o,
    4,
    false,
    "Everyone ages by the elapsed years; compare totals now with and without the new member.",
    `${y} years ago total = ${n} × ${A} = ${n * A}; today those ${n} total ${n * A + n * y}. With the baby, ${n + 1} × ${A} = ${(n + 1) * A}. Baby = ${(n + 1) * A} − ${n * A + n * y} = ${b} year${b === 1 ? "" : "s"}.`,
    ["Forgetting that the original members have aged."],
  );
};

// =================================================================== Time and Work

const together2: Template = (r) => {
  const a = r.int(4, 30);
  const b = r.int(5, 40);
  if (a === b || (a === 12 && b === 18)) return null;
  const T = q(a * b, a + b);
  if (T[1] > 12) return null;
  const [A, B] = names(r, 2);
  const o = textOpts(days(T), [days(q(a + b, 2)), days(q(Math.abs(a - b) || 1)), days(qadd(T, q(1)))]);
  return mk(
    r.pick([
      `${A} can finish a piece of work in ${a} days and ${B} can finish it in ${b} days. In how many days can they finish it working together?`,
      `${A} alone takes ${a} days to paint a house and ${B} alone takes ${b} days. How long will they take together?`,
    ]),
    o,
    1,
    true,
    "Add work rates, not times: together they take ab/(a + b) days.",
    `Rates: 1/${a} + 1/${b} = ${frac(a + b, a * b)} of the work per day. Time = ${a * b}/${a + b} = ${days(T)}.`,
    ["Averaging the two times."],
  );
};

const workFraction: Template = (r) => {
  const a = r.int(6, 30);
  const b = r.int(8, 40);
  const k = r.int(2, 5);
  const done = qmul(q(k), qadd(q(1, a), q(1, b)));
  if (qval(done) >= 1 || a === b) return null;
  const left = qsub(q(1), done);
  const [A, B] = names(r, 2);
  const o = fracOpts(left, [done, qsub(q(1), q(k, a + b)), qsub(q(1), qmul(q(k), q(1, a)))].map((x) => [x[0], x[1]] as [number, number]));
  return mk(
    `${A} can do a job in ${a} days and ${B} in ${b} days. They work together for ${k} days. What fraction of the job is left?`,
    o,
    1,
    false,
    "Work done = (combined rate) × time; work left = 1 − work done.",
    `Per day together: 1/${a} + 1/${b} = ${frac(a + b, a * b)}. In ${k} days: ${frac(done[0], done[1])}. Left = 1 − ${frac(done[0], done[1])} = ${frac(left[0], left[1])}.`,
    ["Reporting the fraction done instead of the fraction left."],
  );
};

const oneFromTogether: Template = (r) => {
  const a = r.int(6, 40);
  const b = r.int(6, 60);
  const t = (a * b) / (a + b);
  if (!isInt(t) || a === b) return null;
  const [A, B] = names(r, 2);
  const o = numOpts(b, [Math.abs(a - t), a + t, 2 * t]);
  return mk(
    `${A} and ${B} together can complete a task in ${t} days. ${A} alone can complete it in ${a} days. How many days will ${B} alone take?`,
    o,
    2,
    true,
    "B's rate = combined rate − A's rate: 1/b = 1/t − 1/a.",
    `1/${t} − 1/${a} = ${frac(a - t, a * t)}, so ${B} alone takes ${frac(a * t, a - t)} = ${b} days.`,
    ["Subtracting the times instead of the rates."],
  );
};

const three: Template = (r) => {
  const xs = r.pickN([4, 5, 6, 8, 9, 10, 12, 15, 18, 20, 24, 30, 36, 40], 3);
  const rate = xs.reduce((s, x) => qadd(s, q(1, x)), q(0));
  const T = qdiv(q(1), rate);
  if (T[1] > 12) return null;
  const [A, B, C] = names(r, 3);
  const o = textOpts(days(T), [days(q(xs[0] + xs[1] + xs[2], 3)), days(qdiv(q(1), qadd(q(1, xs[0]), q(1, xs[1])))), days(qadd(T, q(1, 2)))]);
  return mk(
    `${A}, ${B} and ${C} can do a job alone in ${xs[0]}, ${xs[1]} and ${xs[2]} days respectively. How long will they take working together?`,
    o,
    2,
    false,
    "Add the daily rates of all workers; time = 1 ÷ total rate.",
    `1/${xs[0]} + 1/${xs[1]} + 1/${xs[2]} = ${frac(rate[0], rate[1])}. Time = ${frac(rate[1], rate[0])} = ${days(T)}.`,
    ["Averaging the times."],
  );
};

const pipes: Template = (r) => {
  const form = r.pick(["fe", "ffe", "ff"]);
  if (form === "fe") {
    const a = r.int(3, 20);
    const b = r.int(a + 1, 40);
    const T = q(a * b, b - a);
    if (T[1] > 12 || (a === 6 && b === 9)) return null;
    const o = textOpts(hrs(T), [hrs(q(a * b, a + b)), hrs(q(b - a)), hrs(q(a + b, 2))]);
    return mk(
      `Pipe A can fill a tank in ${a} hours and pipe B can empty the full tank in ${b} hours. If both are opened together on an empty tank, how long will it take to fill?`,
      o,
      2,
      true,
      "An emptying pipe has a negative rate: net rate = 1/a − 1/b, time = ab/(b − a).",
      `Net rate = 1/${a} − 1/${b} = ${frac(b - a, a * b)} per hour. Time = ${frac(a * b, b - a)} = ${hrs(T)}.`,
      ["Adding the outlet's rate instead of subtracting it."],
    );
  }
  if (form === "ff") {
    const a = r.int(4, 30);
    const b = r.int(4, 30);
    if (a === b) return null;
    const T = q(a * b, a + b);
    if (T[1] > 12) return null;
    const o = textOpts(hrs(T), [hrs(q(a + b, 2)), hrs(q(Math.abs(a * b), Math.abs(a - b))), hrs(qadd(T, q(1)))]);
    return mk(
      `Two taps can fill a cistern in ${a} hours and ${b} hours respectively. If both taps are opened together, in how much time will the cistern be full?`,
      o,
      2,
      true,
      "Filling rates add: time = ab/(a + b).",
      `1/${a} + 1/${b} = ${frac(a + b, a * b)} per hour, so time = ${hrs(T)}.`,
      ["Averaging the two times."],
    );
  }
  const a = r.int(4, 20);
  const b = r.int(4, 24);
  const c = r.int(6, 30);
  const net = qsub(qadd(q(1, a), q(1, b)), q(1, c));
  if (net[0] <= 0 || a === b) return null;
  const T = qdiv(q(1), net);
  if (T[1] > 12) return null;
  const o = textOpts(hrs(T), [hrs(qdiv(q(1), qadd(qadd(q(1, a), q(1, b)), q(1, c)))), hrs(q(a * b, a + b)), hrs(qadd(T, q(2)))]);
  return mk(
    `Two inlet pipes fill a tank in ${a} and ${b} hours, and an outlet pipe empties the full tank in ${c} hours. If all three are opened on an empty tank, how long will it take to fill?`,
    o,
    2,
    false,
    "Inlets add their rates and outlets subtract: net = 1/a + 1/b − 1/c.",
    `Net rate = 1/${a} + 1/${b} − 1/${c} = ${frac(net[0], net[1])}. Time = ${hrs(T)}.`,
    ["Treating the outlet as another inlet."],
  );
};

const menDays: Template = (r) => {
  const M1 = r.int(6, 40);
  const D1 = r.int(6, 40);
  const withH = r.chance(0.4);
  const H1 = withH ? r.int(6, 10) : 1;
  const H2 = withH ? r.int(5, 10) : 1;
  const M2 = r.int(6, 60);
  const D2 = (M1 * D1 * H1) / (M2 * H2);
  if (!isInt(D2) || M1 === M2) return null;
  const o = numOpts(D2, [(D1 * M2) / M1, D1 + M1 - M2, (M1 * D1) / M2].map((v) => Math.round(v)).filter((v) => v > 0));
  return mk(
    withH
      ? `${M1} workers working ${H1} hours a day can build a wall in ${D1} days. How many days will ${M2} workers working ${H2} hours a day take to build the same wall?`
      : `${M1} men can complete a road repair in ${D1} days. In how many days will ${M2} men complete it?`,
    o,
    2,
    true,
    "Total work in man-hours is constant: M1 × D1 × H1 = M2 × D2 × H2.",
    `${M1} × ${D1}${withH ? ` × ${H1}` : ""} = ${M2} × D${withH ? ` × ${H2}` : ""}, so D = ${M1 * D1 * H1} ÷ ${M2 * H2} = ${D2} days.`,
    ["Treating men and days as directly proportional (more men → more days)."],
  );
};

const joinLeave: Template = (r) => {
  const a = r.int(8, 30);
  const b = r.int(8, 40);
  const k = r.int(2, 6);
  if (a === b) return null;
  const done = qmul(q(k), qadd(q(1, a), q(1, b)));
  if (qval(done) >= 1) return null;
  const rest = qmul(qsub(q(1), done), q(b));
  if (rest[1] > 6) return null;
  const [A, B] = names(r, 2);
  const o = textOpts(days(rest), [days(qadd(rest, q(k))), days(qmul(qsub(q(1), done), q(a))), days(q(b - k))]);
  return mk(
    `${A} and ${B} can do a piece of work in ${a} and ${b} days respectively. They work together for ${k} days, after which ${A} leaves. In how many more days will ${B} finish the remaining work?`,
    o,
    3,
    true,
    "Compute work done together, then divide the remainder by the remaining worker's rate.",
    `Together for ${k} days: ${k} × (1/${a} + 1/${b}) = ${frac(done[0], done[1])}. Left: ${frac(1 * done[1] - done[0], done[1])}. ${B} needs ${frac(1 * done[1] - done[0], done[1])} × ${b} = ${days(rest)}.`,
    ["Adding the days already worked to the answer.", "Assuming B's remaining time is b − k days."],
  );
};

const efficiency: Template = (r) => {
  const k = r.pick([2, 3, 4, 1.5]);
  const t = r.int(4, 30);
  const [A, B] = names(r, 2);
  const kq = k === 1.5 ? q(3, 2) : q(k);
  const work = qmul(q(t), qadd(kq, q(1)));
  const aT = qdiv(work, kq);
  if (aT[1] !== 1) return null;
  const askA = r.chance(0.6);
  const ans = askA ? aT : work;
  const o = textOpts(days(ans), [days(askA ? work : aT), days(qmul(q(t), kq)), days(q(t * 2))]);
  return mk(
    `${A} is ${k === 1.5 ? "one and a half times" : k === 2 ? "twice" : k === 3 ? "three times" : "four times"} as efficient as ${B}. Together they finish a job in ${t} days. How many days would ${askA ? A : B} alone take?`,
    o,
    3,
    false,
    "If A is k times as efficient as B, give B a rate of 1 unit/day and A k units/day; total work = (k + 1) × days together.",
    `Rates: ${A} = ${qstr(kq)}, ${B} = 1 unit/day. Work = ${t} × ${qstr(qadd(kq, q(1)))} = ${qstr(work)} units. ${A} alone: ${qstr(work)} ÷ ${qstr(kq)} = ${qstr(aT)} days; ${B} alone: ${qstr(work)} days.`,
    ["Giving the faster worker more days."],
  );
};

const leak: Template = (r) => {
  const a = r.int(2, 12);
  const extra = r.pick([q(1, 2), q(1), q(2), q(3, 2), q(1, 3)]);
  const b = qadd(q(a), extra);
  const L = qdiv(qmul(q(a), b), qsub(b, q(a)));
  if (L[1] > 4) return null;
  const o = textOpts(hrs(L), [hrs(qsub(b, q(a))), hrs(qdiv(qmul(q(a), b), qadd(b, q(a)))), hrs(qadd(L, q(a)))]);
  return mk(
    `A pipe can fill a tank in ${a} hours. Because of a leak at the bottom, it takes ${qstr(b)} hours to fill. How long would the leak take to empty the full tank?`,
    o,
    3,
    false,
    "Leak rate = filling rate without leak − effective rate: 1/L = 1/a − 1/b, so L = ab/(b − a).",
    `1/${a} − 1/${qstr(b)} = ${frac(qsub(q(1, a), qinvQ(b))[0], qsub(q(1, a), qinvQ(b))[1])} per hour, so the leak empties the tank in ${hrs(L)}.`,
    ["Taking the extra time (b − a) as the leak's emptying time."],
  );
};
const qinvQ = (x: Q): Q => q(x[1], x[0]);

const wages: Template = (r) => {
  const a = r.int(4, 20);
  const b = r.int(4, 24);
  if (a === b) return null;
  const three = r.chance(0.35);
  const [A, B, C] = names(r, 3);
  if (!three) {
    const W = r.step(1000, 30000, 100);
    const shareA = (W * b) / (a + b);
    if (!isInt(shareA)) return null;
    const o = numOpts(shareA, [(W * a) / (a + b), W / 2, Math.round((W * b) / (a * 2 + b))]);
    return mk(
      `${A} can do a job in ${a} days and ${B} in ${b} days. Working together they finish it and are paid ${inr(W)}. What is ${A}'s fair share?`,
      o,
      3,
      false,
      "Pay is shared in the ratio of work done, i.e. the ratio of efficiencies 1/a : 1/b = b : a when they work the same days.",
      `Efficiencies 1/${a} : 1/${b} = ${b} : ${a}. ${A}'s share = ${num(W)} × ${b}/${a + b} = ${inr(shareA)}.`,
      ["Sharing in the ratio of days a : b (the slower worker would then get more)."],
    );
  }
  const c = r.int(2, Math.min(a, b) - 1);
  const fC = qsub(q(1), qmul(q(c), qadd(q(1, a), q(1, b))));
  if (fC[0] <= 0) return null;
  const W = r.step(1200, 40000, 100);
  const shareC = qmul(fC, q(W));
  if (shareC[1] !== 1) return null;
  const o = numOpts(shareC[0], [Math.round(W / 3), Math.round((W * c) / (a + b + c)), Math.round(W * qval(qmul(q(c), q(1, a))))]);
  return mk(
    `${A} and ${B} can finish a job in ${a} and ${b} days. With the help of ${C}, they finish it in ${c} days and are paid ${inr(W)} in total. How much should ${C} get?`,
    o,
    4,
    false,
    "Each person's share equals the fraction of the work they did; C's fraction = 1 − (what A and B did in those days).",
    `In ${c} days ${A} does ${frac(c, a)} and ${B} does ${frac(c, b)} of the work, so ${C} does 1 − ${frac(c, a)} − ${frac(c, b)} = ${frac(fC[0], fC[1])}. ${C}'s share = ${frac(fC[0], fC[1])} × ${num(W)} = ${inr(shareC[0])}.`,
  );
};

const alternate: Template = (r) => {
  const a = r.int(4, 15);
  const b = r.int(4, 20);
  if (a === b) return null;
  const [A, B] = names(r, 2);
  let done = q(0);
  let d = 0;
  let total: Q = q(0);
  for (;;) {
    const rate = d % 2 === 0 ? q(1, a) : q(1, b);
    const left = qsub(q(1), done);
    if (qval(left) <= qval(rate) + 1e-12) {
      total = qadd(q(d), qdiv(left, rate));
      break;
    }
    done = qadd(done, rate);
    d++;
  }
  if (total[1] > 6) return null;
  const T2 = q(a * b, a + b);
  const o = textOpts(days(total), [days(qmul(T2, q(2))), days(qadd(total, q(1))), days(q(Math.ceil(qval(total)) + (isInt(qval(total)) ? 1 : 0)))]);
  return mk(
    `${A} can do a job in ${a} days and ${B} in ${b} days. They work on alternate days, ${A} starting on the first day. In how many days will the job be completed?`,
    o,
    4,
    false,
    "Group the days into two-day cycles (A + B), count complete cycles, then finish the remainder day by day — the last day may be partial.",
    `One A-day + one B-day = 1/${a} + 1/${b} = ${frac(a + b, a * b)} of the work. Stepping day by day, the job finishes after ${qstr(total)} days (the final day is worked by ${Math.floor(qval(total) - 1e-9) % 2 === 0 ? A : B}).`,
    ["Doubling the together-time, which ignores that each person works only half the days."],
  );
};

const pipesClose: Template = (r) => {
  const a = r.int(6, 24);
  const b = r.int(6, 30);
  const t = r.int(2, 5);
  if (a === b) return null;
  const done = qmul(q(t), qadd(q(1, a), q(1, b)));
  if (qval(done) >= 1) return null;
  const more = qmul(qsub(q(1), done), q(a));
  if (more[1] > 6) return null;
  const o = textOpts(hrs(more), [hrs(qadd(more, q(t))), hrs(q(a - t)), hrs(qmul(qsub(q(1), done), q(b)))]);
  return mk(
    `Pipes A and B can fill a tank in ${a} and ${b} hours respectively. Both are opened together, and after ${t} hours pipe B is closed. How much longer will A take to fill the tank?`,
    o,
    4,
    false,
    "Work done by both in t hours = t(1/a + 1/b); the rest is filled by A alone at rate 1/a.",
    `In ${t} h both fill ${frac(done[0], done[1])}. Remaining ${frac(done[1] - done[0], done[1])} at 1/${a} per hour takes ${hrs(more)}.`,
    ["Giving the total time instead of the additional time."],
  );
};

// =================================================================== Time, Speed and Distance

const trainPole: Template = (r) => {
  const k = r.int(2, 6);
  const vk = 18 * k;
  const vm = 5 * k;
  const t = r.int(6, 30);
  const L = vm * t;
  const ask = r.pick(["speed", "time", "length"]);
  if (ask === "speed" && L === 150 && t === 10) return null;
  const obj = r.pick(["a pole", "a signal post", "a standing man", "a tree beside the track"]);
  if (ask === "speed") {
    const o = numOpts(vk, [vm, Math.round((vm * 5) / 18), vk + 18].map((v) => v), num);
    return mk(
      `A train ${L} m long passes ${obj} in ${t} seconds. What is its speed in km/h?`,
      { answer: `${o.answer} km/h`, wrong: o.wrong.map((w) => `${w} km/h`) },
      1,
      true,
      "To pass a point object a train covers its own length. Convert m/s to km/h by multiplying by 18/5.",
      `Speed = ${L}/${t} = ${vm} m/s = ${vm} × 18/5 = ${vk} km/h.`,
      ["Leaving the answer in m/s.", "Multiplying by 5/18 instead of 18/5."],
    );
  }
  if (ask === "time") {
    const o = numOpts(t, [Math.round(L / vk), Math.round(t * 2), t + 4]);
    return mk(
      `A train ${L} m long is running at ${vk} km/h. How many seconds does it take to pass ${obj}?`,
      { answer: `${o.answer} seconds`, wrong: o.wrong.map((w) => `${w} seconds`) },
      1,
      true,
      "Time to pass a point object = train length ÷ speed (with speed in m/s).",
      `${vk} km/h = ${vk} × 5/18 = ${vm} m/s. Time = ${L}/${vm} = ${t} s.`,
      ["Dividing metres by km/h without converting units."],
    );
  }
  const o = numOpts(L, [vk * t, Math.round(L / 2), L + vm * 2]);
  return mk(
    `A train running at ${vk} km/h passes ${obj} in ${t} seconds. What is the length of the train?`,
    { answer: `${o.answer} m`, wrong: o.wrong.map((w) => `${w} m`) },
    1,
    false,
    "Length = speed (m/s) × time to pass a point object.",
    `${vk} km/h = ${vm} m/s; length = ${vm} × ${t} = ${L} m.`,
    ["Multiplying km/h by seconds directly."],
  );
};

const speedChange: Template = (r) => {
  const t1 = r.int(3, 9);
  const t2 = t1 - r.int(1, 2);
  const v1 = r.int(30, 80);
  const D = v1 * t1;
  const v2 = D / t2;
  if (!isInt(v2) || t2 < 2) return null;
  const veh = r.pick(["car", "bus", "truck", "motorbike"]);
  const o = numOpts(v2 - v1, [v1 / t1, v2, Math.round((v1 * (t1 - t2)) / t1)].map(Math.round).filter((x) => x > 0));
  return mk(
    `A ${veh} covers ${D} km in ${t1} hours. By how many km/h must it increase its speed to cover the same distance in ${t2} hours?`,
    { answer: `${o.answer} km/h`, wrong: o.wrong.map((w) => `${w} km/h`) },
    1,
    false,
    "Speed = distance ÷ time; compute both speeds and subtract.",
    `Present speed = ${D}/${t1} = ${v1} km/h. Required = ${D}/${t2} = ${v2} km/h. Increase = ${v2 - v1} km/h.`,
    ["Giving the new speed instead of the increase."],
  );
};

const trainPlatform: Template = (r) => {
  const k = r.int(2, 6);
  const vk = 18 * k;
  const vm = 5 * k;
  const L = r.step(100, 400, 10);
  const P = r.step(100, 600, 10);
  const t = (L + P) / vm;
  if (!isInt(t)) return null;
  const what = r.pick(["platform", "bridge", "tunnel"]);
  const askT = r.chance(0.6);
  if (askT) {
    const o = numOpts(t, [L / vm, P / vm, Math.round((L + P) / vk)].map(Math.round));
    return mk(
      `A train ${L} m long runs at ${vk} km/h. How long will it take to cross a ${what} ${P} m long?`,
      { answer: `${o.answer} seconds`, wrong: o.wrong.map((w) => `${w} seconds`) },
      2,
      true,
      "To cross a platform, bridge or tunnel a train covers its own length plus the length of the structure.",
      `Distance = ${L} + ${P} = ${L + P} m. Speed = ${vk} × 5/18 = ${vm} m/s. Time = ${L + P}/${vm} = ${t} s.`,
      ["Using only the train's length (or only the platform's)."],
    );
  }
  const o = numOpts(P, [vm * t, vm * t + L, Math.abs(L - P) || P + 20]);
  return mk(
    `A train ${L} m long running at ${vk} km/h crosses a ${what} in ${t} seconds. What is the length of the ${what}?`,
    { answer: `${o.answer} m`, wrong: o.wrong.map((w) => `${w} m`) },
    2,
    true,
    "Distance covered while crossing = train length + structure length.",
    `${vk} km/h = ${vm} m/s. In ${t} s the train covers ${vm * t} m, which equals ${L} + ${what} length. ${cap1(what)} = ${vm * t} − ${L} = ${P} m.`,
    ["Forgetting to subtract the train's own length."],
  );
};

const twoTrains: Template = (r) => {
  const opp = r.chance(0.55);
  const k1 = r.int(2, 6);
  const k2 = r.int(2, 6);
  if (k1 === k2) return null;
  const [v1, v2] = [18 * k1, 18 * k2];
  const L1 = r.step(100, 300, 10);
  const L2 = r.step(100, 300, 10);
  const rel = opp ? 5 * (k1 + k2) : 5 * Math.abs(k1 - k2);
  const t = (L1 + L2) / rel;
  if (!isInt(t)) return null;
  const other = opp ? 5 * Math.abs(k1 - k2) : 5 * (k1 + k2);
  const o = numOpts(t, [Math.round((L1 + L2) / other), Math.round(L1 / rel), Math.round(Math.max(L1, L2) / rel)].filter((x) => x > 0));
  return mk(
    `Two trains ${L1} m and ${L2} m long are running on parallel tracks at ${v1} km/h and ${v2} km/h in ${opp ? "opposite directions" : "the same direction"}. How long will they take to cross each other completely?`,
    { answer: `${o.answer} seconds`, wrong: o.wrong.map((w) => `${w} seconds`) },
    2,
    true,
    "Relative speed: add speeds for opposite directions, subtract for the same direction. Distance = sum of both lengths.",
    `Relative speed = ${v1} ${opp ? "+" : "−"} ${v2} = ${opp ? v1 + v2 : Math.abs(v1 - v2)} km/h = ${rel} m/s. Distance = ${L1} + ${L2} = ${L1 + L2} m. Time = ${L1 + L2}/${rel} = ${t} s.`,
    [opp ? "Subtracting the speeds for trains moving towards each other." : "Adding the speeds for trains moving the same way.", "Using only one train's length."],
  );
};

const avgSpeed: Template = (r) => {
  const three = r.chance(0.25);
  if (!three) {
    const u = r.int(20, 80);
    const v = r.int(20, 90);
    const A = (2 * u * v) / (u + v);
    if (!isInt(A) || u === v) return null;
    const o = numOpts(A, [(u + v) / 2, Math.round(Math.sqrt(u * v)), A + 2].filter(isInt));
    return mk(
      r.pick([
        `A person drives from city P to city Q at ${u} km/h and returns along the same road at ${v} km/h. What is the average speed for the whole journey?`,
        `A cyclist goes to a village at ${u} km/h and comes back by the same route at ${v} km/h. Find the average speed of the round trip.`,
      ]),
      { answer: `${o.answer} km/h`, wrong: o.wrong.map((w) => `${w} km/h`) },
      2,
      true,
      "For equal distances at speeds u and v, average speed = 2uv/(u + v) (the harmonic mean), not (u + v)/2.",
      `Average = 2 × ${u} × ${v} / (${u} + ${v}) = ${2 * u * v}/${u + v} = ${A} km/h. More time is spent at the slower speed, so the average is below ${(u + v) / 2}.`,
      ["Taking the simple average of the two speeds."],
    );
  }
  const [u, v, w] = r.pickN([10, 12, 15, 20, 24, 30, 40, 60], 3);
  const A = (3 * u * v * w) / (u * v + v * w + u * w);
  if (!isInt(A)) return null;
  const o = numOpts(A, [(u + v + w) / 3, (2 * u * v) / (u + v), A + 3].map((x) => Math.round(x)));
  return mk(
    `A man covers three equal distances at ${u} km/h, ${v} km/h and ${w} km/h. What is his average speed over the whole distance?`,
    { answer: `${o.answer} km/h`, wrong: o.wrong.map((x) => `${x} km/h`) },
    3,
    false,
    "Average speed = total distance ÷ total time; for three equal distances it is 3uvw/(uv + vw + wu).",
    `Take each distance as ${lcmAll([u, v, w])} km. Times: ${lcmAll([u, v, w]) / u} + ${lcmAll([u, v, w]) / v} + ${lcmAll([u, v, w]) / w} = ${lcmAll([u, v, w]) / u + lcmAll([u, v, w]) / v + lcmAll([u, v, w]) / w} h for ${3 * lcmAll([u, v, w])} km, so the average is ${A} km/h.`,
    ["Averaging the three speeds."],
  );
};

const meeting: Template = (r) => {
  const u = r.int(30, 80);
  const v = r.int(30, 80);
  const t = r.pick([q(2), q(3), q(5, 2), q(3, 2), q(4), q(7, 2)]);
  const D = qval(t) * (u + v);
  if (!isInt(D) || u === v) return null;
  const start = r.pick([6, 7, 8, 9]) * 60;
  const askDist = r.chance(0.4);
  const [P, Qn] = r.pick([["Pune", "Nashik"], ["Town A", "Town B"], ["Mysuru", "Bengaluru"], ["Station X", "Station Y"]]);
  if (askDist) {
    const dA = qval(t) * u;
    const o = numOpts(dA, [D / 2, qval(t) * v, D - dA + 10].map(Math.round));
    return mk(
      `${P} and ${Qn} are ${D} km apart. A car leaves ${P} for ${Qn} at ${u} km/h and, at the same time, another leaves ${Qn} for ${P} at ${v} km/h. How far from ${P} do they meet?`,
      { answer: `${num(dA)} km`, wrong: o.wrong.map((w) => `${w} km`) },
      3,
      false,
      "Approaching objects close the gap at the sum of their speeds; distance from a start = that object's speed × meeting time.",
      `Meeting time = ${D}/(${u} + ${v}) = ${qstr(t)} h. Distance from ${P} = ${u} × ${qstr(t)} = ${num(dA)} km.`,
      ["Assuming they meet at the midpoint."],
    );
  }
  const meet = start + qval(t) * 60;
  const o = textOpts(clock12(meet), [clock12(start + (D / Math.abs(u - v)) * 60 > 600 ? start + 60 * (D / u) : start + (D / Math.abs(u - v)) * 60), clock12(start + (D / u) * 60), clock12(meet + 30)]);
  return mk(
    `${P} and ${Qn} are ${D} km apart. Two buses start at ${clock12(start)}, one from each city, towards each other at ${u} km/h and ${v} km/h. At what time do they meet?`,
    o,
    2,
    true,
    "Objects moving towards each other: time to meet = distance ÷ (sum of speeds).",
    `Relative speed = ${u} + ${v} = ${u + v} km/h. Time = ${D}/${u + v} = ${qstr(t)} h after ${clock12(start)}, i.e. ${clock12(meet)}.`,
    ["Using the difference of speeds for objects moving towards each other."],
  );
};

const boats: Template = (r) => {
  const b = r.int(6, 25);
  const s = r.int(1, Math.min(8, b - 2));
  const t1 = r.int(2, 6);
  const t2 = r.int(2, 8);
  const d1 = (b + s) * t1;
  const d2 = (b - s) * t2;
  const ask = r.pick(["stream", "boat"]);
  const ans = ask === "stream" ? s : b;
  const o = numOpts(ans, [ask === "stream" ? b : s, (b + s + (b - s)) / 2 === ans ? b + s : (b + s + (b - s)) / 2, b + s - (b - s)].filter((x) => x !== ans));
  return mk(
    `A boat goes ${d1} km downstream in ${t1} hours and ${d2} km upstream in ${t2} hours. What is the speed of the ${ask === "stream" ? "stream" : "boat in still water"}?`,
    { answer: `${ans} km/h`, wrong: o.wrong.map((w) => `${w} km/h`) },
    3,
    true,
    "Downstream speed = b + s, upstream = b − s. So b = (down + up)/2 and s = (down − up)/2.",
    `Downstream = ${d1}/${t1} = ${b + s} km/h; upstream = ${d2}/${t2} = ${b - s} km/h. Boat = (${b + s} + ${b - s})/2 = ${b}; stream = (${b + s} − ${b - s})/2 = ${s} km/h.`,
    ["Forgetting to halve the difference for the stream speed."],
  );
};

const lateEarly: Template = (r) => {
  const u = r.int(3, 12);
  const v = u + r.int(1, 4);
  const a = r.pick([5, 6, 10, 12, 15, 20]);
  const b = r.pick([5, 6, 10, 12, 15]);
  const D = q(u * v * (a + b), 60 * (v - u));
  if (D[1] > 2) return null;
  const o = textOpts(`${qstr(D)} km`, [`${qstr(q(u * v * Math.abs(a - b) || u * v, 60 * (v - u)))} km`, `${qstr(qmul(D, q(2)))} km`, `${qstr(q(u * v * (a + b), 60 * (v + u)))} km`]);
  const n = r.pick(MALE);
  return mk(
    `Walking at ${u} km/h, ${n} reaches the office ${a} minutes late. Walking at ${v} km/h, he reaches ${b} minutes early. How far is the office?`,
    o,
    3,
    false,
    "The two times differ by (late + early) minutes: D/u − D/v = (a + b)/60, so D = uv(a + b)/(60(v − u)).",
    `Time difference = ${a} + ${b} = ${a + b} min = ${frac(a + b, 60)} h. D/${u} − D/${v} = ${frac(a + b, 60)} → D × ${frac(v - u, u * v)} = ${frac(a + b, 60)} → D = ${qstr(D)} km.`,
    ["Using the difference (a − b) of the minutes instead of their sum."],
  );
};

const usualTime: Template = (r) => {
  const [p, qq] = r.pick([[3, 4], [4, 5], [2, 3], [5, 6], [3, 5], [6, 7]]);
  const L = r.pick([10, 12, 15, 20, 24, 30]);
  const T = q(L * p, qq - p);
  const o = textOpts(`${qstr(T)} minutes`, [`${qstr(q(L * qq, qq - p))} minutes`, `${qstr(q(L * p, qq))} minutes`, `${qstr(qadd(T, q(L)))} minutes`]);
  const n = r.pick(FEMALE);
  return mk(
    `Walking at ${p}/${qq} of her usual speed, ${n} reaches her college ${L} minutes late. What is her usual time to reach college?`,
    o,
    3,
    true,
    "At constant distance, time ∝ 1/speed: at p/q of the speed the time becomes q/p of usual, so the delay = usual × (q − p)/p.",
    `New time = ${qq}/${p} × usual. Delay = (${qq}/${p} − 1) × usual = ${frac(qq - p, p)} × usual = ${L} min, so usual = ${L} × ${p}/${qq - p} = ${qstr(T)} minutes.`,
    ["Taking the new time (usual + delay) as the answer."],
  );
};

const circular: Template = (r) => {
  const Lt = r.step(200, 1200, 50);
  const u = r.int(2, 8);
  const v = r.int(3, 10);
  if (u === v) return null;
  const same = r.chance(0.5);
  const rel = same ? Math.abs(v - u) : u + v;
  const t = Lt / rel;
  if (!isInt(t)) return null;
  const [A, B] = names(r, 2);
  const o = numOpts(t, [Lt / (same ? u + v : Math.abs(v - u)), Lt / Math.max(u, v), 2 * t].map(Math.round).filter((x) => x > 0));
  return mk(
    `${A} and ${B} start running together from the same point on a circular track of length ${Lt} m, at ${u} m/s and ${v} m/s, in ${same ? "the same direction" : "opposite directions"}. After how many seconds will they meet for the first time?`,
    { answer: `${o.answer} seconds`, wrong: o.wrong.map((w) => `${w} seconds`) },
    3,
    false,
    "On a circular track they first meet when the faster has gained one full lap (same direction: relative speed = difference) or when together they cover one lap (opposite: sum).",
    `Relative speed = ${same ? `${Math.max(u, v)} − ${Math.min(u, v)}` : `${u} + ${v}`} = ${rel} m/s. Time = ${Lt}/${rel} = ${t} s.`,
    ["Using the sum of speeds for runners going the same way."],
  );
};

const roundTrip: Template = (r) => {
  const b = r.int(6, 20);
  const s = r.int(1, b - 2);
  const d = r.int(10, 60);
  const T = q(d * 2 * b, b * b - s * s);
  if (T[1] > 4) return null;
  const askD = r.chance(0.5);
  if (askD) {
    const o = numOpts(d, [Math.round((qval(T) * b) / 2), Math.round((qval(T) * (b - s)) / 2), Math.round((qval(T) * (b + s)) / 2)]);
    return mk(
      `A boat's speed in still water is ${b} km/h and the current flows at ${s} km/h. It goes to a place and comes back in ${qstr(T)} hours in total. How far is the place?`,
      { answer: `${d} km`, wrong: o.wrong.map((w) => `${w} km`) },
      4,
      false,
      "Total time = d/(b + s) + d/(b − s) = 2bd/(b² − s²); solve for d.",
      `d/${b + s} + d/${b - s} = ${qstr(T)} → d × ${frac(2 * b, b * b - s * s)} = ${qstr(T)} → d = ${d} km.`,
      ["Ignoring the current and using the still-water speed both ways."],
    );
  }
  const o = textOpts(hrs(T), [hrs(q(2 * d, b)), hrs(q(d, b - s)), hrs(qadd(q(d, b + s), q(d, b)))]);
  return mk(
    `A motorboat travels at ${b} km/h in still water. The river flows at ${s} km/h. How long will it take to go ${d} km downstream and come back?`,
    o,
    4,
    true,
    "Time = d/(b + s) downstream + d/(b − s) upstream; the round trip always takes longer than in still water.",
    `${d}/${b + s} + ${d}/${b - s} = ${qstr(T)} hours.`,
    ["Assuming the current's help and hindrance cancel out."],
  );
};

const race: Template = (r) => {
  const D = r.pick([100, 200, 400, 500, 1000]);
  const x = r.pick([D / 10, D / 20, D / 25, D / 5, D / 4]);
  const y = r.pick([D / 10, D / 20, D / 25, D / 5, D / 4]);
  const ans = D - ((D - x) * (D - y)) / D;
  if (!isInt(ans * 10)) return null;
  const o = numOpts(ans, [x + y, Math.max(x, y) * 2 === ans ? x + y + 5 : Math.max(x, y) * 2, ans + 5]);
  return mk(
    `In a ${D} m race, A beats B by ${num(x)} m and B beats C by ${num(y)} m. By how many metres does A beat C?`,
    { answer: `${num(ans)} m`, wrong: o.wrong.map((w) => `${w} m`) },
    4,
    false,
    "Chain the speed ratios: when A runs D, B runs D − x; C runs (D − y)/D of whatever B runs.",
    `When A finishes ${D} m, B has run ${num(D - x)} m. C runs ${num(D - y)}/${D} of B's distance: ${num(D - x)} × ${num((D - y) / D)} = ${num(D - ans)} m. A beats C by ${D} − ${num(D - ans)} = ${num(ans)} m.`,
    ["Simply adding the two margins."],
  );
};

// =================================================================== Permutations and Combinations

const choose: Template = (r) => {
  const n = r.int(6, 15);
  const k = r.int(2, Math.min(5, n - 2));
  const ctx = r.pick([
    [`a team of ${k} be selected from ${n} players`, "players"],
    [`${k} books be chosen from a shelf of ${n} different books`, "books"],
    [`a committee of ${k} be formed from ${n} people`, "people"],
    [`${k} toppings be picked from ${n} available toppings`, "toppings"],
  ]);
  const o = numOpts(nCr(n, k), [nPr(n, k), nCr(n, k - 1) === nCr(n, k) ? nCr(n, k) * 2 : nCr(n, k - 1), n * k]);
  return mk(
    `In how many ways can ${ctx[0]}?`,
    o,
    1,
    true,
    "Selection where order does not matter: C(n, r) = n! / (r!(n − r)!).",
    `Order doesn't matter, so C(${n}, ${k}) = ${nPr(n, k)} / ${k}! = ${nPr(n, k)} / ${fact(k)} = ${nCr(n, k)}.`,
    ["Using permutations P(n, r), which counts ordered arrangements."],
  );
};

const committee: Template = (r) => {
  const m = r.int(4, 9);
  const w = r.int(3, 8);
  const k = r.int(3, 6);
  const j = r.int(1, Math.min(w, k - 1));
  if (k - j > m) return null;
  const ans = nCr(w, j) * nCr(m, k - j);
  const o = numOpts(ans, [nCr(w, j) + nCr(m, k - j), nCr(m + w, k), nPr(w, j) * nPr(m, k - j)]);
  return mk(
    `A committee of ${k} is to be formed from ${m} men and ${w} women. In how many ways can this be done if the committee must have exactly ${j} wom${j === 1 ? "an" : "en"}?`,
    o,
    2,
    true,
    "Independent choices multiply: choose the women and choose the men, then multiply.",
    `Women: C(${w}, ${j}) = ${nCr(w, j)}. Men: C(${m}, ${k - j}) = ${nCr(m, k - j)}. Total = ${nCr(w, j)} × ${nCr(m, k - j)} = ${ans}.`,
    ["Adding the two counts instead of multiplying.", "Ignoring the constraint and using C(m + w, k)."],
  );
};

const atLeast: Template = (r) => {
  const m = r.int(4, 9);
  const w = r.int(2, 7);
  const k = r.int(3, Math.min(6, m));
  const ans = nCr(m + w, k) - nCr(m, k);
  const o = numOpts(ans, [w * nCr(m + w - 1, k - 1), nCr(m + w, k), nCr(w, 1) * nCr(m, k - 1)]);
  return mk(
    `From ${m} boys and ${w} girls, a group of ${k} is to be chosen with at least one girl. In how many ways can this be done?`,
    o,
    3,
    true,
    "'At least one' = total selections − selections with none.",
    `Total = C(${m + w}, ${k}) = ${nCr(m + w, k)}. With no girl = C(${m}, ${k}) = ${nCr(m, k)}. At least one girl = ${ans}.`,
    ["Fixing one girl and choosing the rest freely, which counts some groups more than once."],
  );
};

const WORDS = ["BALLOON", "COFFEE", "PEPPER", "LETTER", "SUCCESS", "TOMATO", "BANANA", "PUZZLE", "CHEESE", "COOKIE", "ACCESS", "GOOGOL", "BUBBLE", "MAMMAL", "TATTOO", "ENGINEER", "COMMITTEE", "ASSASSIN", "STATISTICS", "ALLAHABAD", "CALCUTTA", "MISSISSIPPI", "PARALLEL", "BOOKKEEPER", "DAZZLE", "HAPPY", "ARRANGE", "ELEVEN", "INDIA", "AMAZON", "ORANGE", "PENCIL", "GARDEN", "MOTHER", "SCHOOL", "DELHI", "TRIANGLE", "EQUATION", "MANGO", "BHOPAL"];
const counts = (w: string) => {
  const m = new Map<string, number>();
  for (const c of w) m.set(c, (m.get(c) ?? 0) + 1);
  return m;
};
const multinom = (w: string) => [...counts(w).values()].reduce((a, c) => a / fact(c), fact(w.length));
const wordArr: Template = (r) => {
  const w = r.pick(WORDS.filter((x) => x.length <= 9 && x !== "LEVEL" && [...counts(x).values()].some((c) => c > 1)));
  const reps = [...counts(w).entries()].filter(([, c]) => c > 1);
  const ans = multinom(w);
  const o = numOpts(ans, [fact(w.length), fact(w.length) / fact(reps[0][1]), ans * 2, fact(w.length - 1)]);
  return mk(
    `In how many distinct ways can the letters of the word ${w} be arranged?`,
    o,
    2,
    true,
    "Arrangements of n letters with repeats = n! / (p! q! …) for letters repeated p, q, … times.",
    `${w} has ${w.length} letters with ${reps.map(([c, k]) => `${c} × ${k}`).join(", ")}. Arrangements = ${w.length}! / (${reps.map(([, k]) => `${k}!`).join(" × ")}) = ${num(fact(w.length))} / ${reps.reduce((a, [, k]) => a * fact(k), 1)} = ${num(ans)}.`,
    ["Using n! and forgetting to divide by the repeated letters' factorials.", "Dividing for only one of the repeated letters."],
  );
};

const VOWELS = new Set(["A", "E", "I", "O", "U"]);
const vowelsTogether: Template = (r) => {
  const w = r.pick(["DETAIL", "LEADING", "ORANGE", "PENCIL", "GARDEN", "MOTHER", "TRIANGLE", "EQUATION", "SOFTWARE", "CORPORATION", "FIGHTER", "OPTICAL", "DAUGHTER", "PAINTER", "MONDAY", "STAPLER", "ENGLISH", "COUNTRY", "SPEAKING", "PLANET"]);
  const vs = [...w].filter((c) => VOWELS.has(c)).join("");
  const cs = [...w].filter((c) => !VOWELS.has(c)).join("");
  if (vs.length < 2 || cs.length < 2 || w.length > 9) return null;
  const ans = multinom(cs + "#") * multinom(vs);
  const total = multinom(w);
  const mode = r.pick(["together", "together", "not"]);
  const val = mode === "together" ? ans : total - ans;
  const o = numOpts(val, mode === "together" ? [fact(cs.length + 1) * fact(vs.length), multinom(cs + "#"), total, fact(cs.length) * fact(vs.length)] : [total, ans, fact(cs.length) * fact(vs.length)]);
  return mk(
    mode === "together"
      ? `In how many ways can the letters of the word ${w} be arranged so that the vowels always come together?`
      : `In how many arrangements of the letters of ${w} are the vowels NOT all together?`,
    o,
    3,
    true,
    "Tie the vowels into one block: arrange (consonants + 1 block), then arrange the vowels inside the block; divide by repeats in each group.",
    `Vowels ${vs.split("").join(", ")}; consonants ${cs.split("").join(", ")}. Block + ${cs.length} consonants = ${cs.length + 1} units: ${num(multinom(cs + "#"))} ways; vowels inside: ${num(multinom(vs))}. Together = ${num(ans)}.${mode === "not" ? ` Total arrangements = ${num(total)}, so not together = ${num(total)} − ${num(ans)} = ${num(val)}.` : ""}`,
    ["Forgetting to arrange the vowels within their block.", "Ignoring repeated letters."],
  );
};

const circularArr: Template = (r) => {
  const n = r.int(5, 10);
  const garland = r.chance(0.4);
  const ans = garland ? fact(n - 1) / 2 : fact(n - 1);
  const o = numOpts(ans, [fact(n), garland ? fact(n - 1) : fact(n - 1) / 2, fact(n - 2)]);
  return mk(
    garland
      ? `In how many distinct ways can ${n} different beads be strung into a necklace (clockwise and anticlockwise arrangements look the same)?`
      : `In how many ways can ${n} people be seated around a round table (only relative positions matter)?`,
    o,
    garland ? 2 : 1,
    !garland,
    "Circular arrangements of n distinct objects = (n − 1)!; if clockwise and anticlockwise are identical (necklace, garland) divide by 2.",
    garland ? `(${n} − 1)!/2 = ${num(fact(n - 1))}/2 = ${num(ans)}.` : `Fix one person to remove rotations; arrange the remaining ${n - 1}: (${n} − 1)! = ${num(ans)}.`,
    ["Using n!, which counts rotations of the same seating as different."],
  );
};

const digits: Template = (r) => {
  const hasZero = r.chance(0.5);
  const pool = r.pickN([1, 2, 3, 4, 5, 6, 7, 8, 9], r.int(4, 6));
  if (hasZero) pool.push(0);
  pool.sort();
  const k = r.int(3, 4);
  const cond = r.pick(["even", "odd", "div5", "any", "gt"]);
  const thr = cond === "gt" ? pool.filter((d) => d > 0)[1] * 10 ** (k - 1) : 0;
  let count = 0;
  let naive = 0;
  const rec = (sofar: number[]) => {
    if (sofar.length === k) {
      const nval = Number(sofar.join(""));
      const okC = cond === "even" ? nval % 2 === 0 : cond === "odd" ? nval % 2 === 1 : cond === "div5" ? nval % 5 === 0 : cond === "gt" ? nval > thr : true;
      if (okC) {
        naive++;
        if (sofar[0] !== 0) count++;
      }
      return;
    }
    for (const d of pool) if (!sofar.includes(d)) rec([...sofar, d]);
  };
  rec([]);
  if (count < 4) return null;
  const desc = cond === "even" ? "even " : cond === "odd" ? "odd " : cond === "div5" ? "" : "";
  const tail = cond === "div5" ? " that are divisible by 5" : cond === "gt" ? ` that are greater than ${num(thr)}` : "";
  const o = numOpts(count, [naive, nPr(pool.length, k), count + nPr(pool.length - 2, k - 2)].filter((x) => x > 0));
  return mk(
    `How many ${k}-digit ${desc}numbers${tail} can be formed using the digits ${pool.join(", ")} if no digit is repeated?`,
    o,
    3,
    true,
    "Fill the restricted places first (last digit for even/odd/÷5, first digit for 'greater than' and for excluding a leading 0), then the rest.",
    `Fixing the constrained place first and filling the remaining places from the unused digits${hasZero ? " (the first digit cannot be 0)" : ""} gives ${count} numbers. Without the constraint the count would be P(${pool.length}, ${k}) = ${nPr(pool.length, k)}.`,
    hasZero ? ["Allowing 0 as the leading digit.", "Filling places left to right without handling the restricted place first."] : ["Filling the unrestricted places first and getting stuck on the last one."],
  );
};

const handshakes: Template = (r) => {
  const n = r.int(6, 25);
  const mode = r.pick(["hand", "diag", "match"]);
  if (mode === "diag") {
    const ans = (n * (n - 3)) / 2;
    const o = numOpts(ans, [nCr(n, 2), n * (n - 3), nCr(n, 2) - n + 1]);
    return mk(`How many diagonals does a convex polygon with ${n} sides have?`, o, 2, false, "Diagonals of an n-gon = C(n, 2) − n = n(n − 3)/2 (all vertex pairs minus the sides).", `C(${n}, 2) = ${nCr(n, 2)} vertex pairs, of which ${n} are sides. Diagonals = ${nCr(n, 2)} − ${n} = ${ans}.`, ["Forgetting to subtract the sides."]);
  }
  const ans = nCr(n, 2);
  const o = numOpts(ans, [n * (n - 1), n * (n - 1) - 1, nCr(n, 2) - n]);
  return mk(
    mode === "hand" ? `At a meeting, each of ${n} people shakes hands with every other person exactly once. How many handshakes take place?` : `In a tournament of ${n} teams, every team plays every other team exactly once. How many matches are played?`,
    o,
    1,
    true,
    "Each handshake or match is an unordered pair: C(n, 2) = n(n − 1)/2.",
    `C(${n}, 2) = ${n} × ${n - 1}/2 = ${ans}.`,
    ["Using n(n − 1), which counts each pair twice."],
  );
};

const togetherRow: Template = (r) => {
  const n = r.int(5, 9);
  const mode = r.pick(["together", "apart"]);
  const tog = 2 * fact(n - 1);
  const ans = mode === "together" ? tog : fact(n) - tog;
  const o = numOpts(ans, [mode === "together" ? fact(n - 1) : fact(n) - fact(n - 1), fact(n), mode === "together" ? fact(n) - tog : tog]);
  const [A, B] = names(r, 2);
  return mk(
    mode === "together" ? `In how many ways can ${n} people stand in a row if ${A} and ${B} must always stand next to each other?` : `In how many ways can ${n} people stand in a row if ${A} and ${B} must never stand next to each other?`,
    o,
    mode === "together" ? 2 : 3,
    true,
    "Together: treat the pair as one unit → (n − 1)! × 2!. Never together = total n! − together.",
    `Together: (${n} − 1)! × 2 = ${num(fact(n - 1))} × 2 = ${num(tog)}.${mode === "apart" ? ` Never together = ${num(fact(n))} − ${num(tog)} = ${num(ans)}.` : ""}`,
    ["Forgetting the 2! for the pair's internal order."],
  );
};

const triangles: Template = (r) => {
  const n = r.int(8, 15);
  const k = r.int(3, 6);
  const mode = r.pick(["tri", "line"]);
  const ans = mode === "tri" ? nCr(n, 3) - nCr(k, 3) : nCr(n, 2) - nCr(k, 2) + 1;
  const o = numOpts(ans, mode === "tri" ? [nCr(n, 3), nCr(n - k, 3), nCr(n, 3) - k] : [nCr(n, 2), nCr(n, 2) - nCr(k, 2), nCr(n, 2) - k + 1]);
  return mk(
    `There are ${n} points in a plane, of which exactly ${k} lie on one straight line; no other three are collinear. How many ${mode === "tri" ? "triangles" : "distinct straight lines"} can be formed using these points?`,
    o,
    4,
    false,
    mode === "tri" ? "Triangles = C(n, 3) − C(k, 3): any 3 collinear points fail to form a triangle." : "Lines = C(n, 2) − C(k, 2) + 1: the k collinear points give one line, not C(k, 2).",
    mode === "tri"
      ? `C(${n}, 3) = ${nCr(n, 3)} triples; C(${k}, 3) = ${nCr(k, 3)} are collinear. Triangles = ${ans}.`
      : `C(${n}, 2) = ${nCr(n, 2)} pairs; the ${k} collinear points give C(${k}, 2) = ${nCr(k, 2)} pairs but only one line. Lines = ${nCr(n, 2)} − ${nCr(k, 2)} + 1 = ${ans}.`,
    mode === "tri" ? ["Not removing the collinear triples."] : ["Forgetting to add back the one line through the collinear points."],
  );
};

// =================================================================== Probability

type Card = { r: number; s: string };
const DECK: Card[] = ["hearts", "diamonds", "clubs", "spades"].flatMap((s) => Array.from({ length: 13 }, (_, i) => ({ r: i + 1, s })));
const RANKNAME = (n: number) => (n === 1 ? "ace" : n === 11 ? "jack" : n === 12 ? "queen" : n === 13 ? "king" : String(n));
const red = (c: Card) => c.s === "hearts" || c.s === "diamonds";
const CARD_EVENTS: { label: string; f: (c: Card) => boolean }[] = [
  { label: "a king", f: (c) => c.r === 13 },
  { label: "a heart", f: (c) => c.s === "hearts" },
  { label: "a face card (jack, queen or king)", f: (c) => c.r >= 11 },
  { label: "a red card", f: (c) => red(c) },
  { label: "a black king", f: (c) => c.r === 13 && !red(c) },
  { label: "an ace", f: (c) => c.r === 1 },
  { label: "a spade", f: (c) => c.s === "spades" },
  { label: "a red face card", f: (c) => c.r >= 11 && red(c) },
  { label: "a number card from 2 to 10", f: (c) => c.r >= 2 && c.r <= 10 },
  { label: "a queen", f: (c) => c.r === 12 },
  { label: "a club", f: (c) => c.s === "clubs" },
  { label: "a black card", f: (c) => !red(c) },
];
const cards: Template = (r) => {
  const two = r.chance(0.6);
  const [e1, e2] = r.pickN(CARD_EVENTS, 2);
  const f = two ? (c: Card) => e1.f(c) || e2.f(c) : e1.f;
  const n = DECK.filter(f).length;
  const n1 = DECK.filter(e1.f).length;
  const n2 = DECK.filter(e2.f).length;
  const both = DECK.filter((c) => e1.f(c) && e2.f(c)).length;
  if (two && (both === n1 || both === n2)) return null;
  const o = fracOpts([n, 52], two ? [[n1 + n2, 52], [both, 52], [52 - n, 52]] : [[n, 13], [52 - n, 52], [n, 26]]);
  return mk(
    two ? `A card is drawn at random from a well-shuffled pack of 52 cards. What is the probability that it is ${e1.label} or ${e2.label}?` : `One card is drawn at random from a standard pack of 52 playing cards. What is the probability that it is ${e1.label}?`,
    o,
    two ? 2 : 1,
    true,
    "P(E) = favourable outcomes / total outcomes; for 'A or B' use P(A) + P(B) − P(A and B) so overlapping cards are not counted twice.",
    two ? `${cap1(e1.label)}: ${n1} cards; ${e2.label}: ${n2}; both: ${both}. Favourable = ${n1} + ${n2} − ${both} = ${n}. P = ${n}/52 = ${frac(n, 52)}.` : `There are ${n} such cards in 52, so P = ${n}/52 = ${frac(n, 52)}.`,
    two ? ["Adding the two counts without removing the cards that are in both."] : ["Using 13 (one suit) as the total instead of 52."],
  );
};

const DICE_EVENTS: { label: string; f: (a: number, b: number) => boolean }[] = [
  ...[5, 6, 7, 9, 10].map((k) => ({ label: `the sum is ${k}`, f: (a: number, b: number) => a + b === k })),
  ...[4, 5, 9].map((k) => ({ label: `the sum is at most ${k}`, f: (a: number, b: number) => a + b <= k })),
  { label: "the sum is a prime number", f: (a, b) => [2, 3, 5, 7, 11].includes(a + b) },
  { label: "the sum is a multiple of 3", f: (a, b) => (a + b) % 3 === 0 },
  { label: "the sum is a multiple of 4", f: (a, b) => (a + b) % 4 === 0 },
  { label: "the product of the numbers is even", f: (a, b) => (a * b) % 2 === 0 },
  { label: "both dice show the same number", f: (a, b) => a === b },
  { label: "the two numbers differ by 2", f: (a, b) => Math.abs(a - b) === 2 },
  { label: "at least one die shows a 6", f: (a, b) => a === 6 || b === 6 },
  { label: "the product of the numbers is a perfect square", f: (a, b) => Number.isInteger(Math.sqrt(a * b)) },
  { label: "the sum is greater than 8", f: (a, b) => a + b > 8 },
];
const PAIRS = Array.from({ length: 36 }, (_, i) => [fl(i / 6) + 1, (i % 6) + 1] as [number, number]);
const dice: Template = (r) => {
  const e = r.pick(DICE_EVENTS);
  const n = PAIRS.filter(([a, b]) => e.f(a, b)).length;
  const o = fracOpts([n, 36], [[n, 11 * 3], [36 - n, 36], [n + 1, 36], [Math.max(1, n - 1), 36]].filter(([a, b]) => a <= b) as [number, number][]);
  return mk(
    `Two fair dice are thrown together. What is the probability that ${e.label}?`,
    o,
    2,
    true,
    "Two dice have 36 equally likely ordered outcomes; count the favourable ordered pairs.",
    `Listing ordered pairs (first die, second die), ${n} of the 36 satisfy "${e.label}". P = ${n}/36 = ${frac(n, 36)}.`,
    ["Counting (2, 5) and (5, 2) as one outcome.", "Treating the 11 possible sums as equally likely."],
  );
};

const balls: Template = (r) => {
  const cols = ["red", "blue", "green", "white", "black", "yellow"];
  const [c1, c2, c3] = r.pickN(cols, 3);
  const [n1, n2, n3] = [r.int(2, 8), r.int(2, 7), r.int(1, 6)];
  const N = n1 + n2 + n3;
  const mode = r.pick(["both1", "one each", "none3", "same"]);
  const tot = nCr(N, 2);
  let fav: number;
  let label: string;
  let wrongs: [number, number][];
  if (mode === "both1") {
    fav = nCr(n1, 2);
    label = `both are ${c1}`;
    wrongs = [[n1 * n1, N * N], [n1, N], [nCr(n1, 2), nCr(N, 2) * 2]];
  } else if (mode === "one each") {
    fav = n1 * n2;
    label = `one is ${c1} and the other is ${c2}`;
    wrongs = [[n1 * n2, N * N], [n1 + n2, tot], [nCr(n1, 1) * nCr(n2, 1), 2 * tot]];
  } else if (mode === "none3") {
    fav = nCr(n1 + n2, 2);
    label = `neither is ${c3}`;
    wrongs = [[n1 + n2, N], [tot - fav, tot], [nCr(n3, 2) || 1, tot]];
  } else {
    fav = nCr(n1, 2) + nCr(n2, 2) + nCr(n3, 2);
    label = "both are of the same colour";
    wrongs = [[nCr(n1, 2), tot], [tot - fav, tot], [3, N]];
  }
  if (!fav) return null;
  const o = fracOpts([fav, tot], wrongs.filter(([a, b]) => a <= b));
  return mk(
    `A bag contains ${n1} ${c1}, ${n2} ${c2} and ${n3} ${c3} balls. Two balls are drawn at random without replacement. What is the probability that ${label}?`,
    o,
    mode === "same" ? 3 : 2,
    true,
    "Drawing several balls at once: P = (ways to choose the favourable balls) / C(total, number drawn).",
    `Total ways = C(${N}, 2) = ${tot}. Favourable = ${mode === "both1" ? `C(${n1}, 2) = ${fav}` : mode === "one each" ? `${n1} × ${n2} = ${fav}` : mode === "none3" ? `C(${n1 + n2}, 2) = ${fav}` : `C(${n1},2) + C(${n2},2) + C(${n3},2) = ${fav}`}. P = ${fav}/${tot} = ${frac(fav, tot)}.`,
    ["Treating the draws as with replacement.", "Mixing ordered counts in the numerator with unordered counts in the denominator."],
  );
};

const coinsProb: Template = (r) => {
  const n = r.int(3, 6);
  const k = r.int(1, n - 1);
  const atl = r.chance(0.4);
  if (n === 3 && atl && k === 1) return null;
  let fav = 0;
  for (let j = atl ? k : k; j <= (atl ? n : k); j++) fav += nCr(n, j);
  const tot = 2 ** n;
  const o = fracOpts([fav, tot], [[nCr(n, k), tot], [k, n], [tot - fav, tot], [fav, 2 * n]].filter(([a, b]) => a <= b && a > 0) as [number, number][]);
  return mk(
    `${n} fair coins are tossed together. What is the probability of getting ${atl ? "at least" : "exactly"} ${k} head${k === 1 ? "" : "s"}?`,
    o,
    atl ? 3 : 2,
    false,
    "n coins give 2^n equally likely outcomes; exactly k heads occur in C(n, k) of them.",
    atl
      ? `Favourable = ${Array.from({ length: n - k + 1 }, (_, i) => `C(${n},${k + i})`).join(" + ")} = ${fav}; total = 2^${n} = ${tot}. P = ${frac(fav, tot)}.`
      : `Favourable = C(${n}, ${k}) = ${fav}; total = 2^${n} = ${tot}. P = ${frac(fav, tot)}.`,
    ["Taking k/n as the probability.", "Using 2n instead of 2^n outcomes."],
  );
};

const independent: Template = (r) => {
  const a = q(r.int(1, 4), r.int(2, 6));
  const b = q(r.int(1, 4), r.int(2, 7));
  if (qval(a) >= 1 || qval(b) >= 1) return null;
  const mode = r.pick(["solved", "exactly one", "neither"]);
  const na = qsub(q(1), a);
  const nb = qsub(q(1), b);
  const ans = mode === "solved" ? qsub(q(1), qmul(na, nb)) : mode === "exactly one" ? qadd(qmul(a, nb), qmul(b, na)) : qmul(na, nb);
  const [A, B] = names(r, 2);
  const s = (x: Q) => frac(x[0], x[1]);
  const o = fracOpts([ans[0], ans[1]], [qadd(a, b), qmul(a, b), qsub(q(1), qmul(a, b)), qmul(na, nb)].map((x) => [x[0], x[1]] as [number, number]));
  return mk(
    mode === "solved"
      ? `The probability that ${A} solves a problem is ${s(a)} and that ${B} solves it is ${s(b)}. If both try independently, what is the probability that the problem is solved?`
      : mode === "exactly one"
        ? `${A} hits a target with probability ${s(a)} and ${B} with probability ${s(b)}, independently. What is the probability that exactly one of them hits it?`
        : `The chances that ${A} and ${B} pass an exam are ${s(a)} and ${s(b)}, independently. What is the probability that neither passes?`,
    o,
    3,
    true,
    "For independent events multiply probabilities; P(at least one) = 1 − P(neither).",
    mode === "solved"
      ? `P(neither) = ${s(na)} × ${s(nb)} = ${s(qmul(na, nb))}. P(solved) = 1 − ${s(qmul(na, nb))} = ${s(ans)}.`
      : mode === "exactly one"
        ? `P = ${s(a)} × ${s(nb)} + ${s(b)} × ${s(na)} = ${s(qmul(a, nb))} + ${s(qmul(b, na))} = ${s(ans)}.`
        : `P = (1 − ${s(a)}) × (1 − ${s(b)}) = ${s(na)} × ${s(nb)} = ${s(ans)}.`,
    ["Adding the probabilities of events that can both happen.", "Multiplying the success probabilities when the question asks for at least one."],
  );
};

const divisibleProb: Template = (r) => {
  const N = r.pick([20, 30, 40, 50, 60, 100, 120]);
  const a = r.int(2, 7);
  const b = r.int(3, 11);
  if (a >= b || b % a === 0) return null;
  const fav = fl(N / a) + fl(N / b) - fl(N / lcm(a, b));
  const o = fracOpts([fav, N], [[fl(N / a) + fl(N / b), N], [fl(N / lcm(a, b)), N], [N - fav, N]]);
  return mk(
    `A number is picked at random from 1 to ${N}. What is the probability that it is divisible by ${a} or ${b}?`,
    o,
    2,
    false,
    "Count with inclusion–exclusion (multiples of a + multiples of b − multiples of LCM), then divide by the total.",
    `Multiples of ${a}: ${fl(N / a)}; of ${b}: ${fl(N / b)}; of both (LCM ${lcm(a, b)}): ${fl(N / lcm(a, b))}. Favourable = ${fav}. P = ${fav}/${N} = ${frac(fav, N)}.`,
    ["Counting the common multiples twice."],
  );
};

const odds: Template = (r) => {
  const p = r.int(1, 9);
  const qq = r.int(2, 11);
  if (gcd(p, qq) !== 1 || p === qq) return null;
  const favour = r.chance(0.5);
  const ans: [number, number] = favour ? [p, p + qq] : [qq, p + qq];
  const o = fracOpts(ans, [[Math.min(p, qq), Math.max(p, qq)], favour ? [qq, p + qq] : [p, p + qq], [p, p + qq + 1]]);
  return mk(
    `The odds ${favour ? "in favour of" : "against"} an event are ${p} : ${qq}. What is the probability that the event ${favour ? "occurs" : "occurs"}?`,
    o,
    1,
    false,
    "Odds in favour a : b means P(event) = a/(a + b); odds against a : b means P(event) = b/(a + b).",
    favour ? `P = ${p}/(${p} + ${qq}) = ${frac(p, p + qq)}.` : `Odds against ${p} : ${qq} means ${p} unfavourable to ${qq} favourable, so P = ${qq}/${p + qq} = ${frac(qq, p + qq)}.`,
    ["Reading the odds ratio directly as a probability."],
  );
};

const cardsTwo: Template = (r) => {
  const mode = r.pick(["kings", "red", "kq", "hearts", "face"]);
  const tot = nCr(52, 2);
  const fav = mode === "kings" ? nCr(4, 2) : mode === "red" ? nCr(26, 2) : mode === "kq" ? 16 : mode === "hearts" ? nCr(13, 2) : nCr(12, 2);
  const label = mode === "kings" ? "both are kings" : mode === "red" ? "both are red" : mode === "kq" ? "one is a king and the other is a queen" : mode === "hearts" ? "both are hearts" : "both are face cards";
  const single = mode === "kings" ? 4 : mode === "red" ? 26 : mode === "kq" ? 4 : mode === "hearts" ? 13 : 12;
  const o = fracOpts([fav, tot], [[single * single, 52 * 52], [single, 52], [2 * fav, tot], [fav, 52 * 52]].filter(([a, b]) => a <= b) as [number, number][]);
  return mk(
    `Two cards are drawn together at random from a pack of 52 cards. What is the probability that ${label}?`,
    o,
    3,
    false,
    "Drawing cards together is selection without replacement: P = favourable C(…) / C(52, 2).",
    `Total = C(52, 2) = ${tot}. Favourable = ${mode === "kq" ? "4 × 4 = 16" : `C(${single}, 2) = ${fav}`}. P = ${fav}/${tot} = ${frac(fav, tot)}.`,
    ["Squaring the single-card probability (that assumes replacement)."],
  );
};

const conditional: Template = (r) => {
  const conds: { label: string; f: (a: number, b: number) => boolean }[] = [
    { label: "the sum is even", f: (a, b) => (a + b) % 2 === 0 },
    { label: "the sum is at least 8", f: (a, b) => a + b >= 8 },
    { label: "the sum is greater than 9", f: (a, b) => a + b > 9 },
    { label: "at least one die shows a 5", f: (a, b) => a === 5 || b === 5 },
    { label: "the sum is a multiple of 3", f: (a, b) => (a + b) % 3 === 0 },
  ];
  const evs: { label: string; f: (a: number, b: number) => boolean }[] = [
    { label: "both dice show the same number", f: (a, b) => a === b },
    { label: "at least one die shows a 6", f: (a, b) => a === 6 || b === 6 },
    { label: "the sum is exactly 10", f: (a, b) => a + b === 10 },
    { label: "both numbers are odd", f: (a, b) => a % 2 === 1 && b % 2 === 1 },
  ];
  const c = r.pick(conds);
  const e = r.pick(evs);
  const given = PAIRS.filter(([a, b]) => c.f(a, b));
  const both = given.filter(([a, b]) => e.f(a, b)).length;
  const pe = PAIRS.filter(([a, b]) => e.f(a, b)).length;
  if (!both || both === given.length) return null;
  const o = fracOpts([both, given.length], [[both, 36], [pe, 36], [given.length - both, given.length]]);
  return mk(
    `Two fair dice are thrown. Given that ${c.label}, what is the probability that ${e.label}?`,
    o,
    4,
    false,
    "Conditional probability P(E | C) = P(E and C) / P(C): restrict the sample space to the outcomes where C holds.",
    `Outcomes where ${c.label}: ${given.length}. Of these, ${both} also satisfy "${e.label}". P = ${both}/${given.length} = ${frac(both, given.length)}.`,
    ["Dividing by 36 instead of by the size of the restricted sample space."],
  );
};

const committeeProb: Template = (r) => {
  const m = r.int(4, 8);
  const w = r.int(3, 7);
  const k = r.int(3, 4);
  const mode = r.pick(["atleast1", "exactly"]);
  const tot = nCr(m + w, k);
  const j = r.int(1, Math.min(w, k - 1));
  const fav = mode === "atleast1" ? tot - nCr(m, k) : nCr(w, j) * nCr(m, k - j);
  const o = fracOpts([fav, tot], [[nCr(m, k), tot], [w, m + w], [mode === "atleast1" ? w * nCr(m + w - 1, k - 1) : nCr(w, j), tot]].filter(([a, b]) => a <= b) as [number, number][]);
  return mk(
    `A group of ${k} is chosen at random from ${m} men and ${w} women. What is the probability that the group contains ${mode === "atleast1" ? "at least one woman" : `exactly ${j} wom${j === 1 ? "an" : "en"}`}?`,
    o,
    4,
    false,
    "P = favourable selections / all selections, with each counted by combinations; 'at least one' is easiest by complement.",
    mode === "atleast1"
      ? `All groups: C(${m + w}, ${k}) = ${tot}. All-men groups: C(${m}, ${k}) = ${nCr(m, k)}. P = 1 − ${nCr(m, k)}/${tot} = ${frac(fav, tot)}.`
      : `Favourable = C(${w}, ${j}) × C(${m}, ${k - j}) = ${fav}; total = C(${m + w}, ${k}) = ${tot}. P = ${frac(fav, tot)}.`,
    ["Using the proportion of women in the pool as the answer."],
  );
};

const leap53: Template = (r) => {
  const leap = r.chance(0.5);
  const day = r.pick(["Sundays", "Mondays", "Fridays", "Saturdays", "Wednesdays"]);
  const ans: [number, number] = leap ? [2, 7] : [1, 7];
  const o = fracOpts(ans, [leap ? [1, 7] : [2, 7], [1, 52], [3, 7], [53, 366]]);
  return mk(
    `What is the probability that a randomly chosen ${leap ? "leap" : "non-leap"} year has 53 ${day}?`,
    o,
    3,
    false,
    "A year has 52 full weeks plus 1 extra day (non-leap) or 2 extra days (leap); 53 of a weekday needs that weekday among the extra days.",
    leap
      ? "366 = 52 × 7 + 2. The 2 extra consecutive days are one of 7 equally likely pairs (Sun–Mon, Mon–Tue, …); 2 of them contain the given day, so P = 2/7."
      : "365 = 52 × 7 + 1. The single extra day is any of 7 weekdays, so P = 1/7.",
  );
};

// =================================================================== plan

const plan: Plan[] = [
  {
    subtopic: S.NUM,
    specs: [
      { t: unitDigit, n: 4 },
      { t: unitDigitProduct, n: 2 },
      { t: trailingZeros, n: 3 },
      { t: remainderPow, n: 2 },
      { t: remainderFactor, n: 2 },
      { t: divDigit, n: 3 },
      { t: numDivisors, n: 2 },
      { t: oddEvenDivisors, n: 2 },
      { t: sumDivisors, n: 1 },
      { t: apSum, n: 2 },
      { t: inclExcl, n: 2 },
      { t: legendre, n: 1 },
      { t: legendreComposite, n: 2 },
    ],
  },
  {
    subtopic: S.HCF,
    specs: [
      { t: hcfLcmBasic, n: 4 },
      { t: productRule, n: 3 },
      { t: ratioHcf, n: 2 },
      { t: bells, n: 3 },
      { t: bellsCount, n: 1 },
      { t: greatestDivRem, n: 2 },
      { t: sameRemainder, n: 2 },
      { t: leastRemainder, n: 3 },
      { t: leastRemDivisible, n: 2 },
      { t: extremeMultiple, n: 2 },
      { t: tiles, n: 2 },
      { t: fracHcfLcm, n: 2 },
    ],
  },
  {
    subtopic: S.SIMP,
    specs: [
      { t: bodmas, n: 4 },
      { t: fractionExpr, n: 3 },
      { t: identity, n: 2 },
      { t: pctOfSum, n: 3 },
      { t: approx, n: 4 },
      { t: missingX, n: 2 },
      { t: recurring, n: 3 },
      { t: continued, n: 2 },
      { t: telescoping, n: 2 },
      { t: sqrtDec, n: 2 },
    ],
  },
  {
    subtopic: S.PCT,
    specs: [
      { t: reversePct, n: 3 },
      { t: successive, n: 4 },
      { t: consumption, n: 3 },
      { t: election, n: 3 },
      { t: compare, n: 3 },
      { t: passMarks, n: 2 },
      { t: twoYears, n: 2 },
      { t: mixWater, n: 2 },
      { t: vennPct, n: 2 },
      { t: incomeSpend, n: 2 },
      { t: pctChange, n: 2 },
    ],
  },
  {
    subtopic: S.PL,
    specs: [
      { t: plBasic, n: 3 },
      { t: markupDiscount, n: 3 },
      { t: successiveDiscount, n: 3 },
      { t: sameSP, n: 3 },
      { t: falseWeight, n: 3 },
      { t: lossToGain, n: 3 },
      { t: articleRatio, n: 2 },
      { t: cpEqProfit, n: 1 },
      { t: markTarget, n: 2 },
      { t: buyFree, n: 2 },
      { t: discountMP, n: 2 },
    ],
  },
  {
    subtopic: S.INT,
    specs: [
      { t: siBasic, n: 3 },
      { t: principalSI, n: 2 },
      { t: ciAmount, n: 4 },
      { t: ciSiDiff, n: 3 },
      { t: siMultiple, n: 3 },
      { t: halfYearly, n: 2 },
      { t: rateFromAmounts, n: 3 },
      { t: pFromA2A4, n: 2 },
      { t: splitSum, n: 2 },
      { t: varRates, n: 2 },
    ],
  },
  {
    subtopic: S.RATIO,
    specs: [
      { t: divideRatio, n: 3 },
      { t: proportional, n: 2 },
      { t: ageRatio, n: 3 },
      { t: ageSum, n: 3 },
      { t: compoundRatio, n: 2 },
      { t: ratioChange, n: 2 },
      { t: partnership, n: 3 },
      { t: coins, n: 2 },
      { t: incomes, n: 2 },
      { t: agesTwoTimes, n: 2 },
      { t: addProp, n: 2 },
    ],
  },
  {
    subtopic: S.AVG,
    specs: [
      { t: avgInclude, n: 2 },
      { t: consecutive, n: 2 },
      { t: weighted, n: 2 },
      { t: replacement, n: 3 },
      { t: batsman, n: 3 },
      { t: alligation, n: 3 },
      { t: milkWater, n: 2 },
      { t: excludeAvg, n: 2 },
      { t: replaceMilk, n: 3 },
      { t: mixtureRatio, n: 2 },
      { t: avgFamily, n: 2 },
      { t: mixMixtures, n: 2 },
    ],
  },
  {
    subtopic: S.WORK,
    specs: [
      { t: together2, n: 3 },
      { t: workFraction, n: 2 },
      { t: oneFromTogether, n: 3 },
      { t: three, n: 2 },
      { t: pipes, n: 4 },
      { t: menDays, n: 3 },
      { t: joinLeave, n: 3 },
      { t: efficiency, n: 2 },
      { t: leak, n: 2 },
      { t: wages, n: 3 },
      { t: alternate, n: 2 },
      { t: pipesClose, n: 2 },
    ],
  },
  {
    subtopic: S.TSD,
    specs: [
      { t: trainPole, n: 3 },
      { t: speedChange, n: 2 },
      { t: trainPlatform, n: 3 },
      { t: twoTrains, n: 3 },
      { t: avgSpeed, n: 3 },
      { t: meeting, n: 2 },
      { t: boats, n: 3 },
      { t: lateEarly, n: 2 },
      { t: usualTime, n: 2 },
      { t: circular, n: 2 },
      { t: roundTrip, n: 2 },
      { t: race, n: 2 },
    ],
  },
  {
    subtopic: S.PNC,
    specs: [
      { t: choose, n: 3 },
      { t: circularArr, n: 2 },
      { t: handshakes, n: 3 },
      { t: committee, n: 3 },
      { t: wordArr, n: 3 },
      { t: togetherRow, n: 3 },
      { t: atLeast, n: 3 },
      { t: vowelsTogether, n: 3 },
      { t: digits, n: 3 },
      { t: triangles, n: 2 },
    ],
  },
  {
    subtopic: S.PROB,
    specs: [
      { t: cards, n: 4 },
      { t: odds, n: 2 },
      { t: dice, n: 4 },
      { t: balls, n: 4 },
      { t: coinsProb, n: 3 },
      { t: divisibleProb, n: 2 },
      { t: independent, n: 3 },
      { t: cardsTwo, n: 3 },
      { t: leap53, n: 1 },
      { t: conditional, n: 2 },
      { t: committeeProb, n: 2 },
    ],
  },
];

let cache: Item[] | null = null;
export function quantitative(): Item[] {
  if (!cache) cache = buildItems(SLUG, plan);
  return cache.map((it) => ({ ...it, options: [...it.options], ...(it.mistakes ? { mistakes: [...it.mistakes] } : {}), ...(it.companies ? { companies: [...it.companies] } : {}) }));
}
