# Deploy Phoenix

Phoenix is a server app because it calls the Codex CLI backend. Static hosts are not enough.

## Recommended: Render or Railway

1. Push this folder to GitHub.
2. Create a new web service from the repo.
3. Use Docker deployment.
4. Set environment variables:

```text
OPEN_BROWSER=false
HOST=0.0.0.0
AI_AGENT_BACKEND=codex
CODEX_COMMAND=codex
CODEX_SANDBOX=workspace-write
CODEX_ENABLE_SEARCH=true
PHOENIX_WEB_TOKEN=choose-a-secret-token
CODEX_API_KEY=your-codex-or-openai-api-key
STRICT_CODEX_BACKEND=true
THINKING_MUSIC=false
```

5. The platform will provide `PORT`.

Important: the Dockerfile installs Codex CLI. The hosted server still needs auth.
For non-interactive `codex exec`, set `CODEX_API_KEY` as a secret environment variable.
If Codex auth is missing, Phoenix will open but chat requests return the real Codex error.

## Local Docker Test

```powershell
docker build -t phoenix-ai-agent .
docker run --rm -p 8765:8765 -e OPEN_BROWSER=false phoenix-ai-agent
```

Open:

```text
http://127.0.0.1:8765
```

## Access Token

If `PHOENIX_WEB_TOKEN` is set, the browser must send it as a bearer token.
For quick testing in the browser console:

```js
localStorage.setItem("phoenixWebToken", "choose-a-secret-token")
location.reload()
```
