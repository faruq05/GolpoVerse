# Packaging the Companion (Phase 7 spike)

`build-companion.ps1` builds the Companion into a folder with PyInstaller. The folder runs without a
Python install and serves the page from its `web` folder.

Checked so far: the packaged program starts, answers health, reports Ollama and the speech engine ready,
and serves the page. It was run on a spare port because the dev Companion held 8765.

Not done yet: the Inno Setup installer, the setup check that installs the Ollama model, launch at
login (off by default), and removal of models and data at uninstall (optional, off by default).
