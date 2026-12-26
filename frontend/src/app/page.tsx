"use client";

import { useState } from "react";
import Link from "next/link";
import { ArrowDown, ArrowRight, AudioLines, GitFork, RotateCcw } from "lucide-react";
import { Brand, ThemeSwitch } from "@/components/layout/shell";
import { OrbitField } from "@/features/landing/orbit-field";

const preview = [
  { language: "English", question: "Tell me about a time you took ownership of a difficult project.", original: "I helped the team finish the project.", coach: "Explain the action you took. Connect it to an outcome.", revised: "I coordinated the handoff and tested the new release on three devices. We delivered on time." },
  { language: "தமிழ்", question: "ஒரு சவாலான திட்டத்திற்குப் பொறுப்பேற்ற அனுபவத்தைப் பற்றிச் சொல்லுங்கள்.", original: "திட்டத்தை முடிக்க என் குழுவுக்கு உதவினேன்.", coach: "நீங்கள் எடுத்த நடவடிக்கையையும் அதன் விளைவையும் தெளிவாகச் சொல்லுங்கள்.", revised: "பணிகளை ஒருங்கிணைத்து மூன்று சாதனங்களில் சோதித்தேன். திட்டத்தைக் குறித்த நேரத்தில் முடித்தோம்." },
];

export default function Landing() {
  const [language, setLanguage] = useState(0);
  const [showCoach, setShowCoach] = useState(false);
  const sample = preview[language];
  return <div className="marketing">
    <header className="marketing-header">
      <Brand />
      <nav aria-label="Landing navigation"><a href="#learning-loop">How it works</a><Link href="/skills">Explore skills</Link><Link href="/enter">Workspace</Link></nav>
      <div className="header-actions"><ThemeSwitch /><Link className="button quiet" href="/onboarding">Start practicing <ArrowRight size={16} /></Link></div>
    </header>
    <main>
      <section className="universe-hero">
        <div className="universe-copy">
          <p className="eyebrow"><span className="accent-dot" /> Voice practice in English &amp; Tamil</p>
          <h1><span>Practice for</span><em>the real thing.</em></h1>
          <p>Rehearse a conversation. Get specific coaching. Try the hard part again.</p>
          <div className="actions"><Link href="/onboarding" className="button primary">Enter Interview Arena <ArrowRight size={17} /></Link><a href="#learning-loop" className="button ghost">See how it works <ArrowDown size={16} /></a></div>
        </div>
        <div className="universe-art">
          <OrbitField />
          <span className="orbit-label orbit-listen">Listen</span>
          <span className="orbit-label orbit-respond">Respond</span>
          <span className="orbit-label orbit-reflect">Reflect</span>
        </div>
      </section>
      <section id="learning-loop" className="learning-section story-section">
        <div className="story-intro"><p className="eyebrow">Speak. Simulate. Improve. Master.</p><h2>One conversation.<br />A better second attempt.</h2><p className="muted">Try a sample from Interview Arena.</p></div>
        <div className="story-console">
          <div className="preview-header"><span><AudioLines size={17} /> Interview sample</span><div className="segment" aria-label="Preview language">{preview.map((item, index) => <button type="button" key={item.language} aria-pressed={language === index} onClick={() => setLanguage(index)}>{item.language}</button>)}</div></div>
          <div className="preview-prompt" key={sample.language}><small>INTERVIEWER</small><p lang={language ? "ta" : "en"}>{sample.question}</p></div>
          <button className="text-button" type="button" aria-expanded={showCoach} onClick={() => setShowCoach(value => !value)}><RotateCcw size={15} />{showCoach ? "Hide coaching example" : "Reveal coaching and replay"}</button>
          {showCoach && <div className="story-replay" lang={language ? "ta" : "en"}><div><strong>First answer</strong><p>{sample.original}</p></div><div><strong>Coaching</strong><p>{sample.coach}</p></div><div><strong>Revised answer</strong><p>{sample.revised}</p></div></div>}
        </div>
      </section>
      <section className="learning-section atlas-invitation">
        <GitFork size={26} />
        <div><h2>Find your next challenge.</h2><p className="muted">Practice an interview or negotiate a supplier renewal. See how each challenge builds a different skill.</p></div>
        <Link className="button quiet" href="/skills">Explore the Atlas <ArrowRight size={17} /></Link>
      </section>
    </main>
    <footer className="marketing-footer"><Brand /><Link href="/onboarding" className="button primary">Start practicing <ArrowRight size={17} /></Link></footer>
  </div>;
}
