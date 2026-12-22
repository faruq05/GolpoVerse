import { checkToken, EXTENSION_VERSION, health, loadSettings, versionProblem } from "../services/companion-client";

const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const token = $<HTMLInputElement>("token");
const narrator = $<HTMLSelectElement>("narrator");
const language = $<HTMLSelectElement>("language");
const report = (text: string) => { $("report").textContent = text; };
const message = (error: unknown) => (error instanceof Error ? error.message : String(error));

const SAMPLE = "The clinic had closed an hour ago, but Mara was still sitting in her car with the engine off. " +
  "Her phone rang. \"So? What did the doctor say?\" her brother asked.";

void loadSettings().then((settings) => {
  token.value = settings.token;
  narrator.value = settings.narrator;
  language.value = settings.language;
});

$("save").onclick = async () => {
  await chrome.storage.local.set({ token: token.value.trim(), narrator: narrator.value, language: language.value });
  report("Saved.");
};

$("test").onclick = async () => {
  try {
    const status = await health();
    await checkToken(token.value.trim());
    const problem = versionProblem(status.version);
    report(`Connected. Companion ${status.version}, extension ${EXTENSION_VERSION}.${problem ? `\n${problem}` : ""}`);
  } catch (error) {
    report(message(error));
  }
};

$("sample").onclick = async () => {
  await chrome.storage.local.set({ token: token.value.trim(), narrator: narrator.value, language: language.value });
  const reply = await chrome.runtime.sendMessage({ type: "listen", text: SAMPLE });
  report(reply?.ok ? "The player window is opening." : `Could not start: ${reply?.error ?? "no answer"}`);
};
