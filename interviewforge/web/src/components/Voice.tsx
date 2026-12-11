import { useEffect, useRef, useState } from "react";
import { IconMic, IconSpeaker } from "./icons";
import { t } from "../lib/i18n";

/** Speech-to-text via the browser's Web Speech API (Chrome/Edge/Android). Hidden where unsupported. */
export function VoiceButton({ onText, lang = "en-IN" }: { onText: (s: string) => void; lang?: string }) {
  const SR: any = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
  const [on, setOn] = useState(false);
  const rec = useRef<any>(null);
  useEffect(() => () => rec.current?.stop(), []);
  if (!SR) return null;
  const toggle = () => {
    if (on) {
      rec.current?.stop();
      return;
    }
    const r = new SR();
    r.lang = lang;
    r.continuous = true;
    r.interimResults = false;
    r.onresult = (e: any) => {
      let s = "";
      for (let i = e.resultIndex; i < e.results.length; i++) if (e.results[i].isFinal) s += e.results[i][0].transcript;
      if (s) onText(s.trim());
    };
    r.onend = () => setOn(false);
    r.onerror = () => setOn(false);
    rec.current = r;
    r.start();
    setOn(true);
  };
  return (
    <button type="button" className={`btn sm${on ? " danger" : ""}`} onClick={toggle} aria-pressed={on}>
      <IconMic /> {on ? t("stop_recording") : t("voice_answer")}
      {on && <span className="spinner" aria-hidden="true" style={{ width: 12, height: 12 }} />}
    </button>
  );
}

/** Read the interviewer's line aloud (text-to-speech), so voice-mode feels like a real conversation. */
export function SpeakButton({ text }: { text: string }) {
  if (!("speechSynthesis" in window)) return null;
  return (
    <button
      type="button"
      className="btn sm ghost"
      aria-label="Read aloud"
      onClick={() => {
        speechSynthesis.cancel();
        const u = new SpeechSynthesisUtterance(text.replace(/```[\s\S]*?```/g, " (code shown on screen) "));
        u.lang = "en-IN";
        u.rate = 1;
        speechSynthesis.speak(u);
      }}
    >
      <IconSpeaker />
    </button>
  );
}
