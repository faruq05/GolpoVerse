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
const fetching = new Set<number>();
const PROBLEMS: Record<string, string> = {
  offline: "The StoryVoice Companion is not running. Start it with scripts\\start-app.ps1, then press Retry.",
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
  const total = totalSeconds(lines);
  const ready = lines.filter((line) => line.status === "ready").length;
  const seek = $<HTMLInputElement>("seek");
  const position = current >= 0 ? startOf(lines, current) + (audio.currentTime || 0) : 0;
  $("now").textContent = view && current >= 0 ? view.lines[current]?.source_text ?? "" : "";
  $("status").textContent = trouble || versionWarning || statusText(lines.length, ready);
  $("play").textContent = audio.paused ? "Play" : "Pause";
  $<HTMLButtonElement>("stop").disabled = !running();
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
