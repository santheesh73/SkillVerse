"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { AudioLines, BookOpen, ChevronDown, GitFork, LayoutGrid, Map, Moon, PanelLeft, Settings2, Sun } from "lucide-react";
import { useEffect, useState } from "react";
import { preferenceKeys, setPreference, usePreference } from "@/design-system/preferences";
import { health } from "@/lib/api/client";

const links = [
  { href: "/dashboard", text: "Overview", Icon: LayoutGrid },
  { href: "/onboarding", text: "Practice", Icon: AudioLines },
  { href: "/skills", text: "Explore skills", Icon: BookOpen },
  { href: "/skill-graph", text: "Skill graph", Icon: GitFork },
  { href: "/roadmap", text: "Roadmap", Icon: Map },
  { href: "/history", text: "History", Icon: BookOpen },
  { href: "/settings", text: "Settings", Icon: Settings2 },
];

export function Brand() {
  return <Link className="brand" href="/"><span className="brand-mark"><AudioLines size={21} /></span>SkillVerse</Link>;
}

export function ThemeSwitch() {
  const light = usePreference(preferenceKeys.theme, "dark") === "light";
  const motion = usePreference(preferenceKeys.motion, "system");
  useEffect(() => {
    document.documentElement.dataset.theme = light ? "light" : "dark";
    document.documentElement.dataset.motion = motion;
  }, [light, motion]);
  return <button className="icon-button" type="button" aria-label={light ? "Use dark theme" : "Use light theme"} onClick={() => {
    setPreference(preferenceKeys.theme, light ? "dark" : "light");
  }}>{light ? <Moon size={18} /> : <Sun size={18} />}</button>;
}

export function Shell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const [compact, setCompact] = useState(false);
  const immersive = pathname.startsWith("/studio/");
  const status = useQuery({ queryKey: ["health"], queryFn: health });
  return <div className="platform-frame" data-compact={compact} data-immersive={immersive}>
    <a href="#content" className="skip-link">Skip to content</a>
    <header className="app-header">
      <div className="app-header-inner">
        <Brand />
        <button className="icon-button rail-toggle" type="button" aria-label={compact ? "Expand navigation" : "Collapse navigation"} onClick={() => setCompact(!compact)}><PanelLeft size={18} /></button>
        <nav aria-label="Main navigation">{links.map(({ href, text, Icon }) => {
          const active = pathname.startsWith(href) || (href === "/onboarding" && /^\/(studio|reports|replay)/.test(pathname));
          return <Link key={href} href={href} aria-current={active ? "page" : undefined}><Icon size={17} /><span>{text}</span></Link>;
        })}</nav>
        <div className="header-actions"><ThemeSwitch />
          <details className="profile"><summary aria-label="Learner workspace"><span className="profile-icon">SV</span><ChevronDown size={13} /></summary>
            <div className="profile-panel"><strong>Guest workspace</strong><p>Practice history belongs to this browser.</p></div>
          </details>
        </div>
      </div>
    </header>
    <main id="content" className="app-main">{status.data?.mode === "demo" && <aside className="demo-banner">Development demo · Simulated responses and assessments · Sarvam voice is unavailable</aside>}{children}</main>
  </div>;
}
