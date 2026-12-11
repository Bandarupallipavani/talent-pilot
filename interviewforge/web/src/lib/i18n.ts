import { useSyncExternalStore } from "react";
import { local } from "./api";

/** UI strings. Explanations are translated on demand by the server (AI, cached); the UI shell ships these. */
const en = {
  dashboard: "Dashboard",
  plan: "Study plan",
  rounds: "Rounds",
  subjects: "Subject tests",
  dsa: "DSA practice",
  learn: "Learn",
  interview: "Interview",
  jd: "Job descriptions",
  settings: "Settings",
  admin: "Admin",
  college: "College",
  logout: "Sign out",
  today: "Today",
  start: "Start",
  continue: "Continue",
  retake: "Retake",
  practice: "Practice",
  locked: "Locked",
  passed: "Passed",
  submit: "Submit answer",
  next: "Next question",
  skip: "Skip",
  run_tests: "Run sample tests",
  correct: "Correct",
  partial: "Partially correct",
  incorrect: "Incorrect",
  model_answer: "Model answer",
  explanation: "Explanation",
  why: "Why",
  mistakes: "Common mistakes",
  edge_cases: "Edge cases",
  brute_vs_optimal: "Brute force vs optimal",
  how_to_say: "How to say it in an interview",
  improve: "One thing to improve",
  report_wrong: "Report wrong answer",
  accuracy: "Accuracy",
  depth: "Depth",
  communication: "Communication",
  confidence: "Confidence",
  readiness: "Readiness",
  streak: "Streak",
  study_time: "Study time",
  ready: "Ready",
  needs_practice: "Needs practice",
  diagnostic: "Diagnostic test",
  take_diagnostic: "Take the 15-minute diagnostic",
  time_left: "Time left",
  explain_in: "Explain in",
  voice_answer: "Answer by voice",
  stop_recording: "Stop",
  sure: "Sure",
  unsure: "Not sure",
  guess: "Guessing",
  your_answer: "Your answer",
  finish_round: "Finish round",
  download_pdf: "Download PDF report",
} as const;
type Key = keyof typeof en;

const hi: Partial<Record<Key, string>> = {
  dashboard: "डैशबोर्ड", plan: "अध्ययन योजना", rounds: "राउंड", subjects: "विषय टेस्ट", dsa: "DSA अभ्यास", learn: "सीखें", interview: "इंटरव्यू", jd: "जॉब विवरण", settings: "सेटिंग्स", logout: "साइन आउट",
  today: "आज", start: "शुरू करें", continue: "जारी रखें", retake: "दोबारा दें", practice: "अभ्यास", locked: "लॉक", passed: "पास",
  submit: "उत्तर जमा करें", next: "अगला प्रश्न", skip: "छोड़ें", run_tests: "सैंपल टेस्ट चलाएँ", correct: "सही", partial: "आंशिक रूप से सही", incorrect: "गलत",
  model_answer: "आदर्श उत्तर", explanation: "व्याख्या", why: "क्यों", mistakes: "आम गलतियाँ", edge_cases: "एज केस", brute_vs_optimal: "ब्रूट फोर्स बनाम ऑप्टिमल",
  how_to_say: "इंटरव्यू में कैसे कहें", improve: "सुधार के लिए एक बात", report_wrong: "गलत उत्तर रिपोर्ट करें", accuracy: "सटीकता", depth: "गहराई",
  communication: "संवाद", confidence: "आत्मविश्वास", readiness: "तैयारी", streak: "लगातार दिन", study_time: "अध्ययन समय", ready: "तैयार",
  needs_practice: "अभ्यास चाहिए", diagnostic: "डायग्नोस्टिक टेस्ट", take_diagnostic: "15 मिनट का डायग्नोस्टिक दें", time_left: "बचा समय", explain_in: "इसमें समझाएँ",
  voice_answer: "बोलकर उत्तर दें", stop_recording: "रोकें", sure: "पक्का", unsure: "पक्का नहीं", guess: "अनुमान", your_answer: "आपका उत्तर", finish_round: "राउंड समाप्त करें",
  download_pdf: "PDF रिपोर्ट डाउनलोड करें",
};
const te: Partial<Record<Key, string>> = {
  dashboard: "డ్యాష్‌బోర్డ్", plan: "అధ్యయన ప్రణాళిక", rounds: "రౌండ్లు", subjects: "సబ్జెక్ట్ టెస్ట్‌లు", dsa: "DSA అభ్యాసం", learn: "నేర్చుకోండి", interview: "ఇంటర్వ్యూ", jd: "జాబ్ వివరణలు", settings: "సెట్టింగ్‌లు", logout: "సైన్ అవుట్",
  today: "ఈ రోజు", start: "ప్రారంభించండి", continue: "కొనసాగించండి", retake: "మళ్ళీ రాయండి", practice: "అభ్యాసం", locked: "లాక్", passed: "పాస్",
  submit: "సమాధానం సమర్పించండి", next: "తదుపరి ప్రశ్న", skip: "దాటవేయండి", run_tests: "నమూనా టెస్ట్‌లు రన్ చేయండి", correct: "సరైనది", partial: "పాక్షికంగా సరైనది", incorrect: "తప్పు",
  model_answer: "ఆదర్శ సమాధానం", explanation: "వివరణ", why: "ఎందుకు", mistakes: "సాధారణ తప్పులు", edge_cases: "ఎడ్జ్ కేసులు", brute_vs_optimal: "బ్రూట్ ఫోర్స్ vs ఆప్టిమల్",
  how_to_say: "ఇంటర్వ్యూలో ఎలా చెప్పాలి", improve: "మెరుగుపరచుకోవలసిన ఒక విషయం", report_wrong: "తప్పు సమాధానాన్ని రిపోర్ట్ చేయండి", accuracy: "ఖచ్చితత్వం", depth: "లోతు",
  communication: "కమ్యూనికేషన్", confidence: "ఆత్మవిశ్వాసం", readiness: "సన్నద్ధత", streak: "వరుస రోజులు", study_time: "చదువు సమయం", ready: "సిద్ధం",
  needs_practice: "అభ్యాసం అవసరం", diagnostic: "డయాగ్నస్టిక్ టెస్ట్", take_diagnostic: "15 నిమిషాల డయాగ్నస్టిక్ రాయండి", time_left: "మిగిలిన సమయం", explain_in: "ఈ భాషలో వివరించండి",
  voice_answer: "గొంతుతో సమాధానం", stop_recording: "ఆపండి", sure: "ఖచ్చితంగా", unsure: "ఖచ్చితంగా కాదు", guess: "ఊహ", your_answer: "మీ సమాధానం", finish_round: "రౌండ్ ముగించండి",
  download_pdf: "PDF రిపోర్ట్ డౌన్‌లోడ్ చేయండి",
};
const dicts: Record<string, Partial<Record<Key, string>>> = { en, hi, te };

let lang = local.get("if:lang", "en");
const listeners = new Set<() => void>();
export function setLang(l: string) {
  lang = l || "en";
  local.set("if:lang", lang);
  document.documentElement.lang = lang;
  listeners.forEach((f) => f());
}
export const getLang = () => lang;
export function t(k: Key): string {
  return dicts[lang]?.[k] ?? en[k];
}
export function useLang() {
  return useSyncExternalStore(
    (cb) => {
      listeners.add(cb);
      return () => listeners.delete(cb);
    },
    () => lang,
  );
}
