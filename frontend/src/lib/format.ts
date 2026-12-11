export function fmtDate(v?: string | null, withTime = false) {
  if (!v) return "—";
  const d = new Date(v);
  if (Number.isNaN(d.getTime())) return "—";
  return d.toLocaleString(undefined, withTime
    ? { day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" }
    : { day: "numeric", month: "short", year: "numeric" });
}

export function timeAgo(v?: string | null) {
  if (!v) return "—";
  const s = (Date.now() - new Date(v).getTime()) / 1000;
  if (s < 60) return "just now";
  if (s < 3600) return `${Math.floor(s / 60)}m ago`;
  if (s < 86400) return `${Math.floor(s / 3600)}h ago`;
  if (s < 86400 * 30) return `${Math.floor(s / 86400)}d ago`;
  return fmtDate(v);
}

export const humanize = (s?: string | null) => (s ? s.replace(/_/g, " ").replace(/^\w/, (c) => c.toUpperCase()) : "—");

export function money(minor?: number | null, currency = "INR") {
  if (minor == null) return "—";
  return new Intl.NumberFormat(undefined, { style: "currency", currency, maximumFractionDigits: 0 }).format(minor / 100);
}

export const pct = (v?: number | null) => (v == null ? "—" : `${Math.round(v)}`);

export function years(months?: number | null) {
  if (!months) return "0 yrs";
  const y = months / 12;
  return y < 1 ? `${months} mo` : `${y.toFixed(1)} yrs`;
}

export const APP_STAGES = [
  "discovered", "analyzed", "resume_optimized", "awaiting_approval", "prepared", "applied", "under_review", "shortlisted",
  "interview_scheduled", "selected", "rejected", "offer_received", "joined", "withdrawn",
] as const;
