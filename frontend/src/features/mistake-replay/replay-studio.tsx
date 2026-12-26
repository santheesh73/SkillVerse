"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowRight, Quote, RotateCcw } from "lucide-react";
import Link from "next/link";
import { Loading, Problem, Score } from "@/components/common/status";
import { answerForm, api, describeError, health, post, Replay } from "@/lib/api/client";
import { Answer, AnswerInput } from "@/features/voice/answer-input";

export default function ReplayStudio({ attemptId }: { attemptId: string }) {
  const client = useQueryClient();
  const path = `/replay/${attemptId}`;
  const key = ["replay", attemptId];
  const replay = useQuery({ queryKey: key, queryFn: () => api<Replay>(path) });
  const status = useQuery({ queryKey: ["health"], queryFn: health });
  const submit = useMutation({
    mutationFn: ({ answer, requestId }: { answer: Answer; requestId: string }) => "text" in answer
      ? post<Replay>(`${path}/complete`, { text: answer.text, request_id: requestId })
      : api<Replay>(`${path}/voice-turn`, answerForm(answer.audio, requestId)),
    onSuccess: result => {
      client.setQueryData(key, result);
      void client.invalidateQueries({ queryKey: ["mastery"] });
      void client.invalidateQueries({ queryKey: ["plan"] });
    },
  });
  const data = replay.data;
  const finished = Boolean(data?.response) || submit.isSuccess;
  return <>
    <div className="page-heading compact"><p className="eyebrow"><RotateCcw size={17} /> Mistake replay</p><h1>Try that moment again.</h1><p>Put the coaching into practice and compare the two attempts.</p></div>
    {replay.isPending && <Loading label="Loading your replay…" />}
    {replay.isError && <div className="stack"><Problem message={describeError(replay.error)} /><button className="button quiet" onClick={() => replay.refetch()}>Reload replay</button></div>}
    {data && <div className="report-grid">
      <section className="panel stack"><h2>Your retry prompt</h2><p>{data.prompt}</p>
        {data.exercise && <div className="coaching-example"><h3>Focus for this attempt</h3><p>{data.exercise}</p></div>}
        <h3>Original response</h3><blockquote><Quote size={15} /><p>{data.original}</p></blockquote>
        {!finished && <AnswerInput busy={submit.isPending} voiceAvailable={status.data?.mode === "live"} currentStatus={submit.isPending ? "Assessing the retry…" : undefined} onAnswer={answer => submit.mutate({ answer, requestId: crypto.randomUUID() })} />}
        {submit.isError && <><Problem message={describeError(submit.error)} />{submit.variables && <button type="button" className="button quiet" onClick={() => submit.mutate(submit.variables!)}>Retry assessment</button>}</>}
        {data.response && <><h3>Your retry response</h3><blockquote><Quote size={15} /><p>{data.response}</p></blockquote></>}
        {finished && data.feedback && <div className="coaching-example"><h3>Feedback on your retry</h3><p>{data.feedback}</p></div>}
      </section>
      <aside className="panel stack"><h2>Attempt comparison</h2><div className="comparison"><div><span>Original</span><Score value={data.score} /></div><ArrowRight size={20} /><div><span>Retry</span><Score value={data.retry_score} /></div></div>
        {data.comparison?.comparable && data.comparison.delta != null && <p>{data.comparison.delta === 0 ? "The assessed score stayed the same." : `${Math.abs(data.comparison.delta)} points ${data.comparison.delta > 0 ? "higher" : "lower"} on this coached retry.`}</p>}
        {finished && data.comparison?.comparable === false && <p>The retry did not provide enough comparable evidence for a score change.</p>}
        {finished && <Link className="button primary" href="/roadmap">See your next challenge <ArrowRight size={16} /></Link>}
      </aside>
    </div>}
  </>;
}
