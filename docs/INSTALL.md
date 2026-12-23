# Installing GolpoVerse on Windows

GolpoVerse runs on your PC. The story text and the voice never leave it.

## What you need

- Windows 10 or 11, 64-bit.
- About 6 GB free: the language model (about 3 GB), the voice (about 2 GB) and the app.
- Ollama. Setup downloads and installs it if it is missing.
- Internet access for the first setup only.

## Install

The installer is not code-signed. If Windows SmartScreen says "Windows protected your PC", choose
**More info**, then **Run anyway**, only for a file from this project's GitHub releases page
(`docs/CODE_SIGNING.md`).

1. Run `GolpoVerse-Setup-<version>.exe`. No administrator rights are needed; it installs for your user.
2. Choose the options on the pages:
   - **Set up the language model and the voice now** (on by default). This downloads about 5 GB and
     checks each file. Turn it off to do it later from the Start menu.
   - **Start GolpoVerse when I sign in to Windows** (off by default).
3. When setup finishes, open **GolpoVerse** from the Start menu.

If setup fails, the window says why. Fix it, then open **Set up GolpoVerse again** from the Start menu.

## Chrome extension

The installer copies the extension into `{app}\extension` (the program folder, `%LOCALAPPDATA%\Programs\GolpoVerse\extension`).
At the end of setup, Chrome and that folder open. Then:

1. Type `chrome://extensions` in Chrome and turn on **Developer mode** (top right).
2. Click **Load unpacked** and choose the `extension` folder.
3. The options page opens. Click **Connect**, check that the code matches, and choose **Yes** in the
   GolpoVerse window. (The token file still works as a fallback, under the same page.)

After that, select text on any page, right-click, and choose **Listen with GolpoVerse**.

Chrome only loads an unpacked extension after these clicks. To remove them, the extension must be published
to the Chrome Web Store (see `docs/RELEASE.md`).

## Using it

- **Open GolpoVerse** starts the Companion if needed and opens the page.
- **Start the Companion** and **Stop the Companion** control it without opening the page.
- The Chrome extension needs the Companion running.

## Where things live

| What | Where |
|---|---|
| The app | `%LOCALAPPDATA%\Programs\GolpoVerse` |
| Models (voice and decoder) | `%LOCALAPPDATA%\StoryVoice\models` |
| Token, logs, saved line audio | `%LOCALAPPDATA%\StoryVoice` |
| The language model | Ollama's own folder |

Saved line audio is deleted when the Companion stops, as is the audio held in memory.

## Uninstall

Use **Uninstall GolpoVerse** in the Start menu, or Apps & features. The uninstaller asks whether to
delete the models and your data. Choose **No** to keep them, so a reinstall does not download them
again. Choose **Yes** to remove everything GolpoVerse put on your PC. Ollama itself stays.

## Troubleshooting

- **"The Companion token is missing or wrong"** in the extension: copy the token again from the file
  above, or use Choose token file on the options page.
- **Port 8765 is in use**: stop the other program using it, or run `Get-NetTCPConnection -LocalPort 8765`
  to see which process holds it.
- **"GolpoVerse could not start"**: read the log in `%LOCALAPPDATA%\StoryVoice\logs`.
- **Setup stopped partway**: run **Set up GolpoVerse again**. Files that are already complete and correct are
  kept, and damaged ones are downloaded again.
