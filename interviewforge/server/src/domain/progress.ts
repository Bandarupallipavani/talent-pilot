import { COMPANY_PROFILES, LEVELS, ROUNDS, passMarkFor, type CompanyType, type RoundKey } from "./catalog";

export interface ProgressRow {
  level: number;
  round_key: RoundKey;
  best_score: number;
  last_score: number;
  attempts: number;
  passed: boolean;
}

export type CellStatus = "locked" | "unlocked" | "passed";
export interface RoadmapCell {
  round_key: RoundKey;
  label: string;
  status: CellStatus;
  best: number;
  attempts: number;
  pass_mark: number;
  reason?: string;
}
export interface RoadmapLevel {
  level: number;
  label: string;
  available: boolean;
  completed: boolean;
  cells: RoadmapCell[];
}

/**
 * Unlock rules:
 *  - nothing unlocks before the diagnostic places the user;
 *  - levels up to the placed level are open; a higher level opens when every round of the previous level is passed;
 *  - inside a level, round N opens when round N-1 is passed (pass mark, default 80%);
 *  - the final mock of a level opens when all other rounds of that level are passed.
 */
export function roadmap(rounds: RoundKey[], placedLevel: number | null, rows: ProgressRow[], companyType: CompanyType): RoadmapLevel[] {
  const pass = passMarkFor(companyType);
  const get = (level: number, r: RoundKey) => rows.find((x) => x.level === level && x.round_key === r);
  const levels: RoadmapLevel[] = [];
  let prevCompleted = true;

  for (const L of LEVELS) {
    const available = placedLevel != null && (L.level <= placedLevel || prevCompleted);
    const cells: RoadmapCell[] = [];
    let prevPassed = true;
    for (const r of rounds) {
      const row = get(L.level, r);
      const passed = Boolean(row?.passed);
      let status: CellStatus = "locked";
      let reason: string | undefined;
      if (!available) reason = placedLevel == null ? "Take the diagnostic first" : `Pass every round in ${LEVELS[L.level - 2]?.label ?? "the previous level"}`;
      else if (passed) status = "passed";
      else if (r === "final_mock") {
        const allOthers = rounds.filter((x) => x !== "final_mock").every((x) => get(L.level, x)?.passed);
        status = allOthers ? "unlocked" : "locked";
        if (!allOthers) reason = "Pass every round in this level";
      } else if (prevPassed) status = "unlocked";
      else reason = `Score ${pass}% in ${ROUNDS[rounds[rounds.indexOf(r) - 1]].short}`;
      cells.push({ round_key: r, label: ROUNDS[r].label, status, best: Number(row?.best_score ?? 0), attempts: row?.attempts ?? 0, pass_mark: pass, reason });
      if (r !== "final_mock") prevPassed = passed;
    }
    const completed = cells.filter((c) => c.round_key !== "final_mock").every((c) => c.status === "passed");
    levels.push({ level: L.level, label: L.label, available, completed, cells });
    prevCompleted = completed;
  }
  return levels;
}

export function isUnlocked(map: RoadmapLevel[], level: number, round: RoundKey) {
  const cell = map.find((l) => l.level === level)?.cells.find((c) => c.round_key === round);
  return Boolean(cell && cell.status !== "locked");
}

/**
 * Readiness (0-100) for a company type: each round contributes its best score at the required level;
 * results at lower levels count at a discount; rounds weighted by how much that company type cares about them.
 */
export function readiness(rounds: RoundKey[], rows: ProgressRow[], companyType: CompanyType): { score: number; breakdown: { round_key: RoundKey; contribution: number; weight: number }[] } {
  const prof = COMPANY_PROFILES[companyType];
  const breakdown: { round_key: RoundKey; contribution: number; weight: number }[] = [];
  let wsum = 0;
  let acc = 0;
  for (const r of rounds) {
    if (r === "final_mock") continue;
    const w = prof.roundWeights[r] ?? 0;
    if (!w) continue;
    let best = 0;
    for (const row of rows.filter((x) => x.round_key === r)) {
      const levelFactor = row.level >= prof.requiredLevel ? 1 : Math.pow(row.level / prof.requiredLevel, 1.3);
      best = Math.max(best, Math.min(1, Number(row.best_score) / prof.passMark) * levelFactor);
    }
    breakdown.push({ round_key: r, contribution: Math.round(best * 100), weight: w });
    wsum += w;
    acc += w * best;
  }
  return { score: wsum ? Math.round((acc / wsum) * 100) : 0, breakdown };
}
