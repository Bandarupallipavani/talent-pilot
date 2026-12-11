import type { Item } from "../format";

/**
 * Generated MCQs, keyed by topic slug. Each generator must be deterministic (seeded), so the same ids
 * always carry the same question and re-seeding is idempotent.
 */
export const GENERATORS: Record<string, () => Item[]> = {};
