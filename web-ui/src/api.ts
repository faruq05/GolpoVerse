// Calls to the Companion on the same origin. Story text never leaves this computer.
import type { Gender, Language, Plan } from "./story";

const TOKEN_KEY = "storyvoice.token";

export interface Capabilities {
  ollama: { reachable: boolean; configured_model: string; configured_model_available: boolean };
  speech_engines: { name: string; ready: boolean; problem: string | null }[];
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

async function call(path: string, body?: unknown, signal?: AbortSignal): Promise<Response> {
  let response: Response;
  try {
    response = await fetch(`/api/v1${path}`, {
      method: body === undefined ? "GET" : "POST",
      headers: {
        Authorization: `Bearer ${localStorage.getItem(TOKEN_KEY) ?? ""}`,
        ...(body === undefined ? {} : { "Content-Type": "application/json" }),
      },
      body: body === undefined ? undefined : JSON.stringify(body),
      signal,
    });
  } catch (error) {
    if (signal?.aborted) throw error;
    throw new ApiError(0, "Cannot reach the Companion. Is it running?");
  }
  if (!response.ok) {
    const detail = await response.json().then((data) => data.detail, () => null);
    throw new ApiError(response.status, typeof detail === "string" ? detail : `Request failed (${response.status})`);
  }
  return response;
}

export const getCapabilities = async (): Promise<Capabilities> => (await call("/capabilities")).json();

export const getPlan = async (text: string, signal: AbortSignal): Promise<Plan> =>
  (await call("/plan", { text }, signal)).json();

export interface SpeechInput {
  text: string;
  language: Language;
  gender: Gender;
  emotion: string;
}

/** One line at a time: while the Companion is busy (429), wait and try again. */
export async function speak(input: SpeechInput, signal: AbortSignal): Promise<ArrayBuffer> {
  // The speech endpoint takes "auto" for mixed text and works it out itself.
  const language = input.language === "mixed" ? "auto" : input.language;
  for (let attempt = 0; ; attempt++) {
    try {
      return await (await call("/speech", { ...input, language }, signal)).arrayBuffer();
    } catch (error) {
      if (!(error instanceof ApiError && error.status === 429) || attempt >= 60) throw error;
      await new Promise((resolve) => setTimeout(resolve, 2000));
      signal.throwIfAborted();
    }
  }
}
