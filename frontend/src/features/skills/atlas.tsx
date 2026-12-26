"use client";

import { useQuery } from "@tanstack/react-query";
import { ArrowLeft, ArrowRight, AudioLines, GitBranch, Users } from "lucide-react";
import Link from "next/link";
import { Loading, Problem } from "@/components/common/status";
import { api, describeError, type Scenario } from "@/lib/api/client";
import type { components } from "@/lib/api/schema.generated";

const identities = {
  interview: { Icon: AudioLines, theme: "interview" },
  negotiation: { Icon: GitBranch, theme: "negotiation" },
};

type Skill = components["schemas"]["SkillView"];
type Competency = components["schemas"]["Competency"];

export function Atlas({ id }: { id?: string }) {
  const skills = useQuery({ queryKey: ["skills"], queryFn: () => api<Skill[]>("/skills") });
  const scenarios = useQuery({ queryKey: ["scenarios"], queryFn: () => api<Scenario[]>("/scenarios"), enabled: Boolean(id) });
  const competencies = useQuery({
    queryKey: ["competencies", id],
    queryFn: () => api<Competency[]>(`/skills/${encodeURIComponent(id!)}/competencies`),
    enabled: Boolean(id && skills.data?.some(skill => skill.id === id)),
  });

  if (skills.isPending) return <Loading label="Opening the Atlas…" />;
  if (skills.error) return <Problem message={describeError(skills.error)} />;

  if (id) {
    const skill = skills.data.find(item => item.id === id);
    if (!skill) return <><Link className="back-link" href="/skills"><ArrowLeft size={16} /> Atlas</Link><Problem message="This skill is unavailable." /></>;
    const { Icon, theme } = identities[id as keyof typeof identities] ?? identities.interview;
    const available = scenarios.data?.filter(scenario => scenario.skill_id === id);
    return <>
      <Link className="back-link" href="/skills"><ArrowLeft size={16} /> Atlas</Link>
      <div className={`domain-banner domain-${theme}`}><div className="page-heading"><h1>{skill.title}</h1><p>{skill.description}</p></div><Icon size={84} strokeWidth={.8} aria-hidden="true" /></div>
      <div className="report-grid atlas-detail">
        <section className="stack"><h2>Practice scenarios</h2>{scenarios.isPending && <Loading />}{scenarios.error && <Problem message={describeError(scenarios.error)} />}
          {available?.length === 0 && <p className="muted">No scenarios available yet.</p>}
          {available?.map(scenario => <article className="panel stack" key={scenario.id}>
            <div className="panel-heading"><h3>{scenario.title}</h3><span className="muted">{scenario.difficulty}</span></div>
            <p>{scenario.description}</p><p>{scenario.persona} · {scenario.min_turns}–{scenario.max_turns} responses</p>
            <ul className="objective-list">{scenario.objectives.map(objective => <li key={objective}>{objective}</li>)}</ul>
            <Link className="button primary" href={`/onboarding?scenario=${encodeURIComponent(scenario.id)}`}>Set up simulation <ArrowRight size={16} /></Link>
          </article>)}
        </section>
        <aside className="panel stack"><h2>Competencies</h2>{competencies.isPending && <Loading />}{competencies.error && <Problem message={describeError(competencies.error)} />}
          {competencies.data?.map(item => <div key={item.id}><h3>{item.title}</h3><p>{item.description}</p></div>)}
        </aside>
      </div>
    </>;
  }

  return <><div className="page-heading"><p className="eyebrow">SkillVerse Atlas</p><h1>Explore skills.</h1><p>Choose the kind of conversation you want to practice.</p></div>
    <div className="atlas-grid">
      {skills.data.map(skill => {
        const { Icon, theme } = identities[skill.id as keyof typeof identities] ?? identities.interview;
        return <Link href={`/skills/${encodeURIComponent(skill.id)}`} className={`atlas-domain domain-${theme}`} key={skill.id}><Icon size={52} strokeWidth={1} /><div><h2>{skill.title}</h2><p>{skill.description}</p></div><ArrowRight size={22} /></Link>;
      })}
      <article className="atlas-domain domain-workplace"><Users size={52} strokeWidth={1} /><div><h2>Workplace Simulator</h2><p>Unavailable</p></div></article>
    </div>
  </>;
}
