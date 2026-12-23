# Release checklist

## Versions

- Companion `companion/app/__init__.py` and extension `extension/manifest.json` share major.minor.
  The options page warns when they do not match. Bump both together.
- Installer version is passed to `packaging/build-installer.ps1 -Version`.

## Build

1. `packaging\build-installer.ps1 -Version <x.y.z>`: Companion folder, then `GolpoVerse-Setup-<x.y.z>.exe`.
2. `packaging\build-extension-zip.ps1`: `GolpoVerse-extension-<x.y.z>.zip` for the store.
3. `cd companion; .venv\Scripts\python.exe -m pytest` and `cd web-ui; npm test` must pass.

## Test before publishing

- Silent install, Start, Stop and the page on a PC without an earlier install.
- Setup on a PC without Ollama: the message appears and the rest still installs.
- Uninstall with No keeps models; with Yes it removes them. Check on a clean PC.
- Upgrade from the previous version keeps user files.
- Extension: load unpacked, select text, play, stop, close the window, and offline behaviour.

## Not done yet (needs the owner)

- Code signing certificate for the installer and the Companion. Without it, Windows SmartScreen warns.
- Chrome Web Store account, store listing, privacy policy URL, and submission.
- Choice of project licence (see `docs/LICENSES.md`).
- Testing on Chrome versions other than the one installed here.
