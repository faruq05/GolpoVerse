# Installing StoryVoice on Windows

StoryVoice runs on your PC. The story text and the voice never leave it.

## What you need

- Windows 10 or 11, 64-bit.
- About 6 GB free: the language model (about 3 GB), the voice (about 2 GB) and the app.
- Ollama, from <https://ollama.com/download>. Install it first and open it once.
- Internet access for the first setup only.

## Install

1. Run `StoryVoice-Setup-<version>.exe`. No administrator rights are needed; it installs for your user.
2. Choose the options on the pages:
   - **Set up the language model and the voice now** (on by default). This downloads about 5 GB and
     checks each file. Turn it off to do it later from the Start menu.
   - **Start StoryVoice when I sign in to Windows** (off by default).
3. When setup finishes, open **StoryVoice** from the Start menu.

If Ollama is missing, setup says so and stops. Install Ollama, then open **Set up models again** from
the StoryVoice Start menu folder.

## Using it

- **Open StoryVoice** starts the Companion if needed and opens the page.
- **Start the Companion** and **Stop the Companion** control it without opening the page.
- The Chrome extension (in `extension`) needs the Companion running. Paste the token from
  `%LOCALAPPDATA%\StoryVoice\auth_token` on the extension's options page.

## Where things live

| What | Where |
|---|---|
| The app | `%LOCALAPPDATA%\Programs\StoryVoice` |
| Models (voice and decoder) | `%LOCALAPPDATA%\StoryVoice\models` |
| Token, logs, saved line audio | `%LOCALAPPDATA%\StoryVoice` |
| The language model | Ollama's own folder |

Saved line audio is deleted when the Companion stops, as is the audio held in memory.

## Uninstall

Use **Uninstall StoryVoice** in the Start menu, or Apps & features. The uninstaller asks whether to
delete the models and your data. Choose **No** to keep them, so a reinstall does not download them
again. Choose **Yes** to remove everything StoryVoice put on your PC. Ollama and its models are not
removed; remove them in Ollama if you want.

## Troubleshooting

- **"The Companion token is missing or wrong"** in the extension: copy the token again from the file
  above, or use Choose token file on the options page.
- **Port 8765 is in use**: stop the other program using it, or run `Get-NetTCPConnection -LocalPort 8765`
  to see which process holds it.
- **"StoryVoice could not start"**: read the log in `%LOCALAPPDATA%\StoryVoice\logs`.
- **Setup stopped partway**: run **Set up models again**. Files that are already complete and correct are
  kept, and damaged ones are downloaded again.
