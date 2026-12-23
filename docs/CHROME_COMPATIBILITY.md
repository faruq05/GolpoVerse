# Chrome compatibility

Tested 2026-12-23 on Windows 11, with Google's free "Chrome for Testing" builds and the unpacked
extension, against a real Companion and real speech.

| Chrome | Loads | Menu item registered | Connect (Yes) | Sample read | Play |
|---|---|---|---|---|---|
| 116.0.5845.96 (the manifest's minimum) | Yes | Yes | Yes | Yes | Yes |
| 159.0.8154.112 (current stable) | Yes | Yes | Yes | Yes | Yes |

The test starts the sample from the options page. It cannot click Chrome's right-click menu, so check
**Listen with GolpoVerse** on selected text by hand. Versions between 116 and 159 were not tested.

## Known limitations

- Chrome 116 or newer. Older versions are refused by the manifest.
- Windows only: the Companion and the Connect window are Windows programs.
- The player does not start by itself; press **Play**.
- Loading unpacked needs Developer mode, and Chrome may remind you that developer extensions are on.
- Chrome does not let extensions read selections on its own pages (`chrome://`), the Web Store or, without
  extra permission, local files and the built-in PDF viewer in some cases (not tested).
- Edge, Brave and other Chromium browsers are untested.
- The Companion must be running. Start it from the Start menu if you did not choose start at sign-in.
