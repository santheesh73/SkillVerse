"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, ArrowRight, AudioLines, Check, Goal, Lightbulb, Volume2, VolumeX } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { Loading, Problem } from "@/components/common/status";
import { answerForm, api, apiResponse, describeError, health, languages, post, Report, Session, SpeechResult, TurnResult } from "@/lib/api/client";
import { preferenceKeys, usePreference } from "@/design-system/preferences";
import { Answer, AnswerInput } from "@/features/voice/answer-input";
import { playVoiceResponse, streamingAudioSupported } from "@/features/voice/stream-playback";
import { usePlayback } from "@/features/voice/use-voice";

type Submission = { answer: Answer; requestId: string };

export default function Studio({ sessionId, focusTurn }: { sessionId: string; focusTurn?: string }) {
  const router = useRouter();
  const client = useQueryClient();
  const playback = usePlayback();
  const scroll = useRef<HTMLDivElement>(null);
  const [warning, setWarning] = useState("");
  const [latestAudio, setLatestAudio] = useState<string | null>(null);
  const [playbackOverride, setAutoSpeak] = useState<boolean>();
  const defaultPlayback = usePreference(preferenceKeys.playback, "on");
  const autoSpeak = playbackOverride ?? defaultPlayback === "on";
  const path = `/sessions/${sessionId}`;
  const sessionKey = ["session", sessionId];
  const session = useQuery({ queryKey: sessionKey, queryFn: () => api<Session>(path) });
  const status = useQuery({ queryKey: ["health"], queryFn: health });
  const speech = useMutation({
    mutationFn: (turnId: string) => post<SpeechResult>(`${path}/speech`, { turn_id: turnId }),
    onSuccess: result => { if (result.audio) playback.play(result.audio); },
  });
  const submit = useMutation({
    mutationFn: async ({ answer, requestId }: Submission) => {
      if ("text" in answer) return post<TurnResult>(`${path}/turns`, { text: answer.text, request_id: requestId });
      const options = answerForm(answer.audio, requestId);
      if (!autoSpeak || !streamingAudioSupported()) return api<TurnResult>(`${path}/voice-turn`, options);
      const response = await apiResponse(`${path}/voice-turn?stream=true`, options);
      return playVoiceResponse(response, playback.play, next => client.setQueryData(sessionKey, next));
    },
    onMutate: () => { playback.stop(); setWarning(""); },
    onSuccess: result => {
      client.setQueryData(sessionKey, result.session);
      setLatestAudio(result.audio ?? null);
      setWarning(result.warning ?? "");
      if (result.audio && autoSpeak) playback.play(result.audio);
    },
  });
  const complete = useMutation({
    mutationFn: () => post<Report>(`${path}/complete`),
    onSuccess: report => {
      client.setQueryData(["report", sessionId], report);
      void client.invalidateQueries({ queryKey: sessionKey });
      void client.invalidateQueries({ queryKey: ["history"] });
      void client.invalidateQueries({ queryKey: ["mastery"] });
      void client.invalidateQueries({ queryKey: ["plan"] });
      router.push(`/reports/${sessionId}`);
    },
  });
  const turns = session.data?.turns;
  useEffect(() => {
    const container = scroll.current;
    if (!container) return;
    const target = focusTurn ? document.getElementById(`turn-${focusTurn}`) : null;
    if (target && container.contains(target)) {
      target.scrollIntoView({ block: "nearest" });
      target.focus({ preventScroll: true });
    } else {
      container.scrollTop = container.scrollHeight;
    }
  }, [focusTurn, turns]);

  if (session.isPending) return <Loading label="Opening the studio…" />;
  if (session.isError) return <div className="stack"><Problem message={describeError(session.error)} /><button className="button quiet" onClick={() => session.refetch()}>Reload session</button><Link href="/history">Back to history</Link></div>;
  const data = session.data;
  const count = data.turns.filter(turn => turn.role === "learner").length;
  const live = status.data?.mode === "live";
  const busy = submit.isPending || complete.isPending || speech.isPending;
  const canFinish = count >= (data.min_turns ?? 1) || data.status === "evaluating";
  const canAnswer = data.status === "active" && count < data.max_turns;
  const last = data.turns[data.turns.length - 1];

  return <>
    <Link className="back-link" href="/history"><ArrowLeft size={15} /> Practice history</Link>
    <div className="page-heading compact"><p className="eyebrow">Simulation studio</p><h1>{data.title}</h1><p>{languages[data.practice_language]} practice · {languages[data.coaching_language]} coaching</p></div>
    <div className="studio-grid">
      <article className="panel studio" data-evaluating={complete.isPending}>
        <div className="studio-character">
          <span className={`character-icon ${playback.speaking ? "speaking" : ""}`}><AudioLines size={31} /></span>
          <div><h2>{data.persona}</h2><p>{data.persona_title || "AI interviewer"}</p></div>
          {playback.levels.length > 0 && <div className="playback-spectrum" aria-hidden="true">{playback.levels.map((level, index) => <i key={index} style={{ height: `${Math.max(4, level * 100)}%` }} />)}</div>}
          {live && <button className="icon-button" type="button" aria-label={autoSpeak ? "Mute automatic playback" : "Enable automatic playback"} onClick={() => {
            setAutoSpeak(!autoSpeak); if (autoSpeak) playback.stop();
          }}>{autoSpeak ? <Volume2 size={19} /> : <VolumeX size={19} />}</button>}
        </div>
        <div className="transcript" ref={scroll} role="log" aria-label="Interview transcript" tabIndex={0}>
          {data.turns.map(turn => <article id={`turn-${turn.id}`} tabIndex={-1} className={`transcript-turn ${turn.role}`} data-highlighted={turn.id === focusTurn || undefined} key={turn.id}>
            <div><b>{turn.role === "learner" ? "You" : data.persona}</b>
              {live && turn.role === "character" && <button className="icon-button" type="button" disabled={busy} aria-label="Play interviewer message" onClick={() => {
                if (turn === last && latestAudio) playback.play(latestAudio);
                else speech.mutate(turn.id);
              }}><Volume2 size={15} /></button>}
            </div><p lang={data.practice_language === "ta-IN" ? "ta" : "en"}>{turn.text}</p>
          </article>)}
          {submit.isPending && <Loading label={"audio" in submit.variables.answer ? "Processing your spoken response…" : "Preparing a follow-up…"} />}
        </div>
        {canAnswer && <AnswerInput onAnswer={answer => submit.mutate({ answer, requestId: crypto.randomUUID() })} busy={busy} voiceAvailable={live} currentStatus={playback.speaking ? "Interviewer is speaking" : undefined} onStartVoice={playback.stop} />}
        {submit.isError && <div className="studio-alert"><Problem message={describeError(submit.error)} />{submit.variables && <button type="button" className="button quiet" disabled={busy} onClick={() => submit.mutate(submit.variables!)}>Retry last response</button>}</div>}
        {(warning || playback.issue || speech.error) && <div className="studio-alert"><Problem message={warning || playback.issue || describeError(speech.error)} /></div>}
      </article>
      <aside className="stack">
        <section className="panel stack"><div className="section-title"><Goal size={21} /><div><h2>Objectives</h2><p>Use these goals to guide your answers.</p></div></div>
          <ul className="objective-list">{data.objectives.map(objective => <li key={objective}><Check size={16} />{objective}</li>)}</ul>
          <div className="progress-summary"><span>Responses</span><b>{count} / {data.max_turns}</b></div>
          <progress max={data.max_turns} value={count} aria-label="Responses submitted" />
          {data.status === "completed" ? <Link className="button primary" href={`/reports/${sessionId}`}>Open performance report <ArrowRight size={16} /></Link> : <button type="button" className="button primary" disabled={busy || !canFinish} onClick={() => {
            playback.stop(); complete.mutate();
          }}>{complete.isPending ? "Evaluating responses…" : data.status === "evaluating" || complete.isError ? "Retry evaluation" : "Finish and get feedback"}<ArrowRight size={16} /></button>}
          {!canFinish && data.status === "active" && <p className="muted">Submit at least {data.min_turns ?? 1} responses to get feedback.</p>}
          {complete.isError && <Problem message={describeError(complete.error)} />}
        </section>
        {data.hint && <details className="panel hint"><summary><Lightbulb size={17} /> Need a hint?</summary><p>{data.hint}</p></details>}
      </aside>
    </div>
  </>;
}
