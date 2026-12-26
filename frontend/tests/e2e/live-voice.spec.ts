import { readFileSync } from "node:fs";
import { expect, test, type Page } from "@playwright/test";

declare global {
  interface Window {
    skillverseFixture?: string;
    skillverseClipEnded?: boolean;
    skillversePlaybackCount?: number;
    skillversePlaybackAt?: number;
    skillverseStopAt?: number;
    skillverseRecordingType?: string;
  }
}

const fixtures = process.env.SKILLVERSE_LIVE_FIXTURES;
const audio = fixtures ? JSON.parse(readFileSync(fixtures, "utf8")) as Record<string, string[]> : {};

async function record(page: Page, fixture: string, path: RegExp) {
  await page.evaluate((clip) => {
    window.skillverseFixture = clip;
    window.skillverseClipEnded = false;
  }, fixture);
  await page.getByRole("checkbox", { name: "Allow audio processing for this response" }).check();
  await page.getByRole("button", { name: "Start recording" }).click();
  await expect(page.getByRole("meter", { name: "Microphone input level" })).toBeVisible();
  await page.waitForFunction(() => window.skillverseClipEnded, null, { timeout: 25000 });
  const sent = page.waitForResponse(response =>
    path.test(new URL(response.url()).pathname) && response.request().method() === "POST");
  const stop = page.getByRole("button", { name: "Stop and send recording" });
  await stop.evaluate(button => button.addEventListener("click", () => {
    window.skillverseStopAt = performance.now();
  }, { once: true }));
  await stop.click();
  const response = await sent;
  expect(response.ok(), await response.text()).toBe(true);
  expect(await page.evaluate(() => window.skillverseRecordingType)).toMatch(/^audio\/(webm|ogg)$/);
  if (response.headers()["content-type"]?.startsWith("application/x-ndjson")) {
    const events = (await response.text()).trim().split("\n").map(line => JSON.parse(line));
    expect(events.some(event => event.mp3)).toBe(true);
    expect(events.at(-1)?.done).toBe(true);
    return { session: events[0].session, streamed: true };
  }
  return response.json();
}

for (const language of ["en-IN", "ta-IN"]) {
  test(`live voice, coaching and replay · ${language}`, async ({ page }) => {
    test.skip(!fixtures, "Requires an explicitly configured live preview and synthetic audio fixtures.");
    test.setTimeout(180000);
    await page.addInitScript(() => {
      const fetchResponse = window.fetch.bind(window);
      window.fetch = (input, init) => {
        if (init?.body instanceof FormData) {
          const recording = init.body.get("audio");
          if (recording instanceof Blob) window.skillverseRecordingType = recording.type;
        }
        return fetchResponse(input, init);
      };
      const play = HTMLMediaElement.prototype.play;
      window.skillversePlaybackCount = 0;
      HTMLMediaElement.prototype.play = async function () {
        await play.call(this);
        window.skillversePlaybackAt = performance.now();
        window.skillversePlaybackCount = (window.skillversePlaybackCount ?? 0) + 1;
      };
      navigator.mediaDevices.getUserMedia = async () => {
        const clip = window.skillverseFixture;
        if (!clip) throw new Error("No synthetic microphone fixture queued");
        const context = new AudioContext();
        const samples = Uint8Array.from(atob(clip), value => value.charCodeAt(0));
        const source = context.createBufferSource();
        const destination = context.createMediaStreamDestination();
        source.buffer = await context.decodeAudioData(samples.buffer);
        source.connect(destination);
        source.onended = () => {
          window.skillverseClipEnded = true;
          void context.close();
        };
        await context.resume();
        source.start(context.currentTime + 0.3);
        return destination.stream;
      };
    });

    await page.goto("/onboarding");
    await page.getByLabel("Practice language").selectOption(language);
    await page.getByLabel("Coaching language").selectOption(language);
    await page.getByRole("button", { name: "Open simulation studio" }).click();
    await expect(page.getByRole("log", { name: "Interview transcript" })).toBeVisible();
    const clips = audio[language];
    for (const clip of clips.slice(0, 2)) {
      const playback = await page.evaluate(() => window.skillversePlaybackCount ?? 0);
      const turn = await record(page, clip, /\/sessions\/[^/]+\/voice-turn$/);
      const supportsMp3 = await page.evaluate(() =>
        typeof MediaSource !== "undefined" && MediaSource.isTypeSupported("audio/mpeg"));
      if (supportsMp3) expect(turn.streamed).toBe(true);
      else expect(turn.audio).toMatch(/^data:audio\/wav;base64,/);
      expect(turn.session.turns.at(-2).text.length).toBeGreaterThan(12);
      await expect.poll(() => page.evaluate(() => window.skillversePlaybackCount ?? 0)).toBeGreaterThan(playback);
      const ms = await page.evaluate(() => (window.skillversePlaybackAt ?? 0) - (window.skillverseStopAt ?? 0));
      expect(ms).toBeGreaterThan(0);
      console.log(`${language} stop-to-playback: ${Math.round(ms)} ms`);
    }

    const evaluationResponse = () => page.waitForResponse(response =>
      /\/sessions\/[^/]+\/complete$/.test(response.url()) && response.request().method() === "POST");
    const firstEvaluation = evaluationResponse();
    await page.getByRole("button", { name: "Finish and get feedback" }).click();
    const evaluation = await firstEvaluation;
    if (evaluation.status() === 502) {
      const recovery = evaluationResponse();
      await page.getByRole("button", { name: "Retry evaluation" }).click();
      expect((await recovery).ok()).toBe(true);
    } else {
      expect(evaluation.ok()).toBe(true);
    }
    await expect(page.getByRole("heading", { name: "Overall assessment" })).toBeVisible({ timeout: 45000 });
    const playback = await page.evaluate(() => window.skillversePlaybackCount ?? 0);
    await page.getByRole("button", { name: "Listen to coaching" }).click();
    await expect.poll(() => page.evaluate(() => window.skillversePlaybackCount ?? 0), { timeout: 30000 }).toBeGreaterThan(playback);
    await page.getByRole("button", { name: "Start targeted replay" }).click();
    await expect(page.getByRole("heading", { name: "Original response" })).toBeVisible();
    const replay = await record(page, clips[2], /\/replay\/[^/]+\/voice-turn$/);
    expect(replay.comparison.comparable).toBe(true);
    expect(replay.feedback.length).toBeGreaterThan(5);
    await expect(page.getByRole("heading", { name: "Feedback on your retry" })).toBeVisible();
  });
}
