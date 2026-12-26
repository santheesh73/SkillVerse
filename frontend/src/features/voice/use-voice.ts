"use client";

import { useCallback, useEffect, useRef, useState } from "react";

const sampleRate = 16000;
const maxSeconds = 25;
const opusContainers = ["audio/webm;codecs=opus", "audio/ogg;codecs=opus"];

async function toWav(blob: Blob) {
  const decoder = new AudioContext();
  try {
    const decoded = await decoder.decodeAudioData(await blob.arrayBuffer());
    const offline = new OfflineAudioContext(1, Math.max(1, Math.round(decoded.duration * sampleRate)), sampleRate);
    const source = offline.createBufferSource();
    source.buffer = decoded;
    source.connect(offline.destination);
    source.start();
    const samples = (await offline.startRendering()).getChannelData(0);
    const view = new DataView(new ArrayBuffer(44 + samples.length * 2));
    const label = (offset: number, value: string) => {
      for (let index = 0; index < value.length; index++) view.setUint8(offset + index, value.charCodeAt(index));
    };
    label(0, "RIFF");
    view.setUint32(4, view.byteLength - 8, true);
    label(8, "WAVEfmt ");
    view.setUint32(16, 16, true);
    view.setUint16(20, 1, true);
    view.setUint16(22, 1, true);
    view.setUint32(24, sampleRate, true);
    view.setUint32(28, sampleRate * 2, true);
    view.setUint16(32, 2, true);
    view.setUint16(34, 16, true);
    label(36, "data");
    view.setUint32(40, samples.length * 2, true);
    samples.forEach((sample, index) => {
      const peak = Math.max(-1, Math.min(1, sample));
      view.setInt16(44 + index * 2, peak * (peak < 0 ? 32768 : 32767), true);
    });
    return new Blob([view.buffer], { type: "audio/wav" });
  } finally {
    await decoder.close();
  }
}

type Capture = {
  recorder: MediaRecorder; stream: MediaStream; context: AudioContext;
  frame: number; timer: ReturnType<typeof setTimeout>; canceled: boolean;
  startedAt: number; durationMs: number;
};

export function useVoice(onCapture: (audio: Blob) => void) {
  const [recording, setRecording] = useState(false);
  const [preparing, setPreparing] = useState(false);
  const [level, setLevel] = useState(0);
  const [waveform, setWaveform] = useState<number[]>([]);
  const [issue, setIssue] = useState("");
  const active = useRef<Capture | null>(null);
  const pending = useRef(false);
  const alive = useRef(true);
  const receive = useRef(onCapture);
  useEffect(() => { receive.current = onCapture; }, [onCapture]);

  const stop = useCallback((cancel = false) => {
    const capture = active.current;
    if (!capture) return;
    active.current = null;
    capture.canceled = cancel;
    capture.durationMs = performance.now() - capture.startedAt;
    clearTimeout(capture.timer);
    cancelAnimationFrame(capture.frame);
    if (capture.recorder.state !== "inactive") capture.recorder.stop();
    capture.stream.getTracks().forEach(track => track.stop());
    void capture.context.close().catch(() => undefined);
    if (alive.current) {
      setRecording(false);
      setLevel(0);
      setWaveform([]);
    }
  }, []);

  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
      stop(true);
    };
  }, [stop]);

  async function start() {
    if (active.current || pending.current) return;
    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") {
      setIssue("This browser can’t record here. You can type your answer below.");
      return;
    }
    pending.current = true;
    setPreparing(true);
    setIssue("");
    let stream: MediaStream | undefined;
    let context: AudioContext | undefined;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, echoCancellation: true } });
      if (!alive.current) { stream.getTracks().forEach(track => track.stop()); return; }
      const opus = opusContainers.find(mimeType => MediaRecorder.isTypeSupported(mimeType));
      const recorder = opus
        ? new MediaRecorder(stream, { mimeType: opus, audioBitsPerSecond: 32000 })
        : new MediaRecorder(stream);
      context = new AudioContext();
      const analyser = context.createAnalyser();
      analyser.fftSize = 256;
      context.createMediaStreamSource(stream).connect(analyser);
      const data = new Float32Array(analyser.fftSize);
      const spectrum = new Uint8Array(analyser.frequencyBinCount);
      let lastUpdate = 0;
      const chunks: Blob[] = [];
      const capture: Capture = {
        recorder, stream, context, frame: 0, timer: setTimeout(() => stop(), maxSeconds * 1000),
        canceled: false, startedAt: performance.now(), durationMs: 0,
      };
      active.current = capture;
      recorder.ondataavailable = event => { if (event.data.size) chunks.push(event.data); };
      recorder.onerror = () => {
        stop(true);
        setIssue("Recording stopped unexpectedly. Try the microphone again or type your answer.");
      };
      recorder.onstop = async () => {
        if (!alive.current || capture.canceled) return;
        setPreparing(true);
        try {
          const clip = new Blob(chunks, { type: recorder.mimeType || chunks[0]?.type });
          if (!clip.size || capture.durationMs < 100) {
            setIssue("The recording was too short. Try again or type your answer.");
            return;
          }
          const mime = clip.type.split(";")[0];
          const audio = mime === "audio/webm" || mime === "audio/ogg"
            ? new Blob([clip], { type: mime })
            : await toWav(clip);
          if (alive.current) receive.current(audio);
        } catch {
          if (alive.current) setIssue("The recording couldn’t be read. Try again or type your answer.");
        } finally {
          if (alive.current) setPreparing(false);
        }
      };
      recorder.start();
      setRecording(true);
      function tick(time = 0) {
        if (active.current !== capture) return;
        if (time - lastUpdate >= 65) {
          lastUpdate = time;
          analyser.getFloatTimeDomainData(data);
          analyser.getByteFrequencyData(spectrum);
          const rms = Math.sqrt(data.reduce((sum, value) => sum + value * value, 0) / data.length);
          setLevel(Math.min(1, rms * 6));
          setWaveform(Array.from({ length: 24 }, (_, index) => {
            const start = index * 3;
            return Math.max(spectrum[start], spectrum[start + 1], spectrum[start + 2]) / 255;
          }));
        }
        capture.frame = requestAnimationFrame(tick);
      }
      tick();
    } catch {
      if (active.current) stop(true);
      else {
        stream?.getTracks().forEach(track => track.stop());
        void context?.close().catch(() => undefined);
      }
      if (alive.current) setIssue("Microphone access failed. Check your browser permissions or type your answer.");
    } finally {
      pending.current = false;
      if (alive.current) setPreparing(false);
    }
  }

  return { recording, preparing, level, waveform, issue, start, stop };
}

export function usePlayback() {
  const current = useRef<HTMLAudioElement | null>(null);
  const [speaking, setSpeaking] = useState(false);
  const [levels, setLevels] = useState<number[]>([]);
  const frame = useRef<number>(0);
  const [issue, setIssue] = useState("");
  const stop = useCallback(() => {
    const audio = current.current;
    if (audio) {
      current.current = null;
      audio.pause();
      if (audio.src.startsWith("blob:")) URL.revokeObjectURL(audio.src);
      audio.removeAttribute("src");
    }
    cancelAnimationFrame(frame.current);
    setLevels([]);
    setSpeaking(false);
  }, []);
  useEffect(() => () => {
    cancelAnimationFrame(frame.current);
    const audio = current.current;
    audio?.pause();
    if (audio?.src.startsWith("blob:")) URL.revokeObjectURL(audio.src);
    current.current = null;
  }, []);
  function play(url: string) {
    stop();
    setIssue("");
    const audio = new Audio(url);
    current.current = audio;
    const end = () => { if (current.current === audio) stop(); };
    const fail = () => {
      if (current.current !== audio) return;
      end();
      setIssue("Audio playback is unavailable. The transcript is still visible.");
    };
    audio.onended = end;
    audio.onerror = fail;
    setSpeaking(true);
    void audio.play().then(async () => {
      if (current.current !== audio || !url.startsWith("data:audio/wav;base64,")) return;
      const decoder = new AudioContext();
      try {
        const encoded = url.slice(url.indexOf(",") + 1);
        const bytes = Uint8Array.from(atob(encoded), char => char.charCodeAt(0));
        const buffer = await decoder.decodeAudioData(bytes.buffer);
        const samples = buffer.getChannelData(0);
        let lastUpdate = 0;
        function read(time: number) {
          if (current.current !== audio || audio.ended || audio.paused) return;
          if (time - lastUpdate >= 55) {
            lastUpdate = time;
            const offset = Math.floor(audio.currentTime * buffer.sampleRate);
            setLevels(Array.from({ length: 19 }, (_, band) => {
              const start = offset + (band - 9) * 144;
              let power = 0;
              for (let index = 0; index < 144; index += 8) {
                const sample = samples[start + index] ?? 0;
                power += sample * sample;
              }
              return Math.min(1, Math.sqrt(power / 18) * 3);
            }));
          }
          frame.current = requestAnimationFrame(read);
        }
        read(performance.now());
      } finally {
        await decoder.close();
      }
    }, fail).catch(() => {
      // Playback remains available when visualization decoding fails.
    });
  }
  return { play, stop, speaking, issue, levels };
}
