# GolpoVerse 0.1.0

First public release. **Not code-signed**: Windows SmartScreen will say "Windows protected your PC". Choose
**More info**, then **Run anyway**, after checking the SHA-256 below. See `docs/CODE_SIGNING.md`.

## Downloads

- `GolpoVerse-Setup-0.1.0.exe`: Windows installer (Companion, page, and Chrome extension folder).
- `GolpoVerse-extension-0.1.0.zip`: the Chrome extension alone, for loading unpacked.
- `SHA256SUMS.txt`: checksums for both files.

## Install

1. Run the installer. Setup installs Ollama if it's missing and downloads the language model and the voice (about 6 GB).
2. Load the extension in Chrome: `chrome://extensions`, Developer mode, Load unpacked, pick the folder setup opens.
3. Open the extension's options page, click **Connect**, and choose **Yes** in the GolpoVerse window.
4. Select text on any page, right-click, and choose **Listen with GolpoVerse**.

Chrome 116 and newer. Windows 10 or 11, 64-bit. See `docs/INSTALL.md`, `docs/CHROME_COMPATIBILITY.md`.

## Licences

GolpoVerse is MIT. The voice derives from Llama 3.2 and is downloaded at setup, not included. See
`THIRD_PARTY_NOTICES.txt` and `docs/LICENSES.md`.
