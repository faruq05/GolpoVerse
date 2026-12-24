import { useEffect, useMemo, useRef, useState } from "react";
import {
  ApiError, type Analysis, type Capabilities, cancelJob, createJob, fetchAudio, getCapabilities, getJob, type JobView,
  saveToken, takeToken,
} from "./api";
import { type Clip, type Gender, formatTime, LANGUAGE_NAMES, type Line, padWav, totalSeconds } from "./story";
import { SPEEDS, usePlayer } from "./usePlayer";

const MAX_CHARS = 20_000;
const JOB_KEY = "storyvoice.job";
const ACTIVE = new Set(["queued", "running"]);
takeToken();

export default function App() {
  const [text, setText] = useState("");
  const [language, setLanguage] = useState<"auto" | "bn" | "en">("auto");
  const [gender, setGender] = useState<Gender>("female");
  const [job, setJob] = useState<JobView | null>(null);
  const [clips, setClips] = useState<Record<number, Clip>>({});
  const [error, setError] = useState("");
  const [status, setStatus] = useState<Capabilities | ApiError | null>(null);
  const [token, setToken] = useState("");
  const fetching = useRef(new Set<number>());
  const current = useRef("");

  const running = job !== null && ACTIVE.has(job.status);

  const fail = (e: unknown) => setError(e instanceof Error ? e.message : String(e));

  const forget = () => {
    Object.values(clips).forEach((clip) => URL.revokeObjectURL(clip.url));
    setClips({});
    fetching.current.clear();
  };

  const refresh = () => getCapabilities().then(setStatus, (e: ApiError) => setStatus(e));

  useEffect(() => {
    refresh();
    const timer = setInterval(refresh, 8000);
    return () => clearInterval(timer);
  }, []);

  // After a refresh, pick up the job this browser started.
  useEffect(() => {
    const saved = localStorage.getItem(JOB_KEY);
    if (saved) {
      getJob(saved).then(setJob, (e) => {
        if (e instanceof ApiError && e.status === 404) localStorage.removeItem(JOB_KEY);
        else fail(e);
      });
    }
  }, []);

  // While the job runs, ask for its progress once a second.
  useEffect(() => {
    if (!job || !ACTIVE.has(job.status)) return;
    const timer = window.setTimeout(() => {
      getJob(job.id).then(setJob, (e) => {
        if (e instanceof ApiError && e.status === 404) {
          localStorage.removeItem(JOB_KEY);
          setJob(null);
        } else fail(e);
      });
    }, 1000);
    return () => window.clearTimeout(timer);
  }, [job]);

  // Download each line's audio once, as soon as the Companion has made it.
  useEffect(() => {
    if (!job) return;
    const jobId = job.id;
    current.current = jobId;
    job.lines.forEach((line, index) => {
      if (line.status !== "ready" || !line.audio_url || fetching.current.has(index)) return;
      fetching.current.add(index);
      fetchAudio(line.audio_url).then((wav) => {
        if (current.current !== jobId) return;
        const padded = padWav(wav, line.pause_before_ms, line.pause_after_ms);
        const url = URL.createObjectURL(new Blob([padded.data], { type: "audio/wav" }));
        setClips((previous) => ({ ...previous, [index]: { url, seconds: padded.seconds } }));
      }, () => fetching.current.delete(index));
    });
  }, [job]);

  const lines: Line[] = useMemo(() => (job?.lines ?? []).map((line, index): Line => {
    if (line.status === "ready") {
      const clip = clips[index];
      if (clip) return { status: "ready", clip };
      if (!line.audio_url) return { status: "failed", reason: "Audio was cleared from memory. Analyze the story again." };
      return { status: "generating" };
    }
    if (line.status === "generating") return { status: "generating" };
    if (line.status === "waiting") return { status: "waiting" };
    return { status: line.status, reason: line.reason };
  }), [job, clips]);

  const player = usePlayer(lines, running);
  const ready = lines.filter((line) => line.status === "ready").length;
  const total = totalSeconds(lines);

  const analyse = async () => {
    setError("");
    try {
      if (job && running) await cancelJob(job.id);
      forget();
      player.reset();
      const created = await createJob(text, language, gender);
      localStorage.setItem(JOB_KEY, created.id);
      setJob(created);
    } catch (e) {
      fail(e);
    }
  };

  const stop = async () => {
    if (!job) return;
    try {
      setJob(await cancelJob(job.id));
    } catch (e) {
      fail(e);
    }
  };

  const startOver = async () => {
    if (job && running) await cancelJob(job.id).catch(() => undefined);
    forget();
    player.reset();
    localStorage.removeItem(JOB_KEY);
    setJob(null);
  };

  const caps = status instanceof ApiError || status === null ? null : status;
  const needsToken = status instanceof ApiError && status.status === 401;
  const voice = caps?.speech_engines.find((engine) => engine.ready);
  const problems: string[] = [];
  if (status instanceof ApiError && !needsToken) problems.push(status.message);
  if (caps && !caps.ollama.reachable) problems.push("Ollama is not running. Start the Ollama app.");
  else if (caps && !caps.ollama.configured_model_available) {
    problems.push(`The story model is missing. Run: ollama pull ${caps.ollama.configured_model}`);
  }
  if (caps && !voice) problems.push(...caps.speech_engines.map((e) => `Voice not ready: ${e.problem}`));

  const statusText = (view: JobView): string => {
    if (view.status === "queued") return "Waiting for the Companion to finish another story.";
    if (view.status === "running") {
      const parts = view.total ? ` (part ${view.done} of ${view.total})` : "";
      return `${view.stage}${parts}. ${ready} of ${lines.length} lines ready.`;
    }
    if (view.status === "completed") return `Finished. ${ready} of ${lines.length} lines ready.`;
    if (view.status === "cancelled") return `Stopped. ${ready} of ${lines.length} lines ready.`;
    return `Failed: ${view.error}`;
  };

  return (
    <main>
      <header>
        <div className="brand">
          <img src="/logo.png" alt="" width="56" height="56" />
          <div>
            <h1>GolpoVerse</h1>
            <p className="tagline">Read · Listen · Feel</p>
          </div>
        </div>
        <p>Paste a Bangla or English story and listen to it. Everything runs on your computer.</p>
      </header>

      {problems.map((problem) => <p key={problem} className="alert">{problem}</p>)}
      {needsToken && (
        <form className="alert" onSubmit={(e) => { e.preventDefault(); saveToken(token); refresh(); }}>
          <p>This page needs the Companion token. Start the app with scripts\start-app.ps1, or paste the token from the auth_token file.</p>
          <input type="password" value={token} onChange={(e) => setToken(e.target.value)} aria-label="Companion token" />
          <button type="submit">Connect</button>
        </form>
      )}

      <section>
        <label htmlFor="story">Story</label>
        <textarea id="story" rows={10} maxLength={MAX_CHARS} value={text} dir="auto"
          onChange={(e) => setText(e.target.value)} placeholder="Paste your story here" />
        <div className="row">
          <button onClick={() => navigator.clipboard.readText().then(setText, () => setError("The browser did not allow reading the clipboard. Press Ctrl+V in the box."))}>Paste</button>
          <label>Language
            <select value={language} onChange={(e) => setLanguage(e.target.value as typeof language)}>
              <option value="auto">Automatic</option><option value="bn">Bangla</option><option value="en">English</option>
            </select>
          </label>
          <label>Narrator
            <select value={gender} onChange={(e) => setGender(e.target.value as Gender)}>
              <option value="female">Female</option><option value="male">Male</option>
            </select>
          </label>
          <button className="primary" onClick={analyse} disabled={!text.trim() || !caps}>Analyze</button>
          <span className="count">{text.length} / {MAX_CHARS}</span>
        </div>
        <p className="hint">Language and narrator apply to the next Analyze.</p>
        {error && <p className="alert" role="alert">{error}</p>}
      </section>

      {job && (
        <>
          <section>
            <h2>What the story is</h2>
            {job.analysis ? (
              <dl>
                <dt>Language</dt><dd>{LANGUAGE_NAMES[languageOf(job)]}</dd>
                <dt>Premise</dt><dd dir="auto">{job.analysis.premise || "Not found"}</dd>
                <dt>Mood</dt><dd dir="auto">{job.analysis.atmosphere || "Not found"}</dd>
                <dt>Characters</dt>
                <dd dir="auto">{characterList(job.analysis)}</dd>
              </dl>
            ) : <p>Reading the story…</p>}
            {job.warnings.map((w) => <p key={w} className="alert">{w}</p>)}
          </section>

          <section className="controls">
            <h2>Listen</h2>
            <div className="row">
              <span>Voice: {voice?.name ?? "not ready"}</span>
              {running && <button onClick={stop}>Stop</button>}
              <button onClick={startOver}>Start over</button>
            </div>

            <audio ref={player.audio} onEnded={player.onEnded} onTimeUpdate={player.onTimeUpdate} />
            <div className="row">
              <button onClick={() => player.skip(-1)} disabled={!ready}>Previous line</button>
              <button className="primary" onClick={() => player.setPlaying(!player.playing)} disabled={!ready && !player.playing}>
                {player.playing ? "Pause" : "Play"}
              </button>
              <button onClick={() => player.skip(1)} disabled={!ready}>Next line</button>
              <label>Speed
                <select value={player.speed} onChange={(e) => player.setSpeed(Number(e.target.value))}>
                  {SPEEDS.map((s) => <option key={s} value={s}>{s}x</option>)}
                </select>
              </label>
              <label>Volume
                <input type="range" min={0} max={1} step={0.05} value={player.volume}
                  onChange={(e) => player.setVolume(Number(e.target.value))} />
              </label>
            </div>
            <div className="row seek">
              <span>{formatTime(player.position / player.speed)}</span>
              <input type="range" aria-label="Position in the story" min={0} max={total || 1} step={0.1}
                value={Math.min(player.position, total)} disabled={!ready} onChange={(e) => player.seek(Number(e.target.value))} />
              <span>{formatTime(total / player.speed)}</span>
            </div>
            <p role="status">
              {statusText(job)}
              {player.waiting && " Waiting for the next line."}
            </p>
          </section>

          <section>
            <h2>Narration plan</h2>
            <ol className="plan">
              {job.lines.map((segment, i) => {
                const line = lines[i];
                return (
                  <li key={segment.segment_id} className={i === player.index && ready ? "current" : ""}>
                    <button className="line" disabled={line.status !== "ready"} dir="auto"
                      onClick={() => { player.goTo(i); player.setPlaying(true); }}>
                      {segment.source_text}
                    </button>
                    <div className="meta">
                      <span className="tag">{segment.emotion}</span>
                      <span>{segment.speaker}</span>
                      <span className={`state ${line.status}`}>{line.status}</span>
                      {segment.delivery && <span>{segment.delivery}</span>}
                      {(line.status === "failed" || line.status === "skipped") && <span className="reason">{line.reason}</span>}
                    </div>
                  </li>
                );
              })}
            </ol>
          </section>
        </>
      )}
    </main>
  );
}

function languageOf(job: JobView): "bn" | "en" | "mixed" | "und" {
  const detected = job.lines.map((line) => line.language);
  if (detected.length === 0) return "und";
  return detected.every((l) => l === detected[0]) ? detected[0] : "mixed";
}

function characterList(analysis: Analysis): string {
  return analysis.characters.map((c) => `${c.name} (${c.gender})`).join(", ") || "None found";
}
