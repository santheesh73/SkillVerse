"use client";

import { useState } from "react";
import Link from "next/link";
import { ArrowDown, ArrowRight, AudioLines, Check, ChevronRight, GitFork, Languages, Mic, Play, RotateCcw } from "lucide-react";
import { Brand, ThemeSwitch } from "@/components/layout/shell";

const preview = [
  { language: "English", question: "Tell me about a time you took ownership of a difficult project.", takeaway: "Lead with your specific contribution, then tie it to a measurable result." },
  { language: "தமிழ்", question: "ஒரு சவாலான திட்டத்திற்குப் பொறுப்பேற்ற அனுபவத்தைப் பற்றிச் சொல்லுங்கள்.", takeaway: "உங்கள் பங்களிப்பை முதலில் விளக்குங்கள். பிறகு அதன் விளைவைத் தெளிவாகச் சொல்லுங்கள்." },
];

export default function Landing() {
  const [language, setLanguage] = useState(0);
  const [showCoach, setShowCoach] = useState(false);
  return <div className="marketing">
    <header className="marketing-header"><Brand /><nav aria-label="Landing navigation"><a href="#learning-loop">How it works</a><Link href="/dashboard">Workspace</Link></nav><div className="header-actions"><ThemeSwitch /><Link className="button quiet" href="/onboarding">Start practicing <ArrowRight size={16} /></Link></div></header>
    <main>
      <section className="hero">
        <div className="hero-content">
          <p className="eyebrow"><span className="accent-dot" /> Multilingual practice studio</p>
          <h1>Practice for<br />the <em>real thing.</em></h1>
          <p className="hero-description">Step into realistic conversations, get coaching in your language, and practice the moments you want to handle better.</p>
          <div className="actions"><Link href="/onboarding" className="button primary">Enter Interview Arena <ArrowRight size={17} /></Link><a className="button ghost" href="#learning-loop">Explore the learning loop <ArrowDown size={15} /></a></div>
          <div className="hero-meta"><span><Languages size={15} /> English &amp; தமிழ்</span><span><AudioLines size={15} /> Powered by Sarvam AI</span></div>
        </div>
        <div className="hero-stage">
          <div className="stage-grid" aria-hidden="true" />
          <div className="preview-card">
            <div className="preview-header"><span><b className="accent-dot" /> Interview Arena</span><span>Interactive sample</span></div>
            <div className="voice-emblem" aria-hidden="true"><i /><i /><div><AudioLines size={43} strokeWidth={1.55} /></div></div>
            <div className="preview-prompt"><small>INTERVIEWER</small><p lang={language ? "ta" : "en"}>{preview[language].question}</p></div>
            <div className="preview-controls"><div className="segment" aria-label="Preview language">{preview.map((item, index) => <button type="button" key={item.language} aria-pressed={language === index} onClick={() => setLanguage(index)}>{item.language}</button>)}</div><button type="button" className="text-button" aria-expanded={showCoach} onClick={() => setShowCoach(!showCoach)}><Play size={14} /> {showCoach ? "Hide tip" : "See coaching"}</button></div>
            {showCoach && <p className="preview-coaching" lang={language ? "ta" : "en"}>{preview[language].takeaway}</p>}
          </div>
        </div>
      </section>
      <section id="learning-loop" className="learning-section">
        <p className="eyebrow">Speak. Simulate. Improve. Master.</p>
        <h2>Build the skill, one conversation at a time.</h2>
        <div className="learning-grid">
          <article className="panel"><Mic /><h3>Take the interview</h3><p>Answer aloud and handle follow-up questions in a scenario designed for practice.</p></article>
          <article className="panel"><Check /><h3>Get specific feedback</h3><p>See the words behind each assessment and learn a better approach in your coaching language.</p></article>
          <article className="panel"><RotateCcw /><h3>Replay a hard moment</h3><p>Try the same challenge again and compare both attempts against the same rubric.</p></article>
        </div>
        <div className="graph-preview panel">
          <div><GitFork /><h3>See how skills connect</h3><p>Track the competencies you’ve demonstrated and see what to practice next.</p></div>
          <div className="graph-preview-nodes"><span>Active listening</span><ChevronRight size={18} /><span>Answer structure</span><ChevronRight size={18} /><span>Response relevance</span></div>
        </div>
      </section>
    </main>
    <footer className="marketing-footer"><Brand /><span>Real-world skills, practiced out loud.</span></footer>
  </div>;
}
