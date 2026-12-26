import type { Session, TurnResult } from "@/lib/api/client";

export const streamingAudioSupported = () =>
  typeof MediaSource !== "undefined" && MediaSource.isTypeSupported("audio/mpeg");

type VoiceEvent = { session?: Session; mp3?: string; warning?: string; done?: boolean };

function waitForEvent(target: EventTarget, event: string, signal: AbortSignal) {
  return new Promise<void>((resolve, reject) => {
    if (signal.aborted) { reject(signal.reason); return; }
    const abort = () => reject(signal.reason);
    signal.addEventListener("abort", abort, { once: true });
    target.addEventListener(event, () => {
      signal.removeEventListener("abort", abort);
      resolve();
    }, { once: true, signal });
  });
}

export async function playVoiceResponse(
  response: Response,
  play: (url: string) => void,
  onSession: (session: Session) => void,
): Promise<TurnResult> {
  if (!response.headers.get("content-type")?.startsWith("application/x-ndjson")) {
    return response.json();
  }
  if (!response.body) throw new Error("The voice response was empty.");
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  const media = new MediaSource();
  const signal = AbortSignal.timeout(25000);
  let buffer: SourceBuffer | undefined;
  let session: Session | undefined;
  let warning: string | undefined;
  let done = false;
  let pending = "";
  try {
    while (true) {
      const next = await reader.read();
      if (next.done) break;
      const lines = (pending + next.value).split("\n");
      pending = lines.pop() ?? "";
      for (const line of lines) {
        if (!line) continue;
        const event: VoiceEvent = JSON.parse(line);
        if (event.session) { session = event.session; onSession(session); }
        if (event.warning) warning = event.warning;
        if (event.done) done = true;
        if (!event.mp3) continue;
        if (!buffer) {
          const opened = waitForEvent(media, "sourceopen", signal);
          play(URL.createObjectURL(media));
          await opened;
          buffer = media.addSourceBuffer("audio/mpeg");
        }
        const appended = waitForEvent(buffer, "updateend", signal);
        buffer.appendBuffer(Uint8Array.from(atob(event.mp3), char => char.charCodeAt(0)));
        await appended;
      }
    }
  } catch (error) {
    if (!session) throw error;
    warning = "The reply was saved. Use the play button to retry audio.";
  } finally {
    if (media.readyState === "open" && !buffer?.updating) media.endOfStream();
    void reader.cancel().catch(() => undefined);
  }
  if (!session) throw new Error("The voice response was interrupted. Retry your reply.");
  return { session, audio: null, warning: warning ?? (done ? null : "Audio was interrupted. Use the play button to retry.") };
}
