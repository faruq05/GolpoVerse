// Pure helpers for the page: timing and padding. No React, no network.

export type Language = "bn" | "en" | "mixed" | "und";
export type Gender = "female" | "male";

export const LANGUAGE_NAMES: Record<Language, string> = {
  bn: "Bangla",
  en: "English",
  mixed: "Mixed Bangla and English",
  und: "Unsupported",
};

export const MAX_PAUSE_MS = 700;

export interface Clip {
  url: string;
  seconds: number;
}

export type Line =
  | { status: "waiting" | "generating" }
  | { status: "ready"; clip: Clip }
  | { status: "failed" | "skipped"; reason: string };

/** Add the planned silence around a 16-bit mono WAV, so playback needs no timers. */
export function padWav(wav: ArrayBuffer, beforeMs: number, afterMs: number): { data: ArrayBuffer; seconds: number } {
  const header = new DataView(wav);
  const rate = header.getUint32(24, true);
  const samples = (ms: number) => Math.round((rate * Math.min(Math.max(ms, 0), MAX_PAUSE_MS)) / 1000);
  const before = samples(beforeMs) * 2;
  const after = samples(afterMs) * 2;
  const body = new Uint8Array(wav, 44);
  const data = new ArrayBuffer(44 + before + body.length + after);
  const bytes = new Uint8Array(data);
  bytes.set(new Uint8Array(wav, 0, 44));
  bytes.set(body, 44 + before);
  const view = new DataView(data);
  view.setUint32(4, data.byteLength - 8, true);
  view.setUint32(40, data.byteLength - 44, true);
  return { data, seconds: (data.byteLength - 44) / 2 / rate };
}

export const secondsOf = (line: Line) => (line.status === "ready" ? line.clip.seconds : 0);

export const totalSeconds = (lines: Line[]) => lines.reduce((sum, line) => sum + secondsOf(line), 0);

export const startOf = (lines: Line[], index: number) => totalSeconds(lines.slice(0, index));

/** Which ready line holds this moment of the story, and how far into it. */
export function locate(lines: Line[], seconds: number): { index: number; offset: number } | null {
  let start = 0;
  let last: { index: number; offset: number } | null = null;
  for (let index = 0; index < lines.length; index++) {
    const length = secondsOf(lines[index]);
    if (!length) continue;
    if (seconds < start + length) return { index, offset: Math.max(0, seconds - start) };
    start += length;
    last = { index, offset: Math.max(0, length - 0.05) };
  }
  return last;
}

/** The next line in a direction that is, or may still become, playable. */
export function step(lines: Line[], from: number, direction: 1 | -1): number | null {
  for (let index = from + direction; index >= 0 && index < lines.length; index += direction) {
    const { status } = lines[index];
    if (status !== "failed" && status !== "skipped") return index;
  }
  return null;
}

export function formatTime(seconds: number): string {
  const whole = Math.max(0, Math.round(seconds));
  return `${Math.floor(whole / 60)}:${String(whole % 60).padStart(2, "0")}`;
}
