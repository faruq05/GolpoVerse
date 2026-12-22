// The extension's only connection to the Companion. Every call goes to 127.0.0.1, and story text
// is sent nowhere else. The token is the one the user pasted on the options page.
import type { JobView } from "../../web-ui/src/api";

export const COMPANION = "http://127.0.0.1:8765";
export const EXTENSION_VERSION: string = chrome.runtime.getManifest().version;

export interface Settings {
  token: string;
  narrator: "female" | "male";
  language: "auto" | "bn" | "en";
}

export class CompanionError extends Error {
  constructor(public kind: "offline" | "token" | "server", message: string) {
    super(message);
  }
}

export async function loadSettings(): Promise<Settings> {
  return (await chrome.storage.local.get({ token: "", narrator: "female", language: "auto" })) as Settings;
}

async function request(path: string, init: RequestInit = {}, token = ""): Promise<Response> {
  let response: Response;
  try {
    response = await fetch(`${COMPANION}/api/v1${path}`, {
      ...init,
      headers: { ...(token ? { Authorization: `Bearer ${token}` } : {}), ...(init.headers ?? {}) },
    });
  } catch {
    throw new CompanionError("offline", "The StoryVoice Companion is not running on this computer.");
  }
  if (response.status === 401) {
    throw new CompanionError("token", "The Companion token is missing or wrong. Paste it on the StoryVoice options page.");
  }
  if (!response.ok) {
    const detail = await response.json().then((data) => data.detail, () => null);
    throw new CompanionError("server", typeof detail === "string" ? detail : `The Companion answered ${response.status}.`);
  }
  return response;
}

export async function health(): Promise<{ version: string }> {
  return (await request("/health")).json();
}

export async function checkToken(token: string): Promise<void> {
  await request("/capabilities", {}, token);
}

/** The extension and the Companion must agree on major.minor, or requests may not be understood. */
export function versionProblem(companion: string): string | null {
  const [major, minor] = companion.split(".");
  const [ourMajor, ourMinor] = EXTENSION_VERSION.split(".");
  return major === ourMajor && minor === ourMinor
    ? null
    : `Companion ${companion} and extension ${EXTENSION_VERSION} do not match. Update both.`;
}

export async function createJob(text: string, settings: Settings): Promise<JobView> {
  const body = JSON.stringify({ text, language: settings.language, gender: settings.narrator });
  return (await request("/jobs", { method: "POST", headers: { "Content-Type": "application/json" }, body }, settings.token)).json();
}

export async function getJob(id: string, token: string): Promise<JobView> {
  return (await request(`/jobs/${id}`, {}, token)).json();
}

export async function cancelJob(id: string, token: string): Promise<JobView> {
  return (await request(`/jobs/${id}/cancel`, { method: "POST" }, token)).json();
}

/** The Companion gives audio paths that start with /api/v1. */
export async function fetchAudio(path: string, token: string): Promise<ArrayBuffer> {
  return (await request(path.replace(/^\/api\/v1/, ""), {}, token)).arrayBuffer();
}
