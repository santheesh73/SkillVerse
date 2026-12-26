"use client";

import { useMutation, useQuery } from "@tanstack/react-query";
import { ArrowLeft, ArrowRight, ChartNoAxesColumnIncreasing, Quote, RotateCcw, Volume2 } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Loading, Problem, Score } from "@/components/common/status";
import { api, describeError, health, languages, post, Replay, Report, Session, SpeechResult } from "@/lib/api/client";
import { usePlayback } from "@/features/voice/use-voice";

export default function PerformanceReport({ sessionId }: { sessionId: string }) {
  const router = useRouter();
  const playback = usePlayback();
  const path = `/sessions/${sessionId}`;
  const session = useQuery({ queryKey: ["session", sessionId], queryFn: () => api<Session>(path) });
  const report = useQuery({ queryKey: ["report", sessionId], queryFn: () => api<Report>(`${path}/evaluation`) });
  const status = useQuery({ queryKey: ["health"], queryFn: health });
  const replay = useMutation({ mutationFn: () => post<Replay>("/replay", { session_id: sessionId }), onSuccess: target => router.push(`/replay/${target.id}`) });
  const speech = useMutation({
    mutationFn: () => post<SpeechResult>(`${path}/speech`, {}),
    onSuccess: data => { if (data.audio) playback.play(data.audio); },
  });

  return <>
    <Link className="back-link" href={`/studio/${sessionId}`}><ArrowLeft size={15} /> Simulation transcript</Link>
    <div className="page-heading compact"><p className="eyebrow"><ChartNoAxesColumnIncreasing size={17} /> Performance report</p><h1>Your interview debrief.</h1><p>{session.data?.title}{session.data && ` · Coaching in ${languages[session.data.coaching_language]}`}</p></div>
    {report.isPending && <Loading label="Finding your assessment…" />}
    {report.isError && <div className="stack"><Problem message={describeError(report.error)} /><button className="button quiet" onClick={() => report.refetch()}>Reload report</button></div>}
    {report.data && <div className="report-grid">
      <div className="stack">
        <section className="panel report-overall"><div><h2>Overall assessment</h2><p>{report.data.source === "demo-rules" ? "Simulated assessment · Local demo" : `Interview rubric ${report.data.rubric_version}`}</p>{report.data.overall == null && <p>More evidence is needed for an overall score.</p>}</div><div><Score value={report.data.overall} />{report.data.overall != null && <span> / 100</span>}</div></section>
        {report.data.competencies.map(item => <article key={item.id} className="panel competency stack">
          {item.score != null && <progress value={item.score} max={100} aria-label={`${item.title} score`} />}
          <div className="panel-heading"><h2>{item.title}</h2>{item.score == null ? <span className="tag">Unassessed</span> : <span className="tag">{item.score} / 100</span>}</div>
          {item.evidence.map((evidence, index) => <blockquote key={`${evidence.turn_id}-${index}`}><Quote size={15} /><div><p>{evidence.quote}</p><Link className="evidence-link" href={`/studio/${sessionId}?turn=${encodeURIComponent(evidence.turn_id)}`}>View in transcript</Link></div></blockquote>)}
          {item.feedback && <p lang={session.data?.coaching_language === "ta-IN" ? "ta" : "en"}>{item.feedback}</p>}
          {item.example && <div className="coaching-example"><h3>Try this approach</h3><p>{item.example}</p></div>}
        </article>)}
      </div>
      <aside className="stack">
        {report.data.retry && <section className="panel stack"><div className="section-title"><RotateCcw size={21} /><div><h2>Practice one moment</h2><p>Try a targeted challenge with the same scoring criteria.</p></div></div>
          <p>{report.data.retry.prompt}</p>
          <button className="button primary" type="button" disabled={replay.isPending} onClick={() => replay.mutate()}>{replay.isPending ? "Preparing retry…" : "Start targeted replay"}<ArrowRight size={16} /></button>
          {replay.isError && <Problem message={describeError(replay.error)} />}
        </section>}
        {status.data?.mode === "live" && report.data.source === "sarvam" && report.data.retry && <section className="panel stack"><h2>Spoken coaching</h2>
          <button className="button quiet" type="button" disabled={speech.isPending} onClick={() => playback.speaking ? playback.stop() : speech.mutate()}><Volume2 size={17} />{speech.isPending ? "Preparing audio…" : playback.speaking ? "Stop playing" : "Listen to coaching"}</button>
          {(speech.error || playback.issue) && <Problem message={playback.issue || describeError(speech.error)} />}
        </section>}
        <Link className="button quiet" href="/roadmap">View learning roadmap <ArrowRight size={16} /></Link>
      </aside>
    </div>}
  </>;
}
