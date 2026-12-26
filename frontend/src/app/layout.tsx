import type { Metadata } from "next";
import "@fontsource-variable/space-grotesk";
import "@fontsource-variable/inter";
import "@fontsource-variable/noto-sans-tamil";
import "./globals.css";
import "../design-system/experience.css";
import Providers from "./providers";

export const metadata: Metadata = {
  title: "SkillVerse — Practice for the real thing",
  description: "Speak, simulate, improve and master real-world skills in your own language.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en" data-scroll-behavior="smooth"><body><Providers>{children}</Providers></body></html>;
}
