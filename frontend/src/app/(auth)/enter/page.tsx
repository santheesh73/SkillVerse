import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { Brand, ThemeSwitch } from "@/components/layout/shell";
import { OrbitField } from "@/features/landing/orbit-field";

export default function Enter() {
  return <main className="entry-layout">
    <div className="entry-content"><header><Brand /><ThemeSwitch /></header>
      <div className="page-heading"><h1>Enter SkillVerse.</h1><p>Use your guest workspace to practice and keep a session history in this browser.</p>
        <Link className="button primary" href="/onboarding">Continue as guest <ArrowRight size={17} /></Link>
      </div>
    </div>
    <div className="universe-art"><OrbitField /></div>
  </main>;
}
