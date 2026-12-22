// Calls to the Companion on the same origin. Story text never leaves this computer.
import type { Gender, Language } from "./story";

const TOKEN_KEY = "storyvoice.token";

export interface Capabilities {
  ollama: { reachable: boolean; configured_model: string; configured_model_available: boolean };
  speech_engines: { name: string; ready: boolean; problem: string | null }[];
}

export interface Analysis {
  premise: string;
  atmosphere: string;
  scene: string;
  emotional_arc: string;
  characters: { name: string; gender: string; description: string }[];
}

export interface JobLine {
  segment_id: string;
  source_text: string;
  language: Language;
  speaker: string;
  emotion: string;
  delivery: string;
  pause_before_ms: number;
  pause_after_ms: number;
  status: "waiting" | "generating" | "ready" | "failed" | "skipped";
  reason: string;
  audio_url: string | null;
}

export interface JobView {
  id: string;
  status: "queued" | "running" | "completed" | "failed" | "cancelled";
  stage: string;
  done: number;
  total: number;
  language: string;
  gender: string;
  error: string;
  warnings: string[];
  analysis: Analysis | null;
  lines: JobLine[];
  total_lines?: number; // every line the selection will make
  words?: number;
}

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

/** The start script passes the token after "#", which the browser never sends anywhere. */
export function takeToken(): string {
  const fromLink = new URLSearchParams(location.hash.slice(1)).get("token");
  if (fromLink) {
    localStorage.setItem(TOKEN_KEY, fromLink);
    history.replaceState(null, "", location.pathname);
  }
  return localStorage.getItem(TOKEN_KEY) ?? "";
}

export function saveToken(token: string): void {
  localStorage.setItem(TOKEN_KEY, token.trim());
}

async function request(path: string, init: RequestInit = {}): Promise<Response> {
  let response: Response;
  try {
    response = await fetch(path, {
      ...init,
      headers: { Authorization: `Bearer ${localStorage.getItem(TOKEN_KEY) ?? ""}`, ...(init.headers ?? {}) },
    });
  } catch {
    throw new ApiError(0, "Cannot reach the Companion. Is it running?");
  }
  if (!response.ok) {
    const detail = await response.json().then((data) => data.detail, () => null);
    throw new ApiError(response.status, typeof detail === "string" ? detail : `Request failed (${response.status})`);
  }
  return response;
}

const api = (path: string, init?: RequestInit) => request(`/api/v1${path}`, init);
const postJson = (body: unknown): RequestInit => ({
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

export const getCapabilities = async (): Promise<Capabilities> => (await api("/capabilities")).json();

export const createJob = async (text: string, language: string, gender: Gender): Promise<JobView> =>
  (await api("/jobs", postJson({ text, language, gender }))).json();

export const getJob = async (id: string): Promise<JobView> => (await api(`/jobs/${id}`)).json();

export const cancelJob = async (id: string): Promise<JobView> =>
  (await api(`/jobs/${id}/cancel`, { method: "POST" })).json();

/** audio_url is the full path the Companion gave for one line. */
export const fetchAudio = async (url: string): Promise<ArrayBuffer> => (await request(url)).arrayBuffer();
