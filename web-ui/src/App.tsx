import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError, type Capabilities, getCapabilities, getPlan, saveToken, speak, takeToken } from "./api";
import {
  formatTime, type Gender, genderOf, LANGUAGE_NAMES, languageFor, type Line, padWav, type Plan, totalSeconds,
} from "./story";
import { SPEEDS, usePlayer } from "./usePlayer";

const MAX_CHARS = 20_000;
takeToken();

export default function App() {
  const [text, setText] = useState("");
  const [plan, setPlan] = useState<Plan | null>(null);
  const [lines, setLines] = useState<Line[]>([]);
  const [language, setLanguage] = useState<"auto" | "bn" | "en">("auto");
  const [gender, setGender] = useState<Gender>("female");
  const [busy, setBusy] = useState<"analysing" | "generating" | null>(null);
  const [elapsed, setElapsed] = useState(0);
  const [error, setError] = useState("");
  const [status, setStatus] = useState<Capabilities | ApiError | null>(null);
  const [token, setToken] = useState("");
  const task = useRef<AbortController | null>(null);
  const linesRef = useRef<Line[]>([]);
  const player = usePlayer(lines, busy === "generating");

  const refresh = useCallback(() => {
    getCapabilities().then(setStatus, (e: ApiError) => setStatus(e));
  }, []);

  useEffect(() => {
    refresh();
    const timer = setInterval(refresh, 8000);
    return () => clearInterval(timer);
  }, [refresh]);

  useEffect(() => {
    if (!busy) return;
    setElapsed(0);
    const timer = setInterval(() => setElapsed((s) => s + 1), 1000);
    return () => clearInterval(timer);
  }, [busy]);

  const put = (next: Line[]) => {
    linesRef.current = next;
    setLines(next);
  };
  const putLine = (at: number, line: Line) => put(linesRef.current.map((old, i) => (i === at ? line : old)));

  const stop = () => {
    task.current?.abort();
    task.current = null;
    setBusy(null);
    put(linesRef.current.map((l) => (l.status === "generating" ? { status: "waiting" } : l)));
  };

  const discardAudio = () => {
    stop();
    player.reset();
    linesRef.current.forEach((l) => l.status === "ready" && URL.revokeObjectURL(l.clip.url));
    put(linesRef.current.map(() => ({ status: "waiting" })));
  };

  const editText = (value: string) => {
    setText(value);
    if (plan) {
      discardAudio();
      setPlan(null);
      put([]);
    }
  };

  const fail = (e: unknown) => setError(e instanceof Error ? e.message : String(e));

  const analyse = async () => {
    discardAudio();
    setError("");
    setPlan(null);
    put([]);
    const controller = new AbortController();
    task.current = controller;
    setBusy("analysing");
    try {
      const result = await getPlan(text, controller.signal);
      put(result.segments.map(() => ({ status: "waiting" })));
      setPlan(result);
    } catch (e) {
      if (!controller.signal.aborted) fail(e);
    } finally {
      if (task.current === controller) setBusy(null);
    }
  };

  /** Make the audio that is still missing, in story order, and start playing with the first line. */
  const generate = async () => {
    if (!plan) return;
    setError("");
    const controller = new AbortController();
    task.current = controller;
    setBusy("generating");
    player.setPlaying(true);
    for (let i = 0; i < plan.segments.length && !controller.signal.aborted; i++) {
      if (linesRef.current[i].status === "ready") continue;
      const segment = plan.segments[i];
      const spoken = languageFor(language, segment.language);
      if (!spoken) {
        putLine(i, { status: "skipped", reason: "Not Bangla or English. Choose a language to read it anyway." });
        continue;
      }
      putLine(i, { status: "generating" });
      try {
        const wav = await speak({
          text: segment.source_text,
          language: spoken,
          gender: genderOf(segment.speaker, plan.analysis.characters, gender),
          emotion: segment.emotion,
        }, controller.signal);
        const padded = padWav(wav, segment.pause_before_ms, segment.pause_after_ms);
        const url = URL.createObjectURL(new Blob([padded.data], { type: "audio/wav" }));
        putLine(i, { status: "ready", clip: { url, seconds: padded.seconds } });
      } catch (e) {
        if (controller.signal.aborted) break;
        putLine(i, { status: "failed", reason: e instanceof Error ? e.message : String(e) });
        // Without a connection or a token every other line would fail the same way.
        if (e instanceof ApiError && (e.status === 0 || e.status === 401)) {
          fail(e);
          break;
        }
      }
    }
    if (task.current === controller) setBusy(null);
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

  const ready = lines.filter((l) => l.status === "ready").length;
  const missing = lines.some((l) => l.status === "waiting" || l.status === "failed");
  const total = totalSeconds(lines);

  return (
    <main>
      <header>
        <h1>StoryVoice</h1>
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
          onChange={(e) => editText(e.target.value)} placeholder="Paste your story here" />
        <div className="row">
          <button onClick={() => navigator.clipboard.readText().then(editText, () => setError("The browser did not allow reading the clipboard. Press Ctrl+V in the box."))}>Paste</button>
          <button className="primary" onClick={analyse} disabled={!text.trim() || busy !== null || !caps}>Analyze</button>
          {busy === "analysing" && <><span role="status">Reading the story… {formatTime(elapsed)}</span><button onClick={stop}>Cancel</button></>}
          <span className="count">{text.length} / {MAX_CHARS}</span>
        </div>
        {error && <p className="alert" role="alert">{error}</p>}
      </section>

      {plan && (
        <>
          <section>
            <h2>What the story is</h2>
            <dl>
              <dt>Language</dt><dd>{LANGUAGE_NAMES[plan.language]}</dd>
              <dt>Premise</dt><dd dir="auto">{plan.analysis.premise || "Not found"}</dd>
              <dt>Mood</dt><dd dir="auto">{plan.analysis.atmosphere || "Not found"}</dd>
              <dt>Characters</dt>
              <dd dir="auto">{plan.analysis.characters.map((c) => `${c.name} (${c.gender})`).join(", ") || "None found"}</dd>
            </dl>
            {plan.warnings.map((w) => <p key={w} className="alert">{w}</p>)}
          </section>

          <section className="controls">
            <h2>Listen</h2>
            <div className="row">
              <label>Language
                <select value={language} onChange={(e) => { discardAudio(); setLanguage(e.target.value as typeof language); }}>
                  <option value="auto">Automatic</option><option value="bn">Bangla</option><option value="en">English</option>
                </select>
              </label>
              <label>Narrator
                <select value={gender} onChange={(e) => { discardAudio(); setGender(e.target.value as Gender); }}>
                  <option value="female">Female</option><option value="male">Male</option>
                </select>
              </label>
              <span>Voice: {voice?.name ?? "not ready"}</span>
              {busy === "generating"
                ? <button onClick={stop}>Stop generating</button>
                : missing && <button className="primary" onClick={generate} disabled={!voice}>{ready ? "Generate the rest" : "Generate and play"}</button>}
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
              {ready} of {lines.length} lines ready.
              {busy === "generating" && ` Making audio, ${formatTime(elapsed)} so far.`}
              {player.waiting && " Waiting for the next line."}
            </p>
          </section>

          <section>
            <h2>Narration plan</h2>
            <ol className="plan">
              {plan.segments.map((segment, i) => {
                const line = lines[i];
                if (!line) return null;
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
