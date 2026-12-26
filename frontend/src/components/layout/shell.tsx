"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { AudioLines, BookOpen, ChevronDown, GitFork, LayoutGrid, Moon, Sun } from "lucide-react";
import { useEffect, useState } from "react";
import { health } from "@/lib/api/client";

const links = [
  { href: "/dashboard", text: "Overview", Icon: LayoutGrid },
  { href: "/onboarding", text: "Practice", Icon: AudioLines },
  { href: "/skill-graph", text: "Skill graph", Icon: GitFork },
  { href: "/history", text: "History", Icon: BookOpen },
];

export function Brand() {
  return <Link className="brand" href="/"><span className="brand-mark"><AudioLines size={21} /></span>SkillVerse</Link>;
}

export function ThemeSwitch() {
  const [light, setLight] = useState(false);
  useEffect(() => {
    const theme = localStorage.getItem("skillverse.theme") ?? "dark";
    document.documentElement.dataset.theme = theme;
    setLight(theme === "light");
  }, []);
  return <button className="icon-button" type="button" aria-label={light ? "Use dark theme" : "Use light theme"} onClick={() => {
    const theme = light ? "dark" : "light";
    localStorage.setItem("skillverse.theme", theme);
    document.documentElement.dataset.theme = theme;
    setLight(!light);
  }}>{light ? <Moon size={18} /> : <Sun size={18} />}</button>;
}

export function Shell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const status = useQuery({ queryKey: ["health"], queryFn: health });
  return <>
    <a href="#content" className="skip-link">Skip to content</a>
    <header className="app-header">
      <div className="app-header-inner">
        <Brand />
        <nav aria-label="Main navigation">{links.map(({ href, text, Icon }) => {
          const active = pathname.startsWith(href) || (href === "/onboarding" && /^\/(studio|reports|replay)/.test(pathname));
          return <Link key={href} href={href} aria-current={active ? "page" : undefined}><Icon size={15} />{text}</Link>;
        })}</nav>
        <div className="header-actions"><ThemeSwitch />
          <details className="profile"><summary aria-label="Learner workspace"><span className="profile-icon">SV</span><ChevronDown size={13} /></summary>
            <div className="profile-panel"><strong>Guest workspace</strong><p>Practice history belongs to this browser.</p></div>
          </details>
        </div>
      </div>
    </header>
    <main id="content" className="app-main">{status.data?.mode === "demo" && <aside className="demo-banner">Development demo · Simulated responses and assessments · Sarvam voice is unavailable</aside>}{children}</main>
  </>;
}
