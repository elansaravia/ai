# Phoenix AI Agent

Phoenix is a small local AI agent that uses the Codex CLI as its backend agent when available.
It also has local fallback tools, so it can still open without an API key.

- `calculator`: evaluates basic math expressions
- `time`: gets the current date and time
- `notes`: saves short notes to `agent_notes.txt`
- `memory`: remembers recent conversation turns in `conversation_memory.json`
- `app builder`: lets Codex create workspace files and open browser apps
- `file opener`: lets Codex open files it creates or finds in the workspace

## Setup

No setup is required for local fallback mode if Python is already installed.

For Codex backend mode, install and sign in to the Codex CLI, then keep this in `.env`:

```text
AI_AGENT_BACKEND=codex
AI_NAME=Phoenix
CODEX_COMMAND=codex.cmd
CODEX_SANDBOX=workspace-write
CODEX_ENABLE_SEARCH=true
OPEN_BUILT_APPS=true
THINKING_MUSIC=true
HACKER_PIANO_CHANCE=1000
SPEECH_TIMEOUT_SECONDS=15
SPEECH_MIN_CONFIDENCE=0.20
```

On this machine, the npm Codex CLI is installed with:

```powershell
npm install -g @openai/codex
```

The app calls:

```powershell
codex.cmd --search -a never exec --ephemeral --sandbox workspace-write --output-last-message <temp-file> "your prompt"
```

`CODEX_ENABLE_SEARCH=true` enables Codex's live web search for current facts like
weather, news, prices, releases, and recent events.

`CODEX_SANDBOX=workspace-write` lets Codex create and edit files in this project.
When Codex returns `OPEN_FILE: path\to\file.ext`, the Python wrapper opens the file
with your system default app. When Codex returns `OPEN_URL: http://localhost:port`,
the wrapper opens the URL in your browser.

`THINKING_MUSIC=true` plays the generated jazz loop while Phoenix is waiting for
Codex to finish. If Windows cannot play the generated loop, Phoenix falls back to
a simple safe tone loop instead of crashing.
Set it to `false` to mute it.

`HACKER_PIANO_CHANCE=1000` means messages containing the word `hacker` have a
1-in-1000 chance to trigger a short piano riff.

Press `Ctrl+W` at the `You:` prompt to enter voice prompt mode. Phoenix shows a
countdown, listens through your microphone, shows the transcript, and lets you
send, retry, edit, or cancel before it submits anything. `SPEECH_TIMEOUT_SECONDS`
controls how long it listens. `SPEECH_MIN_CONFIDENCE` controls when Phoenix marks
a transcript as low confidence, but you can still send or edit it.
Phoenix also corrects a few common speech mistakes, such as `pang` to `pong`.
It also asks Windows for alternate transcripts and boosts common app-building
words like `pong`, `ball`, `paddle`, `browser`, and `file`.
If Windows speech fails, Phoenix retries listening automatically up to three times.
Phoenix also lightly rewrites awkward transcripts into sensible prompts, such as
`a make...` to `make...` and `can you made...` to `can you make...`.


For simple browser apps, ask for something like:

```text
Build a calculator app and open it in the browser
```

For regular files:

```text
Create a notes.txt file with a short welcome message and open it
Open README.md
```

Each Codex call is still non-interactive, so the Python app stores recent turns in
`conversation_memory.json` and includes them in the next prompt. Type `reset`,
`clear memory`, or `reset memory` inside the app to forget the saved conversation.

Optional OpenAI mode:

```powershell
pip install -r requirements.txt
Copy-Item .env.example .env
```

Then edit `.env` and put your API key in `OPENAI_API_KEY`.
Set `AI_AGENT_BACKEND=openai` if you want to use the OpenAI SDK path instead of Codex CLI.

## Run

Browser app:

```powershell
python web_app.py
```

Then open:

```text
http://127.0.0.1:8765
```

Terminal app:

```powershell
python agent.py
```

Try:

```text
What time is it?
Calculate 184 * 29
Remember that my project name is Phoenix
What did I say my project name was?
Build a simple todo app and open it in the browser
Create a hello.txt file and open it
Press Ctrl+W and speak a prompt
reset
clear memory
help
```
