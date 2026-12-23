# Troubleshooting

Start with the Companion's status: open the page, or run `Invoke-RestMethod http://127.0.0.1:8765/api/v1/health`.

| Symptom | Likely cause | What to do |
|---|---|---|
| "The Companion is not running" | Stopped, or not started | Start menu, **Start the Companion** |
| "The Companion token is missing or wrong" | Old or wrong token | Use **Choose token file** on the options page, or copy the token again from `%LOCALAPPDATA%\StoryVoice\auth_token` |
| Port 8765 in use | Another program, or an old Companion | `Get-NetTCPConnection -LocalPort 8765 -State Listen`, then stop that process |
| "Ollama did not install" or "could not be downloaded" | No connection, or blocked | Install from https://ollama.com/download, then **Set up GolpoVerse again** |
| "Ollama did not start" | Ollama not opened yet | Open Ollama once, then set up again |
| Voice says "damaged or changed" | A model file was altered or partly downloaded | **Set up GolpoVerse again**; damaged files are downloaded again |
| Player stays at "Reading the story" | Long selection or a slow PC | Wait; the progress line shows each finished line |
| Player shows a file error | Extension and files do not match | Rebuild the extension and reload it in Chrome |
| Extension and Companion versions differ | One was updated | Update both to the same major.minor version |

Logs are in `%LOCALAPPDATA%\StoryVoice\logs`. Check them for story text before sharing them.
