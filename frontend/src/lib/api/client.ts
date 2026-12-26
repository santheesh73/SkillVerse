import type { components } from "./schema.generated";

type Schema = components["schemas"];
export type Session = Schema["SessionView"];
export type Language = Session["practice_language"];
export type Scenario = Schema["ScenarioView"];
export type Report = Schema["Report"];
export type Replay = Schema["ReplayView"];
export type Mastery = Schema["MasteryRow"];
export type Plan = Schema["Plan"];
export type TurnResult = Schema["TurnResult"];
export type SpeechResult = Schema["SpeechResult"];

export function answerForm(audio: Blob, requestId: string) {
  const body = new FormData();
  const extension = audio.type === "audio/webm" ? "webm" : audio.type === "audio/ogg" ? "ogg" : "wav";
  body.set("audio", audio, `response.${extension}`);
  body.set("request_id", requestId);
  return { method: "POST", body };
}

const base = process.env.NEXT_PUBLIC_API_URL || "/api/v1";
const tokenKey = "skillverse.demo.token";
let tokenRequest: Promise<string> | null = null;

export class ApiError extends Error {
  constructor(message: string, readonly status: number) {
    super(message);
  }
}

async function fetchResponse(path: string, options: RequestInit = {}, token?: string): Promise<Response> {
  const headers = new Headers(options.headers);
  if (options.body && !(options.body instanceof FormData)) headers.set("Content-Type", "application/json");
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const response = await fetch(`${base}${path}`, {
    ...options,
    headers,
    signal: options.signal ?? AbortSignal.timeout(45000),
    cache: "no-store",
  });
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    const message = body?.detail?.message ?? body?.detail ?? body?.message ?? body?.error?.message;
    throw new ApiError(typeof message === "string" ? message : "This request didn’t finish. Try again.", response.status);
  }
  return response;
}

async function request<T>(path: string, options: RequestInit = {}, token?: string): Promise<T> {
  const response = await fetchResponse(path, options, token);
  return response.status === 204 ? undefined as T : response.json() as Promise<T>;
}

function demoToken() {
  const existing = localStorage.getItem(tokenKey);
  if (existing) return Promise.resolve(existing);
  tokenRequest ??= request<Schema["DemoAccess"]>("/demo", { method: "POST" })
    .then(({ token }) => {
      localStorage.setItem(tokenKey, token);
      return token;
    })
    .finally(() => { tokenRequest = null; });
  return tokenRequest;
}

async function authenticated<T>(
  send: (path: string, options: RequestInit, token: string) => Promise<T>,
  path: string,
  options: RequestInit,
) {
  const token = await demoToken();
  try {
    return await send(path, options, token);
  } catch (error) {
    if (!(error instanceof ApiError) || error.status !== 401) throw error;
    if (localStorage.getItem(tokenKey) === token) localStorage.removeItem(tokenKey);
    return send(path, options, await demoToken());
  }
}

export const api = <T>(path: string, options: RequestInit = {}) =>
  authenticated(request<T>, path, options);
export const apiResponse = (path: string, options: RequestInit) =>
  authenticated(fetchResponse, path, options);

export const health = () => request<Schema["HealthView"]>("/health");
export const post = <T>(path: string, body?: object) => api<T>(path, {
  method: "POST", body: body ? JSON.stringify(body) : undefined,
});
export const describeError = (error: unknown) => error instanceof Error ? error.message : "Try again.";
export const languages = { "en-IN": "English", "ta-IN": "Tamil · தமிழ்" } as const;
