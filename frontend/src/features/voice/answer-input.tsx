"use client";

import { Mic, Send, Square } from "lucide-react";
import { FormEvent, useState } from "react";
import { Problem } from "@/components/common/status";
import { useVoice } from "./use-voice";

export type Answer = { text: string } | { audio: Blob };

export function AnswerInput({ onAnswer, busy, voiceAvailable, currentStatus, onStartVoice }: {
  onAnswer: (answer: Answer) => void;
  busy: boolean;
  voiceAvailable: boolean;
  currentStatus?: string;
  onStartVoice?: () => void;
}) {
  const [draft, setDraft] = useState("");
  const [consent, setConsent] = useState(false);
  const voice = useVoice(audio => onAnswer({ audio }));
  const blocked = busy || voice.recording || voice.preparing;
  function submit(event: FormEvent) {
    event.preventDefault();
    if (blocked || !draft.trim()) return;
    onAnswer({ text: draft.trim() });
    setDraft("");
  }
  const status = voice.recording ? "Listening · up to 25 seconds" : voice.preparing ? "Preparing microphone audio…" : currentStatus;
  return <div className="answer-input">
    <div className="speech-controls">
      {voiceAvailable && <button type="button" className={`mic-button ${voice.recording ? "recording" : ""}`} aria-label={voice.recording ? "Stop and send recording" : "Start recording"} disabled={!consent || busy || voice.preparing} onClick={() => {
        if (voice.recording) voice.stop();
        else { onStartVoice?.(); void voice.start(); }
      }}>{voice.recording ? <Square size={21} /> : <Mic size={23} />}</button>}
      <div className="speech-control-text">
        <p role="status">{status ?? (voiceAvailable ? "Speak or type your response" : "Type your response")}</p>
        {voice.recording && <div className="microphone-meter" role="meter" aria-label="Microphone input level" aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round(voice.level * 100)}>{voice.waveform.map((value, index) => <span key={index} style={{ height: `${Math.max(8, value * 100)}%` }} />)}</div>}
        {voiceAvailable && !voice.recording && <label className="consent"><input type="checkbox" checked={consent} onChange={event => setConsent(event.target.checked)} /> Allow audio processing for this response</label>}
      </div>
      {voice.recording && <button className="button ghost" type="button" onClick={() => voice.stop(true)}>Discard recording</button>}
    </div>
    {voice.issue && <Problem message={voice.issue} />}
    <form className="answer-form" onSubmit={submit}>
      <label className="visually-hidden" htmlFor="answer">Your response</label>
      <textarea id="answer" rows={2} maxLength={2000} value={draft} onChange={event => setDraft(event.target.value)} placeholder="Type your response…" disabled={blocked} />
      <button className="button primary" type="submit" disabled={blocked || !draft.trim()} aria-label="Send response"><Send size={18} /></button>
    </form>
  </div>;
}
