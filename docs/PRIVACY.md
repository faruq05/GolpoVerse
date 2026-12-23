# GolpoVerse privacy

GolpoVerse works on your computer. Your story text, the narration plan and the generated audio stay on
it. The app has no accounts, no analytics and no advertising.

## What the Companion does

- Listens only on `127.0.0.1` (this computer), on port 8765 by default. It does not accept connections
  from other computers on your network.
- Every request needs a token from `%LOCALAPPDATA%\StoryVoice\auth_token`. Other programs on the PC can
  read that file; keep your Windows account private.
- The extension can get the token without a file: you click Connect and then Yes in a Windows window
  on this computer. Nothing is handed over without that Yes.
- Sends story text only to Ollama on this computer. The Companion accepts only a loopback (`http://127.0.0.1`)
  address for Ollama.

## What the Chrome extension does

- Asks for two Chrome permissions: **context menus** (the "Listen with GolpoVerse" item) and **storage**
  (your token, narrator and language). It can talk only to `http://127.0.0.1:8765`.
- Reads the text you select, and only when you choose "Listen with GolpoVerse". It does not read pages
  in the background.
- Stores the token in Chrome's extension storage on this computer.

## What is stored on your PC

| What | Where | How long |
|---|---|---|
| Token | `%LOCALAPPDATA%\StoryVoice\auth_token` | until you delete it or uninstall |
| Finished line audio | `%LOCALAPPDATA%\StoryVoice\cache` | deleted when the Companion stops |
| Finished jobs and audio in memory | the Companion's memory | 2 hours after the job finishes, or until the Companion stops |
| Logs | `%LOCALAPPDATA%\StoryVoice\logs` | kept until you delete them |
| Models | `%LOCALAPPDATA%\StoryVoice\models` and Ollama's folder | until you uninstall or delete them |

Audio you download from the player is saved wherever your browser puts downloads. GolpoVerse never
deletes that file.

## Internet use

- **Setup only** (when you choose it): downloads Ollama from ollama.com if it is missing, the audio decoder
  and the voice model from Hugging Face, and the language model through Ollama.
- **Chrome Web Store** (when you install the extension from it): Chrome's own update checks.
- Nothing else. Reading and listening need no internet.

## Logs

Logs record events and errors. Story text in logs has not been checked yet, so check a log before you share
it with anyone.
