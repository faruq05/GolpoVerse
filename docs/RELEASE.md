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
| Startup and extension communication | Installed build: setup, start, and speech made through the extension's origin. Connect with Yes, speech and playback passed in Chrome 116 and 159 (`docs/CHROME_COMPATIBILITY.md`). The right-click menu itself was not clicked. |
| Uninstall | Keeps models and data by default. Yes removes the voice from Ollama, the language model only if GolpoVerse downloaded it, and the data folder without following links. Ollama stays. The script is tested on a temporary folder; the Yes button itself has not been clicked. |
| No unnecessary files | Build tools (pip, setuptools) excluded; no source maps, tests or node_modules. |

## Test before publishing

A clean-PC test is **not required** (owner's decision, 2026-12-23). The owner reports that installation,
use and uninstallation worked on their PC.

- Silent install, start, stop and upgrade on this PC.
- Extension: load unpacked, Connect, select text, play, stop, close the window, and offline behaviour.

## Owner decisions (2026-12-23)

Everything stays free to develop, distribute and use: no paid services, APIs, subscriptions or certificates.

| Item | Decision | State |
|---|---|---|
| Project licence | MIT | Done (`LICENSE`) |
| Voice licence | Apache-2.0 confirmed; audit its components | Done (`docs/LICENSES.md`, `THIRD_PARTY_NOTICES.txt`) |
| Chrome Web Store | Not planned: its one-time developer fee conflicts with the free-only rule. Users load the extension unpacked from the release. | Extension kept production-ready; `docs/CHROME_COMPATIBILITY.md` |
| Code signing | SignPath Foundation free programme, else unsigned | Not yet eligible: nothing is released (`docs/CODE_SIGNING.md`) |

## Open

- [ ] Merge to `main` and publish the first GitHub release with the installer, extension zip and SHA-256 sums.
- [ ] Owner: turn on two-factor authentication, then submit the SignPath application.
- [ ] Only if the owner ever accepts a fee: Chrome Web Store publication. The store rejects the manifest `key` field on a new item;
  the extension id then changes, so update `EXTENSION_ORIGIN` in the Companion to the store's id.
