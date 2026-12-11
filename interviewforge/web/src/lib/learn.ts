import { useEffect, useState } from "react";
import { api } from "./api";

export interface LearnTopic {
  slug: string;
  topic: string;
  title: string;
  summary: string;
  round: "aptitude" | "technical_mcq";
  group: string;
  subject: { key: string; label: string } | null;
  sections: string[];
  answers: number;
  accuracy: number | null;
  weak: boolean;
}
export interface WeakSubtopic {
  topic: string;
  slug: string;
  subtopic: string;
  section: string | null;
  answers: number;
  accuracy: number;
}
export interface LearnIndex {
  topics: LearnTopic[];
  weak_subtopics: WeakSubtopic[];
  thresholds: { min_answers: number; score: number };
}
export interface LessonSection {
  subtopic: string;
  summary: string;
  body: string;
  key_points: string[];
  example?: string;
  mistakes: string[];
  interview_tips?: string[];
  answers: number;
  accuracy: number | null;
  weak: boolean;
}
export interface LessonPage {
  slug: string;
  topic: string;
  title: string;
  summary: string;
  subject: { key: string; label: string } | null;
  sections: LessonSection[];
}

/** Same slug rule as the server (src/content/format.ts). */
export const topicSlug = (topic: string) =>
  topic
    .toLowerCase()
    .replace(/&/g, " and ")
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "");
export const sectionId = (subtopic: string) => "s-" + subtopic.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
export const lessonHref = (slug: string, section?: string | null) => `/learn/${slug}${section ? `#${sectionId(section)}` : ""}`;

/** Same matching as the server (services/learn.ts): exact, case-insensitive, or one name containing the other. */
export function matchSection(sections: string[] | undefined, subtopic: string | null | undefined): string | null {
  if (!sections || !subtopic) return null;
  const key = (x: string) => x.toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();
  const k = key(subtopic);
  return sections.find((x) => x === subtopic) ?? sections.find((x) => key(x) === k) ?? sections.find((x) => k.length >= 4 && (key(x).includes(k) || k.includes(key(x)))) ?? null;
}

/** Which lessons exist (slug -> section names), fetched once per page load; lesson links only show when there's a lesson. */
let lessonsP: Promise<Map<string, string[]>> | null = null;
export function useLessons(): Map<string, string[]> | null {
  const [m, setM] = useState<Map<string, string[]> | null>(null);
  useEffect(() => {
    lessonsP ??= api<LearnIndex>("/learn")
      .then((d) => new Map(d.topics.map((t) => [t.slug, t.sections] as [string, string[]])))
      .catch(() => {
        lessonsP = null;
        return new Map<string, string[]>();
      });
    let live = true;
    lessonsP.then((v) => live && setM(v));
    return () => {
      live = false;
    };
  }, []);
  return m;
}
