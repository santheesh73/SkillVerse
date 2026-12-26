"use client";

import Link from "next/link";
import { useSyncExternalStore } from "react";
import { languages, type Language } from "@/lib/api/client";

export const preferenceKeys = {
  theme: "skillverse.theme",
  motion: "skillverse.motion",
  practice: "skillverse.practice",
  coaching: "skillverse.coaching",
  playback: "skillverse.playback",
};

const event = "skillverse:preferences";
function subscribe(listener: () => void) {
  window.addEventListener(event, listener);
  window.addEventListener("storage", listener);
  return () => {
    window.removeEventListener(event, listener);
    window.removeEventListener("storage", listener);
  };
}

export function usePreference(key: string, initial: string) {
  return useSyncExternalStore(subscribe, () => localStorage.getItem(key) ?? initial, () => initial);
}

export function setPreference(key: string, value: string) {
  localStorage.setItem(key, value);
  if (key === preferenceKeys.theme) document.documentElement.dataset.theme = value;
  if (key === preferenceKeys.motion) document.documentElement.dataset.motion = value;
  window.dispatchEvent(new Event(event));
}

function Preference({ label, name, initial, options }: { label: string; name: string; initial: string; options: Record<string, string> }) {
  const value = usePreference(name, initial);
  return <label>{label}<select value={value} onChange={e => setPreference(name, e.target.value)}>
    {Object.entries(options).map(([key, title]) => <option value={key} key={key}>{title}</option>)}
  </select></label>;
}

export function languagePreference(value: string, fallback: Language): Language {
  return value === "en-IN" || value === "ta-IN" ? value : fallback;
}

export function Settings() {
  return <><div className="page-heading"><h1>Settings.</h1><p>These preferences apply to this browser.</p></div>
    <div className="settings-ledger">
      <section><h2>Practice defaults</h2><div className="stack">
        <Preference label="Practice language" name={preferenceKeys.practice} initial="en-IN" options={languages} />
        <Preference label="Coaching language" name={preferenceKeys.coaching} initial="ta-IN" options={languages} />
        <Preference label="Interviewer playback" name={preferenceKeys.playback} initial="on" options={{on:"Automatic", off:"Play manually"}} />
      </div></section>
      <section><h2>Appearance</h2><div className="stack">
        <Preference label="Theme" name={preferenceKeys.theme} initial="dark" options={{dark:"Dark", light:"Light"}} />
        <Preference label="Motion" name={preferenceKeys.motion} initial="system" options={{system:"Follow device preference", reduced:"Reduce motion"}} />
      </div></section>
      <section><h2>Privacy</h2><div className="stack"><p className="muted">Audio is processed after you send it. SkillVerse saves the transcript and assessment in your guest workspace.</p><Link href="/history" className="button quiet">Manage session history</Link></div></section>
    </div>
  </>;
}
