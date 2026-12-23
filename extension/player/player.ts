// The player window. It keeps its own state and asks the Companion for progress, so it keeps
// playing when the user changes tabs. Closing the window stops playback.
import type { JobView } from "../../web-ui/src/api";
import { type Clip, formatTime, type Line, locate, padWav, startOf, step, totalSeconds } from "../../web-ui/src/story";
import {
  cancelJob, CompanionError, fetchAudio, getJob, health, loadSettings, type Settings, versionProblem,
} from "../services/companion-client";

const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const params = new URLSearchParams(location.search);
const audio = new Audio();
const clips = new Map<number, Clip>();
const buffers = new Map<number, ArrayBuffer>(); // the same audio as WAV bytes, for the download
const fetching = new Set<number>();
const PROBLEMS: Record<string, string> = {
  offline: "The GolpoVerse Companion is not running. Start it from the GolpoVerse Start menu, then press Retry.",
  token: "The Companion token is missing or wrong. Paste it on the options page, then select the text again.",
  empty: "The selection was empty.",
  long: "The selection is longer than 20,000 characters. Select a shorter part.",
  server: "The Companion could not start the job.",
};

let jobId = params.get("job") ?? "";
let view: JobView | null = null;
let settings: Settings | null = null;
let trouble = "";
let versionWarning = "";
let current = -1;
let want = -1;
let waitingForClip = false;
let pendingSeek: number | null = null;
let speed = 1;

const running = () => view !== null && (view.status === "queued" || view.status === "running");
const message = (error: unknown) => (error instanceof Error ? error.message : String(error));

function linesOf(): Line[] {
  return (view?.lines ?? []).map((line, index): Line => {
    if (line.status === "ready") {
      const clip = clips.get(index);
      return clip ? { status: "ready", clip } : { status: "generating" };
    }
    if (line.status === "generating") return { status: "generating" };
    if (line.status === "waiting") return { status: "waiting" };
    return { status: line.status, reason: line.reason };
  });
}

function statusText(lineCount: number, ready: number): string {
  if (!view) return jobId ? "Connecting to the Companion…" : "";
  switch (view.status) {
    case "queued": return `Waiting for the Companion to finish another story. ${ready} of ${lineCount} lines ready.`;
    case "running": return `${view.stage}. ${ready} of ${lineCount} lines ready.`;
    case "completed": return `Finished. ${ready} of ${lineCount} lines ready.`;
    case "cancelled": return `Stopped. ${ready} of ${lineCount} lines ready.`;
    default: return `Failed: ${view.error}`;
  }
}

function render(): void {
  const lines = linesOf();
  const lineTotal = view?.total_lines || view?.lines.length || 0;
  const words = view?.words ?? 0;
  $("summary").textContent = lineTotal ? `This selection: ${lineTotal} ${lineTotal === 1 ? "line" : "lines"}, ${words} ${words === 1 ? "word" : "words"}.` : "";
  const total = totalSeconds(lines);
  const ready = lines.filter((line) => line.status === "ready").length;
  const seek = $<HTMLInputElement>("seek");
  const position = current >= 0 ? startOf(lines, current) + (audio.currentTime || 0) : 0;
  $("now").textContent = view && current >= 0 ? view.lines[current]?.source_text ?? "" : "";
  $("status").textContent = trouble || versionWarning || statusText(lineTotal, ready);
  $("play").textContent = audio.paused ? "Play" : "Pause";
  $<HTMLButtonElement>("stop").disabled = !running();
  $<HTMLButtonElement>("download").disabled = ready === 0;
  const pill = $("state");
  pill.dataset.state = view?.status ?? (trouble ? "error" : "idle");
  pill.textContent = view ? { queued: "Queued", running: "Making audio", completed: "Ready", cancelled: "Stopped", failed: "Failed" }[view.status] ?? view.status : trouble ? "Problem" : "Connecting";
  $("lineCount").textContent = `${ready} of ${lineTotal}`;
  const lineBar = document.querySelector<HTMLElement>(".lines")!;
  lineBar.setAttribute("aria-valuemax", String(lineTotal));
  lineBar.setAttribute("aria-valuenow", String(ready));
  $("lineBar").style.width = `${lineTotal ? (ready / lineTotal) * 100 : 0}%`;
  $("bar").style.width = `${total ? Math.min(100, (position / total) * 100) : 0}%`;
  $<HTMLButtonElement>("retry").hidden = !trouble;
  seek.max = String(total || 1);
  seek.value = String(Math.min(position, total));
  $("time").textContent = `${formatTime(position / speed)} / ${formatTime(total / speed)}`;
}

function fetchClips(token: string): void {
  if (!view) return;
  view.lines.forEach((line, index) => {
    if (line.status !== "ready" || !line.audio_url || clips.has(index) || fetching.has(index)) return;
    fetching.add(index);
    fetchAudio(line.audio_url, token).then((wav) => {
      const padded = padWav(wav, line.pause_before_ms, line.pause_after_ms);
      const url = URL.createObjectURL(new Blob([padded.data], { type: "audio/wav" }));
      clips.set(index, { url, seconds: padded.seconds });
      buffers.set(index, padded.data);
      render();
    }, () => fetching.delete(index));
  });
}

function playLine(index: number, at = 0, autoplay = true): void {
  want = index;
  const clip = clips.get(index);
  if (!clip) {
    waitingForClip = true; // play it as soon as it has been made
    render();
    return;
  }
  waitingForClip = false;
  current = index;
  audio.src = clip.url;
  audio.playbackRate = speed;
  pendingSeek = at;
  if (autoplay) {
    audio.play().catch(() => {
      trouble = "Press Play to start. The browser blocked autoplay.";
      render();
    });
  }
  render();
}

async function poll(): Promise<void> {
  settings ??= await loadSettings();
  if (!jobId) return render();
  try {
    view = await getJob(jobId, settings.token);
    trouble = "";
    fetchClips(settings.token);
    if (waitingForClip && clips.has(want)) playLine(want);
  } catch (error) {
    trouble = message(error);
    if (error instanceof CompanionError && error.kind === "server" && error.message.startsWith("No such job")) {
      view = null;
      jobId = "";
      return render(); // the Companion was restarted; there is nothing left to poll
    }
  }
  render();
  if (jobId && (!view || running() || trouble)) setTimeout(poll, trouble ? 3000 : 1000);
}

audio.addEventListener("loadedmetadata", () => {
  if (pendingSeek !== null) {
    audio.currentTime = pendingSeek;
    pendingSeek = null;
  }
});
audio.addEventListener("timeupdate", render);
audio.addEventListener("pause", render);
audio.addEventListener("play", () => {
  trouble = "";
  render();
});
audio.addEventListener("ended", () => {
  const next = step(linesOf(), current, 1);
  if (next !== null) playLine(next);
  else render();
});

$("play").onclick = () => {
  if (current >= 0 && audio.src) {
    if (audio.paused) void audio.play().catch(() => undefined);
    else audio.pause();
    return;
  }
  const first = linesOf().findIndex((line) => line.status === "ready");
  if (first >= 0) playLine(first);
  else {
    trouble = "Nothing is ready yet.";
    render();
  }
};
$("prev").onclick = () => {
  const target = step(linesOf(), current, -1);
  if (target !== null) playLine(target);
};
$("next").onclick = () => {
  const target = step(linesOf(), current, 1);
  if (target !== null) playLine(target);
};
$<HTMLSelectElement>("speed").onchange = (event) => {
  speed = Number((event.target as HTMLSelectElement).value);
  audio.playbackRate = speed;
  render();
};
$<HTMLInputElement>("seek").oninput = (event) => {
  const target = locate(linesOf(), Number((event.target as HTMLInputElement).value));
  if (!target) return;
  if (target.index === current && audio.src) {
    audio.currentTime = target.offset;
    render();
  } else {
    playLine(target.index, target.offset, !audio.paused);
  }
};
$("stop").onclick = async () => {
  audio.pause();
  want = -1;
  waitingForClip = false;
  if (settings && jobId) {
    try {
      view = await cancelJob(jobId, settings.token);
    } catch (error) {
      trouble = message(error);
    }
  }
  render();
};
$("retry").onclick = () => location.reload();
$<HTMLButtonElement>("download").onclick = () => {
  // Only what the user asks for is saved: one WAV of the lines ready so far, with the planned pauses.
  const parts = linesOf().map((_, index) => buffers.get(index)).filter((part): part is ArrayBuffer => !!part);
  if (!parts.length) return;
  const bodies = parts.map((part) => new Uint8Array(part, 44));
  const size = bodies.reduce((sum, body) => sum + body.length, 0);
  const wav = new ArrayBuffer(44 + size);
  const bytes = new Uint8Array(wav);
  bytes.set(new Uint8Array(parts[0], 0, 44));
  let offset = 44;
  for (const body of bodies) {
    bytes.set(body, offset);
    offset += body.length;
  }
  const view = new DataView(wav);
  view.setUint32(4, wav.byteLength - 8, true);
  view.setUint32(40, size, true);
  const url = URL.createObjectURL(new Blob([wav], { type: "audio/wav" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = `storyvoice-${(jobId || "story").slice(0, 8)}.wav`;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 10_000);
};
$("options").onclick = () => void chrome.runtime.openOptionsPage();
$("close").onclick = () => window.close();

async function start(): Promise<void> {
  const problem = params.get("problem");
  if (problem) {
    trouble = params.get("message") || PROBLEMS[problem] || PROBLEMS.server;
    $<HTMLButtonElement>("options").hidden = problem !== "token";
  }
  if (!jobId) return render();
  health().then((status) => {
    versionWarning = versionProblem(status.version) ?? "";
    render();
  }, () => undefined);
  await poll();
}

void start();
