# Local API security

## In place (Phase 1)

| Protection | How |
| --- | --- |
| Loopback only | The bind address is the constant `127.0.0.1`; it is not configurable. |
| Token | 256-bit random token in `%LOCALAPPDATA%\StoryVoice\auth_token`, sent as `Authorization: Bearer`. Constant-time comparison. Only `/api/v1/health` is open. |
| Rotation | `python -m app.security rotate` from `companion\`, then restart. |
| Origin check | A request with an `Origin` not in `allowed_origins` gets 403 before it runs. Also applies to WebSocket handshakes. |
| CORS | Exact origins only; `*` and `null` are rejected at startup. |
| DNS rebinding | Only `127.0.0.1` and `localhost` are accepted as `Host`. |
| Ollama | Must be a loopback `http://` URL. Environment proxies are ignored. Browsers never reach Ollama through the Companion directly. |
| No CDN content | `/docs`, `/redoc` and `/openapi.json` are disabled. |
| Logs | No story text, no token. |

## Still to do

- Rate limiting. Request bodies are now size-limited and only one story is processed at a time.
- Token check on the WebSocket endpoint when it exists (Phase 5). Browsers cannot set
  headers on a WebSocket, so it needs a first-message or short-lived-ticket design.
- How the web UI (Phase 4) and the extension (Phase 6) obtain the token, and the
  extension's origin in `allowed_origins`.
- Any local program running as the same Windows user can read the token file. That is
  accepted for now.
- Ollama has its own port (11434) that the Companion does not control. Do not set
  `OLLAMA_HOST` or `OLLAMA_ORIGINS` to widen it.

## Web page (Phase 4)

- The Companion serves the built page from `web-ui/dist` on the same loopback address, with a
  Content-Security-Policy that allows only its own files and connections, and no framing.
- The page itself is public to local programs; every API call that does work still needs the token.
- `start-app.ps1` passes the token after `#` in the link. The browser does not send that part to
  any server; the page stores it in local storage and removes it from the address bar. It can
  still be seen by someone with access to your Windows account, as the token file can.
- Story text is shown with React's escaping and is never stored by the page.

## Jobs (Phase 5)

- Job text is held only until planning starts, then dropped. Audio stays in memory only, never on disk.
- Job ids are random 128-bit values; every job endpoint needs the token.
- A story job runs one at a time, so the GPU is never shared between two stories.
