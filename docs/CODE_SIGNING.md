# Code signing

Decision (owner, 2026-12-23): no paid certificate or signing service, and no self-signed certificate.
Try SignPath Foundation's free programme for open-source projects. If it is not available, ship unsigned
and say so.

## Current status: unsigned, not yet eligible to apply

Checked against <https://signpath.org/terms> on 2026-12-23.

| SignPath condition | GolpoVerse today |
|---|---|
| OSI-approved licence | Met for our code (MIT). |
| Already released in the form to be signed | **Not met.** There is no published release yet. This is the blocker. |
| No proprietary components (system libraries excepted) | **Open question.** The installer carries `DirectML.dll` and the Visual C++ runtime, which are Microsoft redistributables, not open source. The voice model (downloaded, not signed) derives from Llama 3.2, whose licence is not OSI-approved. Declare both in the application. |
| Binaries built from source in a verifiable way | Workflow added: `.github/workflows/release-build.yml`. |
| Code signing policy on the home page, with team roles and privacy policy | Section in `README.md`; to be completed with SignPath's wording if accepted. |
| Multi-factor authentication on GitHub and SignPath | The owner must confirm this. |
| Uninstall provided, system changes announced, privacy described | Met (`docs/INSTALL.md`, `docs/PRIVACY.md`). |
| Actively maintained, project reputation | SignPath judges this; a new project may be refused. |

## Steps, in order

1. Merge to `main` and publish the first release (unsigned) on GitHub.
2. Turn on two-factor authentication for GitHub.
3. The owner submits the form at <https://signpath.org/apply> (it asks for personal contact details and
   acceptance of SignPath's terms, so nobody can do it for them). Draft answers are below.
4. If accepted: add SignPath's GitHub Action after the build step, sign the installer and our own program
   files, approve each release by hand, and add to the README: "Free code signing provided by SignPath.io,
   certificate by SignPath Foundation".
5. If refused: stay unsigned.

## Draft answers for the application

- Project: GolpoVerse, <https://github.com/faruq05/GolpoVerse>, MIT licence.
- Description: A Windows app and Chrome extension that reads selected Bangla or English text aloud with
  expression, using AI models that run on the user's own computer. Free, no accounts, no telemetry.
- Artifacts to sign: the Windows installer and the Companion program inside it.
- Build: GitHub Actions, `.github/workflows/release-build.yml`.
- Third-party binaries included unsigned by us: Python runtime, onnxruntime, numpy, DirectML.dll and the
  Visual C++ runtime (Microsoft). Full list in `THIRD_PARTY_NOTICES.txt`.
- Models are not included; setup downloads them. The voice model derives from Llama 3.2.
- Roles: the owner is the only author, reviewer and approver.

## What users see while the installer is unsigned

Windows SmartScreen shows **"Windows protected your PC"** with "Unknown publisher". Choose **More info**,
then **Run anyway**, only if you downloaded the file from the project's GitHub releases page. You can check
the file against the SHA-256 published with the release:

```powershell
Get-FileHash .\GolpoVerse-Setup-0.1.0.exe -Algorithm SHA256
```

Some antivirus tools also warn about unsigned programs packaged with PyInstaller.
