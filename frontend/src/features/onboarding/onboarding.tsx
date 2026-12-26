"use client";

import { useMutation, useQuery } from "@tanstack/react-query";
import { ArrowRight, AudioLines, Globe2, Target } from "lucide-react";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";
import { Loading, Problem } from "@/components/common/status";
import { languagePreference, preferenceKeys, usePreference } from "@/design-system/preferences";
import { api, describeError, Language, languages, post, Scenario, Session } from "@/lib/api/client";

function Setup() {
  const router = useRouter();
  const params = useSearchParams();
  const scenarios = useQuery({ queryKey: ["scenarios"], queryFn: () => api<Scenario[]>("/scenarios") });
  const [selected, setSelected] = useState("");
  const [practiceChoice, setPractice] = useState<Language>();
  const defaultPractice = usePreference(preferenceKeys.practice, "en-IN");
  const practice = practiceChoice ?? languagePreference(defaultPractice, "en-IN");
  const [coachingChoice, setCoaching] = useState<Language>();
  const defaultCoaching = usePreference(preferenceKeys.coaching, "ta-IN");
  const coaching = coachingChoice ?? languagePreference(defaultCoaching, "ta-IN");
  const scenario = scenarios.data?.find(item => item.id === (selected || params.get("scenario"))) ?? scenarios.data?.[0];
  const start = useMutation({
    mutationFn: () => post<Session>("/sessions", {
      scenario_id: scenario?.id, practice_language: practice, coaching_language: coaching,
    }),
    onSuccess: session => router.push(`/studio/${session.id}`),
  });
  return <>
    <div className="page-heading"><p className="eyebrow"><Target size={16} /> Session setup</p><h1>Make practice yours.</h1><p>Choose a challenge and set separate practice and coaching languages.</p></div>
    {scenarios.isPending && <Loading label="Finding practice scenarios…" />}
    {scenarios.isError && <><Problem message={describeError(scenarios.error)} /><button className="button quiet" onClick={() => scenarios.refetch()}>Try again</button></>}
    {scenarios.data?.length === 0 && <Problem message="There are no practice scenarios available." />}
    {scenario && <form className="setup-grid" onSubmit={event => { event.preventDefault(); if (!start.isPending) start.mutate(); }}>
      <section className="panel stack"><div className="section-title"><AudioLines size={21} /><div><h2>Practice challenge</h2><p>Choose the conversation you want to rehearse.</p></div></div>
        <fieldset className="scenario-list"><legend className="visually-hidden">Practice challenge</legend>
          {scenarios.data?.map(item => <label className="scenario-option" key={item.id}><input type="radio" name="challenge" checked={scenario.id === item.id} onChange={() => setSelected(item.id)} /><span><strong>{item.title}</strong><small>{item.description}</small></span><span className="tag">{item.difficulty}</span></label>)}
        </fieldset>
      </section>
      <section className="panel stack"><div className="section-title"><Globe2 size={21} /><div><h2>Languages</h2><p>Set the interview and coaching languages independently.</p></div></div>
        <label>Practice language<select value={practice} onChange={event => setPractice(event.target.value as Language)}>{Object.entries(languages).map(([code, label]) => <option value={code} key={code}>{label}</option>)}</select></label>
        <label>Coaching language<select value={coaching} onChange={event => setCoaching(event.target.value as Language)}>{Object.entries(languages).map(([code, label]) => <option value={code} key={code}>{label}</option>)}</select></label>
        <div className="setup-preview" key={scenario.id}><h3>{scenario.title}</h3><p>{scenario.persona} · {scenario.difficulty}</p><ul className="objective-list">{scenario.objectives.map(objective => <li key={objective}>{objective}</li>)}</ul></div>
        <button className="button primary" disabled={start.isPending}>{start.isPending ? "Opening studio…" : "Open simulation studio"}<ArrowRight size={17} /></button>
        {start.isError && <Problem message={describeError(start.error)} />}
      </section>
    </form>}
  </>;
}

export default function Onboarding() {
  return <Suspense fallback={<Loading />}><Setup /></Suspense>;
}
