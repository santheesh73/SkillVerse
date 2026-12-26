"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowRight, AudioLines, BookOpen, GitFork, Goal, Map, Trash2 } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { Loading, Problem, Score } from "@/components/common/status";
import { Constellation } from "@/features/skill-graph/constellation";
import { api, describeError, languages, Mastery, Plan, Session } from "@/lib/api/client";

function useHistory() {
  return useQuery({ queryKey: ["history"], queryFn: () => api<Session[]>("/sessions") });
}
function useMastery() {
  return useQuery({ queryKey: ["mastery"], queryFn: () => api<Mastery[]>("/mastery") });
}
function usePlan() {
  return useQuery({ queryKey: ["plan"], queryFn: () => api<Plan>("/learning-plan") });
}

function SessionList({ items, remove }: { items: Session[]; remove?: (id: string) => void }) {
  if (!items.length) return <p className="muted">Your simulations will appear here after you start practicing.</p>;
  return <ul className="session-list">{items.map(session =>
    <li key={session.id}><span className="session-icon"><AudioLines size={19} /></span>
      <Link href={session.status === "completed" ? `/reports/${session.id}` : `/studio/${session.id}`}><strong>{session.title}</strong><small>{languages[session.practice_language]} · {session.status === "completed" ? "Report ready" : session.status === "evaluating" ? "Evaluation pending" : "In progress"}</small></Link>
      {remove ? <button type="button" className="icon-button" aria-label={`Delete ${session.title}`} onClick={() => remove(session.id)}><Trash2 size={17} /></button> : <ArrowRight size={16} aria-hidden="true" />}
    </li>
  )}</ul>;
}

function Recommendation({ plan }: { plan: Plan }) {
  return <section className="panel stack"><div className="section-title"><Goal size={23} /><div><p className="eyebrow">Next challenge</p><h2>{plan.title}</h2></div></div><p>{plan.description}</p><Link className="button primary" href={`/onboarding?scenario=${encodeURIComponent(plan.scenario_id)}`}>Set up practice <ArrowRight size={16} /></Link></section>;
}

export function Dashboard() {
  const history = useHistory();
  const mastery = useMastery();
  const plan = usePlan();
  return <>
    <div className="dashboard-banner"><div className="page-heading"><p className="eyebrow">Your learning workspace</p><h1>Ready to rehearse?</h1><p>Run a realistic interview, review your feedback, and practice the part that needs work.</p><Link className="button primary" href="/onboarding">Start a simulation <ArrowRight size={17} /></Link></div><span className="dashboard-emblem" aria-hidden="true"><AudioLines size={64} strokeWidth={1} /></span></div>
    <div className="summary-grid">
      <section className="panel summary-stat"><BookOpen size={20} /><span>Completed simulations</span><strong>{history.data?.filter(item => item.status === "completed").length ?? "—"}</strong></section>
      <section className="panel summary-stat"><GitFork size={20} /><span>Assessed competencies</span><strong>{mastery.data?.filter(item => item.score != null).length ?? "—"}</strong></section>
      <Link href="/roadmap" className="panel summary-stat"><Map size={20} /><span>Personalized learning</span><strong className="action-label">View roadmap <ArrowRight size={17} /></strong></Link>
    </div>
    <div className="report-grid">
      <section className="panel stack"><div className="panel-heading"><h2>Recent practice</h2><Link href="/history">View history</Link></div>{history.isPending && <Loading />}{history.error && <Problem message={describeError(history.error)} />}{history.data && <SessionList items={history.data.slice(0, 4)} />}</section>
      {plan.data && <Recommendation plan={plan.data} />}
      {plan.error && <Problem message={describeError(plan.error)} />}
    </div>
  </>;
}

export function History() {
  const history = useHistory();
  const client = useQueryClient();
  const [selected, setSelected] = useState<string | null>(null);
  const [filter, setFilter] = useState("all");
  const remove = useMutation({
    mutationFn: (id: string) => api<void>(`/sessions/${id}`, { method: "DELETE" }),
    onSuccess: (_, id) => {
      client.removeQueries({ queryKey: ["session", id] });
      client.removeQueries({ queryKey: ["report", id] });
      void client.invalidateQueries({ queryKey: ["history"] });
      void client.invalidateQueries({ queryKey: ["mastery"] });
      void client.invalidateQueries({ queryKey: ["plan"] });
      setSelected(null);
    },
  });
  return <><div className="page-heading compact"><p className="eyebrow"><BookOpen size={17} /> Practice history</p><h1>Your simulations.</h1><p>Resume a conversation or revisit your assessment.</p></div>
    <section className="panel stack">
      <label>Filter sessions<select value={filter} onChange={e => setFilter(e.target.value)}><option value="all">All sessions</option><option value="completed">Completed</option><option value="active">In progress</option><option value="evaluating">Evaluation pending</option></select></label>
      {history.isPending && <Loading />}
      {history.error && <Problem message={describeError(history.error)} />}
      {history.data && <SessionList items={history.data.filter(session => filter === "all" || session.status === filter)} remove={id => { remove.reset(); setSelected(id); }} />}
      {selected && <div className="coaching-example stack"><h2>Delete selected simulation?</h2><p>This removes its saved transcript and assessment.</p><div className="actions"><button type="button" className="button quiet" disabled={remove.isPending} onClick={() => setSelected(null)}>Cancel</button><button type="button" className="button danger" disabled={remove.isPending} onClick={() => remove.mutate(selected)}>{remove.isPending ? "Deleting…" : "Delete simulation"}</button></div>{remove.error && <Problem message={describeError(remove.error)} />}</div>}
    </section>
  </>;
}

export function SkillGraph() {
  const mastery = useMastery();
  const [selected, setSelected] = useState<string>();
  const current = mastery.data?.find(item => item.id === selected) ?? mastery.data?.[0];
  return <><div className="page-heading compact"><p className="eyebrow"><GitFork size={17} /> Skill graph</p><h1>See what you’re building.</h1><p>Explore interview competencies, the skills they depend on, and your assessment evidence.</p></div>
    {mastery.isPending && <Loading />}
    {mastery.error && <Problem message={describeError(mastery.error)} />}
    {mastery.data && <div className="report-grid">
      <section className="panel graph"><h2>Competency relationships</h2>{mastery.data.length > 0 && <Constellation nodes={mastery.data} selected={current?.id} onSelect={setSelected} />}<details><summary>Competency list</summary><div className="graph-nodes">{mastery.data.map(node => <button type="button" key={node.id} className="graph-node" aria-pressed={node.id === current?.id} onClick={() => setSelected(node.id)}>
        <GitFork size={16} /><span><strong>{node.title}</strong><small>{node.prerequisites?.length ? `Builds on ${node.prerequisites.map(id => mastery.data.find(item => item.id === id)?.title ?? id).join(", ")}` : "Foundational competency"}</small></span>{node.score != null && <b>{Number(node.score.toFixed(1))}</b>}
      </button>)}</div></details>{!mastery.data.length && <p>Competencies will appear when they’re available.</p>}</section>
      {current && <aside className="panel stack"><h2>{current.title}</h2><Score value={current.score} /><p>{current.attempts} assessed {current.attempts === 1 ? "attempt" : "attempts"}</p><Link className="button quiet" href="/roadmap">Find practice opportunities <ArrowRight size={16} /></Link></aside>}
    </div>}
  </>;
}

export function Roadmap() {
  const plan = usePlan();
  return <><div className="page-heading compact"><p className="eyebrow"><Map size={17} /> Learning roadmap</p><h1>Your next step.</h1><p>Your recommendation uses the evidence from your completed simulations.</p></div>{plan.isPending && <Loading />}{plan.error && <Problem message={describeError(plan.error)} />}{plan.data && <div className="report-grid roadmap-route"><Recommendation plan={plan.data} /><aside className="panel stack"><h2>Track your competencies</h2><p>Look at your assessed skills alongside the foundations they depend on.</p><Link className="button quiet" href="/skill-graph">Open skill graph <ArrowRight size={16} /></Link></aside></div>}</>;
}
