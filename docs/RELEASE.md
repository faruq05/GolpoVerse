# Release checklist

## Versions

- Companion `companion/app/__init__.py` and extension `extension/manifest.json` share major.minor.
  The options page warns when they do not match. Bump both together.
- Installer version is passed to `packaging/build-installer.ps1 -Version`.

## Build

1. `packaging\build-installer.ps1 -Version <x.y.z>`: Companion folder, then `GolpoVerse-Setup-<x.y.z>.exe`.
2. `packaging\build-extension-zip.ps1`: `GolpoVerse-extension-<x.y.z>.zip` for the store.
3. `cd companion; .venv\Scripts\python.exe -m pytest` and `cd web-ui; npm test` must pass.

## Installer review (every release)

Status for 0.1.0, reviewed 2026-12-23 on the development PC.

| Check | Result |
|---|---|
| Dependencies included or installed | The Companion, page and extension are bundled. Setup installs Ollama if missing (only if signed by Ollama), then the language model and voice. The Ollama install step has not been run, because this PC already has it. |
| No development-machine paths or settings | None found in the built files. The dev server origin is off in the installed program. |
| Models and checksums | Decoder and voice are checked by SHA-256 and downloaded from fixed revisions. |
| Startup and extension communication | Installed build: setup, start, and speech made through the extension's origin. The Connect button is covered by tests; its Yes click has not been tried in Chrome. |
| Uninstall | Keeps models and data by default. Yes removes the voice from Ollama, the language model only if GolpoVerse downloaded it, and the data folder without following links. Ollama stays. The script is tested on a temporary folder; the Yes button itself has not been clicked. |
| No unnecessary files | Build tools (pip, setuptools) excluded; no source maps, tests or node_modules. |

## Test before publishing

A clean-PC test is **not required** (owner's decision, 2026-12-23). The owner reports that installation,
use and uninstallation worked on their PC.

- Silent install, start, stop and upgrade on this PC.
- Extension: load unpacked, Connect, select text, play, stop, close the window, and offline behaviour.

## Not done yet (needs the owner)

- Code signing certificate for the installer and the Companion. Without it, Windows SmartScreen warns.
- Chrome Web Store account, store listing, privacy policy URL, and submission.
- Choice of project licence (see `docs/LICENSES.md`).
- Testing on Chrome versions other than the one installed here.
- Before a store upload: the store rejects the manifest `key` field on a new item. The extension id then
  changes, so the Companion's allowed id (`EXTENSION_ORIGIN`) must be updated to the store's id.
- A third-party licence notices file in the installer.
