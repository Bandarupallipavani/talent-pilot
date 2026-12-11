import { mcq } from "./helpers";

const Q = "Quantitative";
const L = "Logical Reasoning";
const D = "Data Interpretation";
const SVC = ["service"];

const SALES = "Annual sales of Company X (₹ lakh): 2020 – 120, 2021 – 150, 2022 – 135, 2023 – 180, 2024 – 198.";
const DEPTS = "A college has 600 students: CSE 240, ECE 180, MECH 120, CIVIL 60.";

export const aptitude = [
  // ---------------- Quantitative
  mcq("apt-q-001", "aptitude", Q, "Profit & discount", 1, "A shirt marked at ₹800 is sold at a 15% discount. What is the selling price?", ["₹680", "₹720", "₹650", "₹685"], 0, {
    concept: "Selling price after discount = Marked price × (1 − discount%).",
    why: "800 × 0.85 = 680.",
    mistakes: ["Subtracting 15 instead of 15%", "Applying the discount to cost price instead of marked price"],
    tip: "Say the multiplier out loud: 'a 15% discount means I pay 85%, so 0.85 × 800 = 680'.",
    companies: SVC,
  }),
  mcq("apt-q-002", "aptitude", Q, "Averages", 1, "The average of 5 numbers is 20. When one number is removed, the average of the rest becomes 18. Which number was removed?", ["28", "22", "20", "30"], 0, {
    concept: "Sum = average × count. Work with totals, not averages.",
    why: "Total = 5 × 20 = 100. Remaining total = 4 × 18 = 72. Removed = 100 − 72 = 28.",
    mistakes: ["Taking the difference of the averages (2) as the answer", "Using 5 instead of 4 for the new count"],
    tip: "Convert averages to totals first — it makes every averages question a subtraction.",
    companies: SVC,
  }),
  mcq("apt-q-003", "aptitude", Q, "Time, speed & distance", 1, "A 150 m long train passes a pole in 10 seconds. What is its speed in km/h?", ["54 km/h", "15 km/h", "45 km/h", "60 km/h"], 0, {
    concept: "Passing a pole covers the train's own length. m/s × 18/5 = km/h.",
    why: "150 / 10 = 15 m/s; 15 × 18/5 = 54 km/h.",
    mistakes: ["Forgetting to convert m/s to km/h", "Multiplying by 5/18 instead of 18/5"],
    companies: SVC,
  }),
  mcq("apt-q-004", "aptitude", Q, "Time & work", 2, "A can finish a job in 12 days and B in 18 days. Working together, how long will they take?", ["7.2 days", "7.5 days", "6 days", "15 days"], 0, {
    concept: "Add work rates (fraction of job per day), then invert.",
    why: "1/12 + 1/18 = 3/36 + 2/36 = 5/36 per day → 36/5 = 7.2 days.",
    mistakes: ["Averaging the days (15)", "Adding the days"],
    tip: "Using the LCM (36 units of work) makes it mental math: A does 3 units/day, B 2 units/day.",
    companies: SVC,
  }),
  mcq("apt-q-005", "aptitude", Q, "Percentages", 2, "The price of sugar rises by 25%. By what percentage must a family cut consumption to keep spending unchanged?", ["20%", "25%", "22.5%", "18%"], 0, {
    concept: "Reduction needed = r / (100 + r) × 100.",
    why: "25 / 125 × 100 = 20%.",
    mistakes: ["Answering 25% — percentages are not symmetric"],
    companies: SVC,
  }),
  mcq("apt-q-006", "aptitude", Q, "Ratios & ages", 2, "The ratio of the present ages of A and B is 3 : 5. After 6 years it will be 2 : 3. What is A's present age?", ["18 years", "12 years", "24 years", "30 years"], 0, {
    concept: "Model ages as 3x and 5x, add the years to both, then solve.",
    why: "(3x + 6)/(5x + 6) = 2/3 → 9x + 18 = 10x + 12 → x = 6, so A = 18.",
    mistakes: ["Adding 6 to only one side of the ratio"],
  }),
  mcq("apt-q-007", "aptitude", Q, "Interest", 2, "What is the difference between compound and simple interest on ₹10,000 at 10% per annum for 2 years?", ["₹100", "₹110", "₹200", "₹121"], 0, {
    concept: "For 2 years, CI − SI = P × (r/100)².",
    why: "10,000 × 0.01 = 100. (CI = 2,100, SI = 2,000.)",
    mistakes: ["Computing CI but reporting it instead of the difference"],
    tip: "Quote the shortcut P(r/100)² and verify with the long method if time allows.",
    companies: SVC,
  }),
  mcq("apt-q-008", "aptitude", Q, "Probability", 2, "Three fair coins are tossed. What is the probability of getting at least one head?", ["7/8", "1/2", "3/8", "1/8"], 0, {
    concept: "'At least one' = 1 − P(none).",
    why: "P(no heads) = (1/2)³ = 1/8, so 1 − 1/8 = 7/8.",
    mistakes: ["Counting only exactly-one-head outcomes (3/8)"],
  }),
  mcq("apt-q-009", "aptitude", Q, "Probability", 3, "Two dice are thrown. What is the probability that the sum is 8?", ["5/36", "1/6", "7/36", "1/9"], 0, {
    concept: "Count favourable ordered pairs out of 36.",
    why: "(2,6), (3,5), (4,4), (5,3), (6,2) → 5 outcomes → 5/36.",
    mistakes: ["Counting (4,4) twice", "Treating (2,6) and (6,2) as the same outcome"],
  }),
  mcq("apt-q-010", "aptitude", Q, "Boats & streams", 3, "A boat's speed in still water is 10 km/h and the stream flows at 2 km/h. How long does a 24 km trip downstream and back take?", ["5 hours", "4.8 hours", "4 hours", "6 hours"], 0, {
    concept: "Downstream speed = b + s, upstream = b − s; times add separately.",
    why: "24/12 = 2 h down, 24/8 = 3 h up → 5 hours.",
    mistakes: ["Using the average speed 10 km/h for the whole 48 km (4.8 h)"],
  }),
  mcq("apt-q-011", "aptitude", Q, "Pipes & cisterns", 3, "Pipe A fills a tank in 6 hours; pipe B empties it in 9 hours. If both are opened together on an empty tank, how long does it take to fill?", ["18 hours", "15 hours", "3.6 hours", "12 hours"], 0, {
    concept: "Net rate = fill rate − empty rate.",
    why: "1/6 − 1/9 = 3/18 − 2/18 = 1/18 → 18 hours.",
    mistakes: ["Adding the rates (3.6 h) — B is an outlet"],
  }),
  mcq("apt-q-012", "aptitude", Q, "Interest", 3, "A sum of money doubles itself in 5 years at simple interest. What is the rate of interest per annum?", ["20%", "10%", "15%", "25%"], 0, {
    concept: "Doubling under SI means interest = principal.",
    why: "P = P × r × 5 / 100 → r = 20%.",
    mistakes: ["Using the compound-interest rule of 72 (≈14.4%)"],
  }),
  mcq("apt-q-013", "aptitude", Q, "Clocks", 4, "What is the angle between the hour and minute hands at 3:40?", ["130°", "140°", "120°", "150°"], 0, {
    concept: "Hour hand: 30° per hour + 0.5° per minute. Minute hand: 6° per minute.",
    why: "Hour = 3×30 + 40×0.5 = 110°. Minute = 40×6 = 240°. Difference = 130°.",
    mistakes: ["Forgetting the hour hand moves during the 40 minutes (gives 120°)"],
    tip: "Use the formula |30H − 5.5M| = |90 − 220| = 130° and mention it explicitly.",
  }),
  mcq("apt-q-014", "aptitude", Q, "Number system", 4, "How many trailing zeros does 100! (100 factorial) have?", ["24", "20", "25", "22"], 0, {
    concept: "Trailing zeros = number of factor-5s (2s are always more plentiful).",
    why: "⌊100/5⌋ + ⌊100/25⌋ = 20 + 4 = 24.",
    mistakes: ["Counting only multiples of 5 (20) and missing the extra 5 in 25, 50, 75, 100"],
    companies: ["product"],
  }),
  mcq("apt-q-015", "aptitude", Q, "Permutations", 4, "In how many distinct ways can the letters of the word LEVEL be arranged?", ["30", "60", "120", "20"], 0, {
    concept: "Permutations with repetition: n! / (p! q! …).",
    why: "LEVEL has 5 letters with L×2 and E×2 → 5!/(2!·2!) = 120/4 = 30.",
    mistakes: ["Dividing only by one 2!", "Forgetting repetitions entirely (120)"],
  }),

  // ---------------- Logical reasoning
  mcq("apt-l-001", "aptitude", L, "Number series", 1, "Find the next number: 2, 6, 12, 20, 30, ?", ["42", "40", "36", "44"], 0, {
    concept: "Look at differences: 4, 6, 8, 10 → next 12. (Also n(n+1).)",
    why: "30 + 12 = 42, and 6 × 7 = 42.",
    mistakes: ["Assuming a constant difference"],
    companies: SVC,
  }),
  mcq("apt-l-002", "aptitude", L, "Coding–decoding", 1, "If CAT is coded as DBU, how is DOG coded?", ["EPH", "ENF", "FQI", "DPH"], 0, {
    concept: "Each letter is shifted forward by one position.",
    why: "D→E, O→P, G→H.",
    mistakes: ["Shifting backward or by two"],
    companies: SVC,
  }),
  mcq("apt-l-003", "aptitude", L, "Blood relations", 1, "Pointing to a man, Riya says: 'He is the son of my grandfather's only son.' How is the man related to Riya?", ["Brother", "Cousin", "Uncle", "Father"], 0, {
    concept: "Resolve the phrase from the inside out.",
    why: "Her grandfather's only son is her father; her father's son is her brother.",
    mistakes: ["Choosing 'cousin' — an only son means there are no uncles on that side"],
  }),
  mcq("apt-l-004", "aptitude", L, "Number series", 2, "Find the next number: 3, 7, 15, 31, 63, ?", ["127", "125", "126", "129"], 0, {
    concept: "Each term is 2 × previous + 1 (i.e. 2ⁿ − 1).",
    why: "63 × 2 + 1 = 127.",
  }),
  mcq("apt-l-005", "aptitude", L, "Odd one out", 2, "Find the odd one out: 121, 144, 169, 196, 225, 250", ["250", "196", "169", "121"], 0, {
    concept: "All others are perfect squares (11², 12², 13², 14², 15²).",
    why: "250 is not a perfect square.",
  }),
  mcq("apt-l-006", "aptitude", L, "Syllogisms", 2, "Statements: All roses are flowers. Some flowers fade quickly.\nConclusions: I. Some roses fade quickly. II. All flowers are roses.", ["Only I follows", "Only II follows", "Both follow", "Neither follows"], 3, {
    concept: "A conclusion must hold in every possible Venn diagram consistent with the statements.",
    why: "The flowers that fade quickly may be non-roses, so I is not certain; II reverses an 'all' statement, which is invalid.",
    mistakes: ["Treating 'possible' as 'definite'", "Reversing 'All A are B' into 'All B are A'"],
    companies: SVC,
  }),
  mcq("apt-l-007", "aptitude", L, "Seating arrangement", 3, "Five friends sit in a row facing north. B is at the extreme left. D is second to the right of B. A is immediately to the right of D. E is not at the extreme right. Who is at the extreme right?", ["C", "A", "E", "D"], 0, {
    concept: "Fix certain positions first, then fill by elimination.",
    why: "B=1, D=3, A=4. E can't be 5, so E=2 and C=5.",
    mistakes: ["Reading 'second to the right' as 'immediately right'"],
  }),
  mcq("apt-l-008", "aptitude", L, "Directions", 3, "A man walks 5 km north, turns right and walks 3 km, then turns right again and walks 9 km. How far is he from the start, and in which direction?", ["5 km, South-East", "5 km, North-East", "7 km, South", "4 km, East"], 0, {
    concept: "Track net displacement on x and y axes, then use Pythagoras.",
    why: "North 5 then south 9 → 4 km south; 3 km east. √(3² + 4²) = 5 km toward the south-east.",
    mistakes: ["Turning right from north and going west", "Adding distances instead of displacements"],
  }),
  mcq("apt-l-009", "aptitude", L, "Calendars", 3, "If 1 January 2025 was a Wednesday, what day of the week was 1 March 2025?", ["Saturday", "Friday", "Sunday", "Thursday"], 0, {
    concept: "Count days elapsed and take mod 7 (odd days).",
    why: "31 (Jan) + 28 (Feb, 2025 is not a leap year) = 59 days; 59 mod 7 = 3; Wednesday + 3 = Saturday.",
    mistakes: ["Treating 2025 as a leap year", "Counting 60 days"],
  }),
  mcq("apt-l-010", "aptitude", L, "Clocks", 3, "How many times do the hour and minute hands of a clock coincide in a 24-hour day?", ["22", "24", "23", "44"], 0, {
    concept: "The hands coincide every 12/11 hours, i.e. 11 times in 12 hours.",
    why: "Between 11 and 1 o'clock they coincide only once (at 12), so 11 × 2 = 22.",
    mistakes: ["Assuming once every hour (24)"],
  }),
  mcq("apt-l-011", "aptitude", L, "Puzzles", 4, "You have 8 identical-looking balls; one is slightly heavier. Using a balance scale, what is the minimum number of weighings that guarantees finding the heavy ball?", ["2", "3", "1", "4"], 0, {
    concept: "Each weighing has 3 outcomes (left, right, balance), so k weighings distinguish 3ᵏ cases.",
    why: "Weigh 3 vs 3: if balanced, weigh the remaining 2; otherwise weigh 1 vs 1 from the heavier 3. 3² = 9 ≥ 8.",
    mistakes: ["Halving each time (4 vs 4) which needs 3 weighings"],
    companies: ["product", "top-tier"],
    tip: "State the information-theory bound (3 outcomes per weighing) — interviewers love the 'why'.",
  }),
  mcq("apt-l-012", "aptitude", L, "Syllogisms", 4, "Statements: No A is B. Some B are C.\nConclusions: I. Some C are not A. II. No C is A.", ["Only I follows", "Only II follows", "Both follow", "Neither follows"], 0, {
    concept: "Some B are C, and no B is A — so those particular C (which are B) are not A.",
    why: "I is definite. II is not: C outside B could still be A.",
    mistakes: ["Concluding 'No C is A' from a 'some' statement"],
  }),

  // ---------------- Data interpretation
  mcq("apt-d-001", "aptitude", D, "Growth rates", 1, `${SALES}\nWhat was the percentage increase in sales from 2020 to 2021?`, ["25%", "30%", "20%", "15%"], 0, {
    concept: "% change = (new − old) / old × 100.",
    why: "(150 − 120) / 120 = 25%.",
    mistakes: ["Dividing by the new value (20%)"],
  }),
  mcq("apt-d-002", "aptitude", D, "Averages", 2, `${SALES}\nWhat were the average annual sales over the five years?`, ["₹156.6 lakh", "₹150 lakh", "₹160.2 lakh", "₹148.5 lakh"], 0, {
    concept: "Mean = total / count.",
    why: "120 + 150 + 135 + 180 + 198 = 783; 783 / 5 = 156.6.",
  }),
  mcq("apt-d-003", "aptitude", D, "Growth rates", 2, `${SALES}\nIn which year was the percentage growth over the previous year the highest?`, ["2023", "2021", "2024", "2022"], 0, {
    concept: "Compare relative, not absolute, changes.",
    why: "2021: +25%, 2022: −10%, 2023: +33.3%, 2024: +10%.",
    mistakes: ["Picking the year with the largest absolute increase without checking the base"],
  }),
  mcq("apt-d-004", "aptitude", D, "Projection", 3, `${SALES}\nIf 2025 sales grow at the same percentage rate as 2024 did over 2023, what will 2025 sales be?`, ["₹217.8 lakh", "₹216 lakh", "₹220 lakh", "₹207.9 lakh"], 0, {
    concept: "Apply the growth rate as a multiplier.",
    why: "2024 growth = 198/180 − 1 = 10%; 198 × 1.1 = 217.8.",
    mistakes: ["Adding the absolute increase (18) instead of applying the rate"],
  }),
  mcq("apt-d-005", "aptitude", D, "Percentages", 1, `${DEPTS}\nWhat percentage of students are in ECE?`, ["30%", "25%", "18%", "33%"], 0, {
    concept: "Share = part / whole × 100.",
    why: "180 / 600 = 30%.",
  }),
  mcq("apt-d-006", "aptitude", D, "Pie charts", 2, `${DEPTS}\nIn a pie chart of these numbers, what is the central angle for CIVIL?`, ["36°", "60°", "30°", "45°"], 0, {
    concept: "Angle = share × 360°.",
    why: "60 / 600 × 360° = 36°.",
  }),
  mcq("apt-d-007", "aptitude", D, "Combined calculation", 3, `${DEPTS}\nIf 25% of CSE students and 20% of ECE students are placed in product companies, how many students is that in total?`, ["96", "84", "102", "90"], 0, {
    concept: "Compute each department separately, then add.",
    why: "0.25 × 240 = 60; 0.20 × 180 = 36; total 96.",
    mistakes: ["Applying an averaged percentage to the combined count"],
  }),
  mcq("apt-d-008", "aptitude", D, "Ratios", 3, "Company A: revenue 500, cost 400. Company B: revenue 800, cost 700. Company C: revenue 300, cost 210 (all ₹ crore). Which has the highest profit margin (profit ÷ revenue)?", ["C", "A", "B", "All are equal"], 0, {
    concept: "Margin is relative to revenue, not absolute profit.",
    why: "A: 100/500 = 20%; B: 100/800 = 12.5%; C: 90/300 = 30%.",
    mistakes: ["Choosing by absolute profit (A and B both 100)"],
  }),
  mcq("apt-d-009", "aptitude", D, "Compound growth", 4, "A startup's revenue grew from ₹400 crore to ₹625 crore over two years at a constant annual growth rate. What was that rate?", ["25%", "28.1%", "22.5%", "56.25%"], 0, {
    concept: "Constant rate over n periods: (final/initial)^(1/n) − 1.",
    why: "√(625/400) = 25/20 = 1.25 → 25% per year.",
    mistakes: ["Halving the total growth (56.25% / 2 = 28.1%)"],
    companies: ["product", "startup"],
  }),
];
