import ast
import array
import datetime as dt
import json
import math
import msvcrt
import operator
import os
import platform
import random
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import wave
import webbrowser
from pathlib import Path
from typing import Any

try:
    import winsound
except ImportError:
    winsound = None

try:
    from dotenv import load_dotenv
except ImportError:
    def load_dotenv() -> None:
        env_file = Path(".env")
        if not env_file.exists():
            return
        for line in env_file.read_text(encoding="utf-8").splitlines():
            if not line or line.lstrip().startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip())

try:
    from openai import OpenAI
except ImportError:
    OpenAI = None


load_dotenv()

AI_NAME = os.getenv("AI_NAME", "Phoenix")
MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
NOTES_FILE = Path("agent_notes.txt")
MEMORY_FILE = Path("conversation_memory.json")
CODEX_COMMAND = os.getenv("CODEX_COMMAND", "codex.cmd" if platform.system() == "Windows" else "codex")
CODEX_TIMEOUT_SECONDS = int(os.getenv("CODEX_TIMEOUT_SECONDS", "300"))
CODEX_SANDBOX = os.getenv("CODEX_SANDBOX", "workspace-write")
MAX_MEMORY_TURNS = int(os.getenv("MAX_MEMORY_TURNS", "12"))
OPEN_BUILT_APPS = os.getenv("OPEN_BUILT_APPS", "true").strip().lower() in {
    "1",
    "true",
    "yes",
    "on",
}
CODEX_ENABLE_SEARCH = os.getenv("CODEX_ENABLE_SEARCH", "true").strip().lower() in {
    "1",
    "true",
    "yes",
    "on",
}
STRICT_CODEX_BACKEND = os.getenv("STRICT_CODEX_BACKEND", "false").strip().lower() in {
    "1",
    "true",
    "yes",
    "on",
}
THINKING_MUSIC = os.getenv("THINKING_MUSIC", os.getenv("BACKGROUND_MUSIC", "true")).strip().lower() in {
    "1",
    "true",
    "yes",
    "on",
}
HACKER_PIANO_CHANCE = int(os.getenv("HACKER_PIANO_CHANCE", "1000"))
SPEECH_TIMEOUT_SECONDS = int(os.getenv("SPEECH_TIMEOUT_SECONDS", "15"))
SPEECH_MIN_CONFIDENCE = float(os.getenv("SPEECH_MIN_CONFIDENCE", "0.20"))
SPEECH_CORRECTIONS = {
    r"\bpang\b": "pong",
    r"\bpawn\b": "pong",
    r"\bpunk\b": "pong",
    r"\bponk\b": "pong",
    r"\btonga\b": "pong",
    r"\btanga\b": "pong",
    r"\btonka\b": "pong",
    r"\bping pong\b": "pong",
    r"\bbald\b": "ball",
    r"\bpal\b": "ball",
    r"\bpeddle\b": "paddle",
    r"\bwhat is the ladder\b": "what is the weather",
    r"\bwhat's the ladder\b": "what is the weather",
    r"\bladder in\b": "weather in",
    r"\bthis build weather\b": "what is the weather",
    r"\bthis is the weather\b": "what is the weather",
    r"\bwhat does the weather\b": "what is the weather",
    r"\bwhat's build weather\b": "what is the weather",
}
SPEECH_SENSE_REWRITES = {
    r"^\s*a make\b": "make",
    r"^\s*i make\b": "make",
    r"\bcan you made\b": "can you make",
    r"\bcould you made\b": "could you make",
    r"\bcan you make me\b": "can you make",
    r"\bwhat the weather\b": "what is the weather",
    r"\bwhat weather\b": "what is the weather",
    r"\bopen it browser\b": "open it in the browser",
    r"\bin browser\b": "in the browser",
}


SYSTEM_PROMPT = """
You are a careful AI agent. You can answer directly or ask to use one tool.

Available tools:
1. calculator
   Input: a basic math expression, such as "2 + 2 * 10".
2. time
   Input: empty string.
3. notes
   Input: a short note to save.

Respond only as JSON in one of these formats:
{"type":"final","answer":"your answer"}
{"type":"tool","name":"calculator","input":"2 + 2"}
{"type":"tool","name":"time","input":""}
{"type":"tool","name":"notes","input":"note text"}

Rules:
- Do not pretend you used a tool. Ask for the tool when it would help.
- Use the calculator for arithmetic.
- Use the time tool for current date or time.
- Use notes only when the user asks you to remember or save something.
- If you are uncertain, say what you are uncertain about.
""".strip()


class ToolError(ValueError):
    pass


class ThinkingMusic:
    def __init__(self) -> None:
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._music_file: Path | None = None

    def __enter__(self) -> "ThinkingMusic":
        if not THINKING_MUSIC:
            return self
        self._thread = threading.Thread(target=self._play_loop, daemon=True)
        self._thread.start()
        return self

    def __exit__(self, *_: object) -> None:
        self._stop_event.set()
        if winsound:
            winsound.PlaySound(None, winsound.SND_PURGE)
        if self._thread:
            self._thread.join(timeout=1)
        if self._music_file:
            try:
                self._music_file.unlink(missing_ok=True)
            except PermissionError:
                pass

    def _play_loop(self) -> None:
        if winsound:
            try:
                self._music_file = create_jazz_loop()
                loop_seconds = 23.2
                while not self._stop_event.is_set():
                    winsound.PlaySound(
                        str(self._music_file),
                        winsound.SND_FILENAME | winsound.SND_ASYNC,
                    )
                    self._stop_event.wait(loop_seconds)
                return
            except Exception:
                pass

        self._play_fallback_loop()

    def _play_fallback_loop(self) -> None:
        fallback = [(392, 180), (494, 180), (587, 220), (523, 260), (0, 300)]
        while not self._stop_event.is_set():
            for frequency, duration in fallback:
                if self._stop_event.is_set():
                    break
                if winsound and frequency:
                    try:
                        winsound.Beep(frequency, duration)
                    except RuntimeError:
                        time.sleep(duration / 1000)
                else:
                    time.sleep(duration / 1000)


def note_frequency(note: str) -> float:
    names = {"C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3, "E": 4, "F": 5,
             "F#": 6, "Gb": 6, "G": 7, "G#": 8, "Ab": 8, "A": 9, "A#": 10, "Bb": 10, "B": 11}
    match = re.fullmatch(r"([A-G][b#]?)(-?\d+)", note)
    if not match:
        raise ValueError(f"Invalid note: {note}")
    name, octave_text = match.groups()
    midi = (int(octave_text) + 1) * 12 + names[name]
    return 440.0 * (2 ** ((midi - 69) / 12))


def create_jazz_loop() -> Path:
    sample_rate = 44100
    seconds = 23.2
    samples = [0.0] * int(sample_rate * seconds)
    file_handle, output_name = tempfile.mkstemp(suffix=".wav")
    os.close(file_handle)
    output = Path(output_name)

    def add_note(note: str, start: float, duration: float, volume: float, tone: str = "keys") -> None:
        frequency = note_frequency(note)
        start_index = max(0, int(start * sample_rate))
        end_index = min(len(samples), int((start + duration) * sample_rate))
        attack = max(1, int(0.045 * sample_rate))
        release = max(1, int(min(0.34, duration / 2) * sample_rate))

        for index in range(start_index, end_index):
            local_index = index - start_index
            remaining = end_index - index
            env = min(1.0, local_index / attack, remaining / release)
            t = local_index / sample_rate
            if tone == "bass":
                value = math.sin(2 * math.pi * frequency * t) + 0.25 * math.sin(4 * math.pi * frequency * t)
            else:
                value = (
                    math.sin(2 * math.pi * frequency * t)
                    + 0.35 * math.sin(4 * math.pi * frequency * t)
                    + 0.12 * math.sin(6 * math.pi * frequency * t)
                )
            samples[index] += volume * env * value

    bars = [
        ("D3", ["F4", "A4", "C5", "E5"], ["A4", "C5", "E5", "D5"]),
        ("G2", ["F4", "A4", "B4", "E5"], ["B4", "D5", "E5", "A4"]),
        ("C3", ["E4", "G4", "B4", "D5"], ["G4", "B4", "D5", "E5"]),
        ("A2", ["G4", "C#5", "E5", "Bb5"], ["C#5", "E5", "G5", "E5"]),
        ("D3", ["F4", "A4", "C5", "E5"], ["F5", "E5", "C5", "A4"]),
        ("G2", ["F4", "A4", "B4", "E5"], ["A4", "B4", "D5", "F5"]),
        ("C3", ["E4", "G4", "B4", "D5"], ["E5", "D5", "B4", "G4"]),
        ("C3", ["E4", "A4", "D5", "G5"], ["D5", "E5", "G5", "B4"]),
    ]
    bass_walks = {
        "D3": ["D2", "F2", "A2", "C3"],
        "G2": ["G2", "B2", "D3", "F3"],
        "C3": ["C2", "E2", "G2", "B2"],
        "A2": ["A2", "C#3", "E3", "G3"],
    }

    bar_length = 2.9
    for bar_index, (root, chord, melody) in enumerate(bars):
        bar_start = bar_index * bar_length
        for beat, bass_note in enumerate(bass_walks[root]):
            add_note(bass_note, bar_start + beat * 0.725, 0.78, 0.09, "bass")

        for offset in (0.0, 1.5):
            for chord_note in chord:
                add_note(chord_note, bar_start + offset, 1.42, 0.030, "keys")

        for note_index, melody_note in enumerate(melody):
            start = bar_start + 0.18 + note_index * 0.58
            add_note(melody_note, start, 0.54, 0.060, "keys")

    fade_samples = int(0.9 * sample_rate)
    for index in range(fade_samples):
        fade_in = index / fade_samples
        fade_out = (fade_samples - index) / fade_samples
        samples[index] *= fade_in
        samples[-index - 1] *= fade_out

    peak = max(0.01, max(abs(sample) for sample in samples))
    scale = 0.72 / peak
    frames = array.array("h")
    for sample in samples:
        value = max(-32767, min(32767, int(sample * scale * 32767)))
        frames.append(value)
    if frames.itemsize != 2:
        raise RuntimeError("Unexpected audio sample size.")

    with wave.open(str(output), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(frames.tobytes())

    return output


def maybe_play_hacker_piano(user_input: str) -> bool:
    if HACKER_PIANO_CHANCE <= 0:
        return False
    if not re.search(r"\bhacker\b", user_input, flags=re.I):
        return False
    if random.randint(1, HACKER_PIANO_CHANCE) != 1:
        return False

    threading.Thread(target=play_hacker_piano, daemon=True).start()
    return True


def play_hacker_piano() -> None:
    riff = [
        ("C4", 120),
        ("Eb4", 120),
        ("G4", 150),
        ("Bb4", 120),
        ("C5", 220),
        ("G4", 120),
        ("Bb4", 120),
        ("D5", 220),
        ("C5", 320),
    ]
    for note, duration in riff:
        if winsound:
            try:
                winsound.Beep(int(note_frequency(note)), duration)
            except RuntimeError:
                time.sleep(duration / 1000)
        else:
            time.sleep(duration / 1000)


def load_memory() -> list[dict[str, str]]:
    if not MEMORY_FILE.exists():
        return []
    try:
        data = json.loads(MEMORY_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []
    if not isinstance(data, list):
        return []
    return [
        item
        for item in data
        if isinstance(item, dict)
        and item.get("role") in {"user", "assistant"}
        and isinstance(item.get("content"), str)
    ]


def save_memory(memory: list[dict[str, str]]) -> None:
    recent_memory = memory[-MAX_MEMORY_TURNS * 2 :]
    MEMORY_FILE.write_text(json.dumps(recent_memory, indent=2), encoding="utf-8")


def clear_screen() -> None:
    os.system("cls" if platform.system() == "Windows" else "clear")


def listen_once() -> tuple[str, float]:
    if platform.system() != "Windows":
        raise ToolError("Speech input is only wired up for Windows right now.")

    script = f"""
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
Add-Type -AssemblyName System.Speech
$recognizer = $null
try {{
    $culture = [System.Globalization.CultureInfo]::GetCultureInfo('en-US')
    try {{
        $recognizer = New-Object System.Speech.Recognition.SpeechRecognitionEngine($culture)
    }} catch {{
        $recognizer = New-Object System.Speech.Recognition.SpeechRecognitionEngine
    }}
    $recognizer.SetInputToDefaultAudioDevice()
    $recognizer.InitialSilenceTimeout = [TimeSpan]::FromSeconds({SPEECH_TIMEOUT_SECONDS})
    $recognizer.BabbleTimeout = [TimeSpan]::FromSeconds({SPEECH_TIMEOUT_SECONDS})
    $recognizer.EndSilenceTimeout = [TimeSpan]::FromMilliseconds(900)
    $recognizer.EndSilenceTimeoutAmbiguous = [TimeSpan]::FromMilliseconds(1400)
    $dictation = New-Object System.Speech.Recognition.DictationGrammar
    $dictation.Name = 'dictation'
    $recognizer.LoadGrammar($dictation)
    try {{
        $phrases = @(
            'make a pong game',
            'make a game of pong',
            'build a pong game',
            'create a pong game',
            'make a simple pong game',
            'make a simple game of pong',
            'make a simple little game of pong',
            'make a small game of pong',
            'make pong with a ball',
            'make pong with paddles',
            'with a ball',
            'with a paddle',
            'what is the weather',
            'what is the weather today',
            'what is the weather in Belmopan',
            'check the weather',
            'check the internet',
            'open it in the browser',
            'create a file',
            'open the file'
        )
        $choices = New-Object System.Speech.Recognition.Choices
        $choices.Add($phrases) | Out-Null
        $grammarBuilder = New-Object System.Speech.Recognition.GrammarBuilder
        $grammarBuilder.Culture = $recognizer.RecognizerInfo.Culture
        $grammarBuilder.Append($choices)
        $phraseGrammar = New-Object System.Speech.Recognition.Grammar($grammarBuilder)
        $phraseGrammar.Name = 'phoenix-common-phrases'
        $recognizer.LoadGrammar($phraseGrammar)
    }} catch {{
    }}
    $result = $recognizer.Recognize([TimeSpan]::FromSeconds({SPEECH_TIMEOUT_SECONDS}))
    if ($null -ne $result) {{
        $alternates = @()
        foreach ($alt in $result.Alternates) {{
            $alternates += [PSCustomObject]@{{
                text = $alt.Text
                confidence = $alt.Confidence
            }}
        }}
        [PSCustomObject]@{{
            text = $result.Text
            confidence = $result.Confidence
            grammar = $result.Grammar.Name
            alternates = $alternates
        }} | ConvertTo-Json -Compress
    }}
}} finally {{
    if ($null -ne $recognizer) {{
        $recognizer.Dispose()
    }}
}}
""".strip()

    result = subprocess.run(
        ["powershell", "-NoProfile", "-STA", "-Command", script],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=SPEECH_TIMEOUT_SECONDS + 5,
        check=False,
    )
    if result.returncode != 0:
        details = (result.stderr or result.stdout or "speech recognition failed").strip()
        raise ToolError(details)

    raw_output = (result.stdout or "").strip()
    if not raw_output:
        raise ToolError("I did not hear anything clearly.")

    try:
        speech_result = json.loads(raw_output)
    except json.JSONDecodeError as exc:
        raise ToolError(f"I heard audio, but could not parse the transcript: {raw_output}") from exc

    transcript, confidence = choose_speech_transcript(speech_result)
    if not transcript:
        raise ToolError("I did not hear anything clearly.")
    return transcript, confidence


def choose_speech_transcript(speech_result: dict[str, Any]) -> tuple[str, float]:
    candidates = [
        (
            str(speech_result.get("text", "")).strip(),
            float(speech_result.get("confidence", 0.0)),
        )
    ]
    for alternate in speech_result.get("alternates", []) or []:
        if isinstance(alternate, dict):
            candidates.append(
                (
                    str(alternate.get("text", "")).strip(),
                    float(alternate.get("confidence", 0.0)),
                )
            )

    best_text = ""
    best_confidence = 0.0
    best_score = -1.0
    for text, confidence in candidates:
        corrected = correct_speech_transcript(text)
        if not corrected:
            continue
        score = confidence
        lowered = corrected.lower()
        for keyword in ("pong", "ball", "paddle", "game", "browser", "file", "weather"):
            if keyword in lowered:
                score += 0.08
        if score > best_score:
            best_text = corrected
            best_confidence = confidence
            best_score = score
    return best_text, best_confidence


def correct_speech_transcript(transcript: str) -> str:
    corrected = transcript
    for pattern, replacement in SPEECH_CORRECTIONS.items():
        corrected = re.sub(pattern, replacement, corrected, flags=re.I)
    corrected = make_transcript_make_sense(corrected)
    return corrected


def make_transcript_make_sense(transcript: str) -> str:
    cleaned = " ".join(transcript.strip().split())
    for pattern, replacement in SPEECH_SENSE_REWRITES.items():
        cleaned = re.sub(pattern, replacement, cleaned, flags=re.I)

    lowered = cleaned.lower()
    if "weather" in lowered:
        location_match = re.search(r"\b(?:in|for|at)\s+([a-zA-Z .'-]+)$", cleaned, flags=re.I)
        if location_match:
            location = location_match.group(1).strip()
            if location and location.lower() not in {"weather", "the weather"}:
                return f"what is the weather in {location}"
        if not re.search(r"\bwhat\s+is\s+the\s+weather\b", lowered):
            return "what is the weather"

    has_build_word = any(word in lowered for word in ("make", "build", "create"))
    has_pong = "pong" in lowered
    has_game = "game" in lowered
    if has_build_word and has_pong and has_game and "browser" not in lowered:
        cleaned = f"{cleaned} and open it in the browser"

    return cleaned


def confirm_voice_transcript(transcript: str, confidence: float) -> str:
    while True:
        confidence_note = ""
        if confidence < SPEECH_MIN_CONFIDENCE:
            confidence_note = " - low confidence, check it before sending"
        print(f"\nHeard: \"{transcript}\"")
        print(f"Confidence: {confidence:.2f}{confidence_note}")
        choice = input("Send this? [Enter/y=yes, r=retry, e=edit, n=cancel]: ").strip().lower()
        if choice in {"", "y", "yes"}:
            return transcript
        if choice in {"n", "no", "cancel"}:
            return ""
        if choice in {"r", "retry"}:
            try:
                transcript, confidence = listen_with_retries()
            except ToolError as exc:
                print(f"{AI_NAME}: Could not listen: {exc}")
                continue
            continue
        if choice in {"e", "edit"}:
            edited = input("Edit prompt: ").strip()
            return edited
        print("Choose Enter/y, r, e, or n.")


def listen_with_retries(attempts: int = 3) -> tuple[str, float]:
    last_error = "speech recognition failed"
    for attempt in range(1, attempts + 1):
        print("\nVoice prompt mode")
        print("Speak close to the mic after the countdown, then pause when you are done.")
        print("Tip: reduce background noise and say punctuation naturally, like 'question mark'.")
        if attempt > 1:
            print(f"Retry {attempt} of {attempts}.")
        for count in (3, 2, 1):
            print(f"{count}...", flush=True)
            time.sleep(0.55)
        print("Listening now.")
        try:
            return listen_once()
        except ToolError as exc:
            last_error = str(exc)
            print(f"{AI_NAME}: Could not listen: {last_error}")
            if attempt < attempts:
                print("Trying again.")
    raise ToolError(last_error)


def read_user_prompt() -> str:
    if platform.system() != "Windows" or not sys.stdin.isatty():
        return input("\nYou: ").strip()

    print("\nYou: ", end="", flush=True)
    typed = []
    while True:
        char = msvcrt.getwch()
        if char in {"\r", "\n"}:
            print()
            return "".join(typed).strip()
        if char == "\x03":
            raise KeyboardInterrupt
        if char == "\x17":
            try:
                transcript, confidence = listen_with_retries()
            except ToolError as exc:
                print(f"{AI_NAME}: Could not listen: {exc}")
                print("You: " + "".join(typed), end="", flush=True)
                continue
            confirmed = confirm_voice_transcript(transcript, confidence)
            if confirmed:
                return confirmed.strip()
            print("Voice prompt cancelled.")
            print("You: " + "".join(typed), end="", flush=True)
            continue
        if char == "\b":
            if typed:
                typed.pop()
                print("\b \b", end="", flush=True)
            continue
        if char in {"\x00", "\xe0"}:
            msvcrt.getwch()
            continue
        typed.append(char)
        print(char, end="", flush=True)


def format_memory(memory: list[dict[str, str]]) -> str:
    if not memory:
        return "No earlier conversation yet."

    lines = []
    for item in memory[-MAX_MEMORY_TURNS * 2 :]:
        role = "User" if item["role"] == "user" else "Assistant"
        content = item["content"].replace("\n", " ").strip()
        lines.append(f"{role}: {content}")
    return " ".join(lines)


def safe_calculate(expression: str) -> str:
    operators = {
        ast.Add: operator.add,
        ast.Sub: operator.sub,
        ast.Mult: operator.mul,
        ast.Div: operator.truediv,
        ast.FloorDiv: operator.floordiv,
        ast.Mod: operator.mod,
        ast.Pow: operator.pow,
        ast.USub: operator.neg,
        ast.UAdd: operator.pos,
    }

    def evaluate(node: ast.AST) -> float:
        if isinstance(node, ast.Expression):
            return evaluate(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in operators:
            return operators[type(node.op)](evaluate(node.left), evaluate(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in operators:
            return operators[type(node.op)](evaluate(node.operand))
        raise ToolError("Only basic numeric math is allowed.")

    try:
        parsed = ast.parse(expression, mode="eval")
        result = evaluate(parsed)
    except Exception as exc:
        raise ToolError(f"Could not calculate that expression: {exc}") from exc

    return str(result)


def current_time(_: str) -> str:
    now = dt.datetime.now().astimezone()
    return now.strftime("%A, %B %d, %Y at %I:%M:%S %p %Z")


def save_note(note: str) -> str:
    clean_note = " ".join(note.strip().split())
    if not clean_note:
        raise ToolError("The note was empty.")
    with NOTES_FILE.open("a", encoding="utf-8") as file:
        file.write(f"- {clean_note}\n")
    return f"Saved note: {clean_note}"


TOOLS = {
    "calculator": safe_calculate,
    "time": current_time,
    "notes": save_note,
}


def has_api_key() -> bool:
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    placeholders = {"your_api_key_here", "optional_api_key_here"}
    return bool(api_key and api_key not in placeholders)


def wants_codex_backend() -> bool:
    value = os.getenv("AI_AGENT_BACKEND", "codex").strip().lower()
    return value in {"codex", "codex-cli", "cli"}


def codex_is_available() -> bool:
    command = CODEX_COMMAND.split()[0]
    return shutil.which(command) is not None


def extract_math_expression(user_input: str) -> str | None:
    match = re.search(r"[-+*/().%\d\s]+", user_input)
    if not match:
        return None

    expression = match.group(0).strip()
    has_number = any(char.isdigit() for char in expression)
    has_operator = any(char in "+-*/%" for char in expression)
    if has_number and has_operator:
        return expression
    return None


def local_agent(user_input: str) -> str:
    text = user_input.strip()
    lowered = text.lower()

    if any(word in lowered for word in ("time", "date", "today")):
        return current_time("")

    if lowered.startswith(("remember ", "save ", "note ")):
        note = re.sub(r"^(remember|save|note)\s+(that\s+)?", "", text, flags=re.I).strip()
        return save_note(note)

    if "remember that" in lowered:
        note = text[lowered.find("remember that") + len("remember that") :].strip()
        return save_note(note)

    expression = extract_math_expression(text)
    if expression:
        return safe_calculate(expression)

    if lowered in {"help", "what can you do", "what can you do?"}:
        return (
            "I can run through Codex CLI when available, and I also have local tools. "
            "Try asking for the time, a calculation, or say 'remember that ...' to save a note."
        )

    if any(greeting in lowered for greeting in ("hello", "hi", "hey")):
        return f"Hello, I am {AI_NAME}. Ask me for time, math, notes, files, or apps."

    return (
        f"I am {AI_NAME}, running in local fallback mode. I can do time, calculator, and notes. "
        "When Codex CLI works from this terminal, I can use it as the backend agent."
    )


def open_file_or_url(target: str) -> str:
    clean_target = target.strip().strip('"').strip("'")
    if not clean_target:
        raise ToolError("Open target was empty.")

    if re.match(r"^https?://", clean_target, flags=re.I):
        webbrowser.open(clean_target)
        return clean_target

    path = Path(clean_target)
    if not path.is_absolute():
        path = Path.cwd() / path
    path = path.resolve()

    workspace = Path.cwd().resolve()
    if workspace != path and workspace not in path.parents:
        raise ToolError(f"Refusing to open a file outside this workspace: {path}")
    if not path.exists():
        raise ToolError(f"Open target does not exist: {path}")

    if platform.system() == "Windows":
        os.startfile(path)
    else:
        webbrowser.open(path.as_uri())
    return str(path)


def handle_open_directives(answer: str) -> str:
    if not OPEN_BUILT_APPS:
        return answer

    opened_targets = []
    kept_lines = []
    for line in answer.splitlines():
        stripped = line.strip()
        match = re.match(r"^OPEN_(URL|FILE):\s*(.+)$", stripped, flags=re.I)
        if not match:
            kept_lines.append(line)
            continue

        try:
            opened_targets.append(open_file_or_url(match.group(2)))
        except ToolError as exc:
            kept_lines.append(f"Could not open file automatically: {exc}")

    cleaned_answer = "\n".join(kept_lines).strip()
    if opened_targets:
        opened = "\n".join(f"Opened: {target}" for target in opened_targets)
        return f"{cleaned_answer}\n\n{opened}".strip()
    return cleaned_answer or answer


def run_codex_backend(user_input: str, memory: list[dict[str, str]]) -> str:
    if not codex_is_available():
        raise ToolError("Codex CLI was not found on PATH.")

    prompt = (
        f"Your assistant name is {AI_NAME}. "
        f"Prior conversation: {format_memory(memory)} "
        f"Latest user message: {user_input} "
        "Answer the latest user message using the prior conversation when relevant. "
        "Use live web search for current facts such as weather, news, prices, stocks, releases, or recent events. "
        "You may create and edit files in the current workspace when the user asks you to build an app. "
        "You may also create ordinary files such as .txt, .md, .html, .css, .js, .json, and .py files in the current workspace when asked. "
        "When the user asks to open an existing or newly created file, include a final line exactly like OPEN_FILE: path\\to\\file.ext. "
        "For browser apps, prefer a static HTML/CSS/JS app when that satisfies the request. "
        "If you create a static browser app, put a final line exactly like OPEN_FILE: path\\to\\index.html. "
        "If you start a local development server, start it in the background and put a final line exactly like OPEN_URL: http://localhost:port. "
        "Output only the answer."
    )

    with tempfile.NamedTemporaryFile("w", delete=False, suffix=".txt") as answer_file:
        answer_path = Path(answer_file.name)

    command = CODEX_COMMAND.split()
    if CODEX_ENABLE_SEARCH:
        command.append("--search")
    command += [
        "-a",
        "never",
        "exec",
        "--ephemeral",
        "--skip-git-repo-check",
        "--sandbox",
        CODEX_SANDBOX,
        "--output-last-message",
        str(answer_path),
        prompt,
    ]

    try:
        with ThinkingMusic():
            result = subprocess.run(
                command,
                cwd=Path.cwd(),
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=CODEX_TIMEOUT_SECONDS,
                check=False,
            )
    except FileNotFoundError as exc:
        raise ToolError("Codex CLI was not found on PATH.") from exc
    except PermissionError as exc:
        raise ToolError(
            "Codex CLI exists, but Windows denied permission to run it from this terminal."
        ) from exc
    except subprocess.TimeoutExpired as exc:
        raise ToolError(f"Codex CLI timed out after {CODEX_TIMEOUT_SECONDS} seconds.") from exc
    finally:
        output = answer_path.read_text(encoding="utf-8").strip() if answer_path.exists() else ""
        answer_path.unlink(missing_ok=True)

    error = (result.stderr or "").strip()
    if result.returncode != 0:
        details = error or output or f"exit code {result.returncode}"
        raise ToolError(f"Codex CLI failed: {details}")

    if not output:
        raise ToolError("Codex CLI returned no final answer.")

    return handle_open_directives(output)


def parse_agent_message(content: str) -> dict[str, Any]:
    try:
        message = json.loads(content)
    except json.JSONDecodeError as exc:
        raise ToolError(f"The model returned invalid JSON: {content}") from exc

    if message.get("type") not in {"final", "tool"}:
        raise ToolError("The model response must have type 'final' or 'tool'.")
    return message


def call_model(client: Any, messages: list[dict[str, str]]) -> dict[str, Any]:
    response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        temperature=0.2,
        response_format={"type": "json_object"},
    )
    content = response.choices[0].message.content or "{}"
    return parse_agent_message(content)


def run_agent(user_input: str, memory: list[dict[str, str]]) -> str:
    if wants_codex_backend():
        try:
            return run_codex_backend(user_input, memory)
        except ToolError as exc:
            if STRICT_CODEX_BACKEND:
                raise
            fallback = local_agent(user_input)
            return f"{fallback}\n\nCodex backend note: {exc}"

    if not has_api_key() or OpenAI is None:
        return local_agent(user_input)

    client = OpenAI()
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_input},
    ]

    for _ in range(4):
        agent_message = call_model(client, messages)

        if agent_message["type"] == "final":
            return agent_message["answer"]

        tool_name = agent_message.get("name")
        tool_input = agent_message.get("input", "")
        tool = TOOLS.get(tool_name)
        if tool is None:
            observation = f"Unknown tool: {tool_name}"
        else:
            try:
                observation = tool(tool_input)
            except ToolError as exc:
                observation = str(exc)

        messages.append({"role": "assistant", "content": json.dumps(agent_message)})
        messages.append(
            {
                "role": "user",
                "content": f"Tool observation from {tool_name}: {observation}",
            }
        )

    return "I could not finish within the tool limit. Please try a narrower request."


def main() -> None:
    if wants_codex_backend():
        mode = "Codex CLI backend" if codex_is_available() else "local fallback mode"
    else:
        mode = "OpenAI mode" if has_api_key() and OpenAI is not None else "local no-key mode"
    ready_message = f"{AI_NAME} ready ({mode}). Type 'exit' to quit."
    print(ready_message)
    memory = load_memory()
    while True:
        user_input = read_user_prompt()
        if user_input.lower() in {"exit", "quit"}:
            break
        if user_input.lower() in {"reset", "clear memory", "reset memory"}:
            memory = []
            save_memory(memory)
            clear_screen()
            print(ready_message)
            print(f"{AI_NAME}: Agent reset.")
            continue
        if not user_input:
            continue
        hacker_piano_played = maybe_play_hacker_piano(user_input)
        if hacker_piano_played:
            print(f"{AI_NAME}: Rare hacker piano unlocked.")
        answer = run_agent(user_input, memory)
        print(f"{AI_NAME}: {answer}")
        memory.extend(
            [
                {"role": "user", "content": user_input},
                {"role": "assistant", "content": answer},
            ]
        )
        save_memory(memory)


if __name__ == "__main__":
    main()
