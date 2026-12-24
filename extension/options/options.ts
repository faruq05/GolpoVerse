import {
  claimToken, EXTENSION_VERSION, health, loadSettings, requestPairing, versionProblem,
} from "../services/companion-client";

const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const token = $<HTMLInputElement>("token");
const narrator = $<HTMLSelectElement>("narrator");
const language = $<HTMLSelectElement>("language");
const fingerprint = $<HTMLParagraphElement>("fingerprint");
const tokenFile = $<HTMLInputElement>("tokenFile");
async function showFingerprint(value: string): Promise<void> {
  const digest = new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(value.trim())));
  const hex = Array.from(digest, (b) => b.toString(16).padStart(2, "0")).join("").slice(0, 12);
  fingerprint.textContent = `The box holds ${value.trim().length} characters (fingerprint ${hex}).`;
}
tokenFile.onchange = async () => {
  const file = tokenFile.files?.[0];
  if (!file) return;
  token.value = (await file.text()).trim();
  await showFingerprint(token.value);
  report("Token read from the file. Click Save, then Test connection.");
};
token.oninput = () => void showFingerprint(token.value);
const report = (text: string) => { $("report").textContent = text; };
/** The status pill: "idle" (not connected), "connected" (slides to amber), or "problem" (slides to red). */
function showState(state: "idle" | "connected" | "problem", text: string): void {
  $("pill").dataset.state = state;
  $("pillLabel").textContent = state === "connected" ? "Connected" : state === "problem" ? "Problem" : "Not connected";
  $("knob").textContent = state === "connected" ? "✓" : state === "problem" ? "!" : "○";
  $("statusText").textContent = text;
  $("step2").classList.toggle("done", state === "connected");
  $("step1").classList.toggle("done", state === "connected");
}
const message = (error: unknown) => (error instanceof Error ? error.message : String(error));

const SAMPLE = "The clinic had closed an hour ago, but Mara was still sitting in her car with the engine off. " +
  "Her phone rang. \"So? What did the doctor say?\" her brother asked.";

void loadSettings().then((settings) => {
  token.value = settings.token;
  if (settings.token) showState("connected", "Saved. Test the connection any time.");
  narrator.value = settings.narrator;
  language.value = settings.language;
});

$("connect").onclick = async () => {
  const button = $<HTMLButtonElement>("connect");
  button.disabled = true;
  try {
    const pairing = await requestPairing();
    report(`A GolpoVerse window opened on this computer. Check that it shows code ${pairing.code}, then choose Yes.`);
    token.value = await claimToken(pairing);
    await chrome.storage.local.set({ token: token.value, narrator: narrator.value, language: language.value });
    showState("connected", "Connected. Right-click selected text to listen.");
    report("Connected. Select text on any page, right-click and choose Listen with GolpoVerse.");
  } catch (error) {
    showState("problem", "Could not connect.");
    report(message(error));
  } finally {
    button.disabled = false;
  }
};

$("save").onclick = async () => {
  await chrome.storage.local.set({ token: token.value.trim(), narrator: narrator.value, language: language.value });
  report("Saved.");
};

$("test").onclick = async () => {
  const typed = token.value.trim();
  if (!typed) return report("The Companion token box is empty. Paste the token from the file, then click Save.");
  try {
    // A direct request, so the report says exactly what was sent and what came back.
    const response = await fetch("http://127.0.0.1:8765/api/v1/capabilities", {
      headers: { Authorization: `Bearer ${typed}` },
    });
    if (response.status === 401) {
      return report(`The Companion refused this token (401). The box holds ${typed.length} characters. The token file must hold the same value: copy it again from %LOCALAPPDATA%\\StoryVoice\\auth_token.`);
    }
    if (!response.ok) return report(`The Companion answered ${response.status}.`);
    const status = await health();
    const problem = versionProblem(status.version);
    showState("connected", "Connected. The Companion answered the test.");
    report(`Connected. Companion ${status.version}, extension ${EXTENSION_VERSION}.${problem ? `\n${problem}` : ""}`);
  } catch (error) {
    report(`Could not reach the Companion on 127.0.0.1:8765. Start it from the GolpoVerse Start menu. (${message(error)})`);
  }
};

$("sample").onclick = async () => {
  await chrome.storage.local.set({ token: token.value.trim(), narrator: narrator.value, language: language.value });
  const reply = await chrome.runtime.sendMessage({ type: "listen", text: SAMPLE });
  report(reply?.ok ? "The player window is opening." : `Could not start: ${reply?.error ?? "no answer"}`);
};
