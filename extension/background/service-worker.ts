// Starts a story job for the selected text and opens the player window. The worker may stop at any
// time; the player keeps its own state and polls the Companion itself, so playback is not tied to it.
import { CompanionError, createJob, loadSettings } from "../services/companion-client";

const MENU_ID = "storyvoice-listen";
const MAX_CHARS = 20_000;

chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.create({ id: MENU_ID, title: "Listen with GolpoVerse", contexts: ["selection"] });
  // First run: take the user straight to the Connect button.
  void loadSettings().then((settings) => { if (!settings.token) void chrome.runtime.openOptionsPage(); });
});

chrome.contextMenus.onClicked.addListener((info) => {
  if (info.menuItemId === MENU_ID && info.selectionText) void listen(info.selectionText);
});

// The options page uses this to try the extension without a page selection.
chrome.runtime.onMessage.addListener((message, _sender, respond) => {
  if (message?.type !== "listen") return false;
  listen(String(message.text)).then(
    () => respond({ ok: true }),
    (error) => respond({ ok: false, error: String(error) }),
  );
  return true;
});

export async function listen(selection: string): Promise<void> {
  const text = selection.trim();
  if (!text) return openPlayer({ problem: "empty" });
  if (text.length > MAX_CHARS) return openPlayer({ problem: "long" });
  const settings = await loadSettings();
  if (!settings.token) return chrome.runtime.openOptionsPage();
  try {
    const job = await createJob(text, settings);
    await openPlayer({ job: job.id });
  } catch (error) {
    if (error instanceof CompanionError) return openPlayer({ problem: error.kind, message: error.message });
    return openPlayer({ problem: "server", message: String(error) });
  }
}

async function openPlayer(values: Record<string, string>): Promise<void> {
  const params = new URLSearchParams(values);
  await chrome.windows.create({
    url: chrome.runtime.getURL(`player/player.html?${params}`),
    type: "popup",
    width: 460,
    height: 400,
  });
}
