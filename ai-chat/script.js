const messagesEl = document.querySelector("#messages");
const composer = document.querySelector("#composer");
const input = document.querySelector("#messageInput");
const clearButton = document.querySelector("#clearButton");
const promptButtons = document.querySelectorAll(".prompt-button");

const storageKey = "ai-studio-chat";
const notesKey = "ai-studio-notes";

const starterMessages = [
  {
    role: "assistant",
    content:
      "Hi, I am Phoenix AI. I run in this browser and can plan projects, build small apps, draft text, help with code, summarize, calculate, tell the time, and remember short notes.",
  },
];

let messages = loadMessages();

function loadMessages() {
  try {
    const stored = JSON.parse(localStorage.getItem(storageKey));
    if (Array.isArray(stored) && stored.length > 0) {
      return stored;
    }
  } catch {
    localStorage.removeItem(storageKey);
  }
  return starterMessages;
}

function saveMessages() {
  localStorage.setItem(storageKey, JSON.stringify(messages.slice(-40)));
}

function renderMessages() {
  messagesEl.innerHTML = "";
  for (const message of messages) {
    const wrapper = document.createElement("article");
    wrapper.className = `message ${message.role}`;

    const name = document.createElement("div");
    name.className = "message-name";
    name.textContent = message.role === "user" ? "You" : "AI";

    const bubble = document.createElement("div");
    bubble.className = "bubble";
    bubble.textContent = message.content;

    wrapper.append(name, bubble);

    if (message.project) {
      wrapper.append(createProjectPreview(message.project));
    }

    messagesEl.append(wrapper);
  }
  messagesEl.scrollTop = messagesEl.scrollHeight;
}

function getMode() {
  return document.querySelector('input[name="mode"]:checked')?.value || "balanced";
}

function calculateExpression(text) {
  const match = text.match(/[-+*/().%\d\s]+/);
  if (!match || !/[+\-*/%]/.test(match[0])) {
    return null;
  }

  const expression = match[0].trim();
  if (!/^[\d+\-*/().%\s]+$/.test(expression)) {
    return null;
  }

  try {
    const result = Function(`"use strict"; return (${expression})`)();
    if (Number.isFinite(result)) {
      return `${expression} = ${result}`;
    }
  } catch {
    return "I could not calculate that expression.";
  }
  return null;
}

function extractSubject(text) {
  return text
    .replace(/^(make|build|create|plan|write|draft|summarize|explain|help me|can you)\b/i, "")
    .replace(/[?.!]+$/g, "")
    .trim();
}

function escapeHtml(value) {
  return String(value)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function slugify(value) {
  return value
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "")
    .slice(0, 48) || "phoenix-build";
}

function titleCase(value) {
  return value
    .replace(/[-_]+/g, " ")
    .replace(/\s+/g, " ")
    .trim()
    .replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function createProjectPreview(project) {
  const panel = document.createElement("section");
  panel.className = "project-panel";

  const header = document.createElement("div");
  header.className = "project-header";

  const title = document.createElement("div");
  title.innerHTML = `<strong>${escapeHtml(project.title)}</strong><span>${escapeHtml(project.filename)}</span>`;

  const actions = document.createElement("div");
  actions.className = "project-actions";

  const download = document.createElement("button");
  download.type = "button";
  download.textContent = "Download";
  download.addEventListener("click", () => {
    const blob = new Blob([project.html], { type: "text/html" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = project.filename;
    link.click();
    URL.revokeObjectURL(url);
  });

  const copy = document.createElement("button");
  copy.type = "button";
  copy.textContent = "Copy HTML";
  copy.addEventListener("click", async () => {
    await navigator.clipboard.writeText(project.html);
    copy.textContent = "Copied";
    window.setTimeout(() => {
      copy.textContent = "Copy HTML";
    }, 1200);
  });

  actions.append(download, copy);
  header.append(title, actions);

  const frame = document.createElement("iframe");
  frame.className = "project-frame";
  frame.title = `${project.title} preview`;
  frame.sandbox = "allow-scripts";
  frame.srcdoc = project.html;

  const code = document.createElement("details");
  code.className = "project-code";
  code.innerHTML = `<summary>View generated code</summary><pre><code>${escapeHtml(project.html)}</code></pre>`;

  panel.append(header, frame, code);
  return panel;
}

function buildProject(text) {
  const subject = extractSubject(text)
    .replace(/^(a|an|the)\s+/i, "")
    .trim() || "useful app";
  const title = titleCase(subject);
  const slug = slugify(subject);
  const lower = text.toLowerCase();

  if (/timer|stopwatch|clock/i.test(lower)) {
    return {
      title,
      filename: `${slug}.html`,
      html: buildTimerHtml(title),
      summary:
        `Built ${title}: a single-file timer app with start, pause, reset, keyboard-friendly controls, and responsive styling.`,
    };
  }

  if (/todo|task|checklist/i.test(lower)) {
    return {
      title,
      filename: `${slug}.html`,
      html: buildTodoHtml(title),
      summary:
        `Built ${title}: a single-file task app with add, complete, delete, saved tasks, and clean responsive styling.`,
    };
  }

  if (/counter|clicker|score/i.test(lower)) {
    return {
      title,
      filename: `${slug}.html`,
      html: buildCounterHtml(title),
      summary:
        `Built ${title}: a single-file counter with increment, decrement, reset, and polished controls.`,
    };
  }

  return {
    title,
    filename: `${slug}.html`,
    html: buildLandingHtml(title, subject),
    summary:
      `Built ${title}: a single-file responsive web page you can preview, copy, or download from this chat.`,
  };
}

function buildTimerHtml(title) {
  return `<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>${escapeHtml(title)}</title>
  <style>
    * { box-sizing: border-box; }
    body { margin: 0; min-height: 100vh; display: grid; place-items: center; background: #101418; color: #f8fafc; font-family: Arial, sans-serif; }
    main { width: min(520px, calc(100vw - 32px)); padding: 28px; border: 1px solid #2f3a44; border-radius: 10px; background: #182028; box-shadow: 0 24px 60px rgba(0,0,0,.35); }
    h1 { margin: 0 0 18px; font-size: 1.4rem; }
    .time { margin: 18px 0 22px; font-size: clamp(3rem, 15vw, 5.5rem); font-weight: 800; text-align: center; font-variant-numeric: tabular-nums; }
    .controls { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; }
    button { min-height: 46px; border: 1px solid #3d4a56; border-radius: 8px; background: #222c35; color: #fff; font-weight: 700; cursor: pointer; }
    button:first-child { background: #2dd4bf; color: #06201c; border-color: #2dd4bf; }
  </style>
</head>
<body>
  <main>
    <h1>${escapeHtml(title)}</h1>
    <div class="time" id="time">00:00.0</div>
    <div class="controls">
      <button id="start">Start</button>
      <button id="pause">Pause</button>
      <button id="reset">Reset</button>
    </div>
  </main>
  <script>
    const time = document.querySelector("#time");
    let startAt = 0;
    let elapsed = 0;
    let timer = null;
    function render() {
      const total = elapsed + (timer ? Date.now() - startAt : 0);
      const minutes = Math.floor(total / 60000).toString().padStart(2, "0");
      const seconds = Math.floor((total % 60000) / 1000).toString().padStart(2, "0");
      const tenths = Math.floor((total % 1000) / 100);
      time.textContent = \`\${minutes}:\${seconds}.\${tenths}\`;
    }
    document.querySelector("#start").onclick = () => {
      if (timer) return;
      startAt = Date.now();
      timer = setInterval(render, 100);
      render();
    };
    document.querySelector("#pause").onclick = () => {
      if (!timer) return;
      elapsed += Date.now() - startAt;
      clearInterval(timer);
      timer = null;
      render();
    };
    document.querySelector("#reset").onclick = () => {
      clearInterval(timer);
      timer = null;
      elapsed = 0;
      render();
    };
  </script>
</body>
</html>`;
}

function buildTodoHtml(title) {
  return `<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>${escapeHtml(title)}</title>
  <style>
    * { box-sizing: border-box; }
    body { margin: 0; min-height: 100vh; background: #101418; color: #f8fafc; font-family: Arial, sans-serif; }
    main { width: min(720px, calc(100vw - 32px)); margin: 40px auto; }
    h1 { margin: 0 0 16px; }
    form { display: grid; grid-template-columns: 1fr auto; gap: 10px; margin-bottom: 14px; }
    input, button { min-height: 44px; border-radius: 8px; font: inherit; }
    input { border: 1px solid #334155; background: #18202a; color: #fff; padding: 0 12px; }
    button { border: 1px solid #2dd4bf; background: #2dd4bf; color: #06201c; font-weight: 800; padding: 0 14px; cursor: pointer; }
    ul { list-style: none; padding: 0; display: grid; gap: 8px; }
    li { display: grid; grid-template-columns: auto 1fr auto; gap: 10px; align-items: center; padding: 12px; border: 1px solid #2f3a44; border-radius: 8px; background: #182028; }
    li.done span { color: #94a3b8; text-decoration: line-through; }
    .delete { border-color: #475569; background: #222c35; color: #fff; }
  </style>
</head>
<body>
  <main>
    <h1>${escapeHtml(title)}</h1>
    <form id="form">
      <input id="task" placeholder="Add a task" autocomplete="off">
      <button>Add</button>
    </form>
    <ul id="list"></ul>
  </main>
  <script>
    const key = "${slugify(title)}-tasks";
    const form = document.querySelector("#form");
    const task = document.querySelector("#task");
    const list = document.querySelector("#list");
    let tasks = JSON.parse(localStorage.getItem(key) || "[]");
    function save() { localStorage.setItem(key, JSON.stringify(tasks)); }
    function render() {
      list.innerHTML = "";
      tasks.forEach((item, index) => {
        const li = document.createElement("li");
        li.className = item.done ? "done" : "";
        li.innerHTML = \`<input type="checkbox" \${item.done ? "checked" : ""}><span></span><button class="delete">Delete</button>\`;
        li.querySelector("span").textContent = item.text;
        li.querySelector("input").onchange = () => { item.done = !item.done; save(); render(); };
        li.querySelector(".delete").onclick = () => { tasks.splice(index, 1); save(); render(); };
        list.append(li);
      });
    }
    form.onsubmit = (event) => {
      event.preventDefault();
      const text = task.value.trim();
      if (!text) return;
      tasks.unshift({ text, done: false });
      task.value = "";
      save();
      render();
    };
    render();
  </script>
</body>
</html>`;
}

function buildCounterHtml(title) {
  return `<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>${escapeHtml(title)}</title>
  <style>
    body { margin: 0; min-height: 100vh; display: grid; place-items: center; background: #111827; color: white; font-family: Arial, sans-serif; }
    main { width: min(420px, calc(100vw - 32px)); text-align: center; padding: 28px; border: 1px solid #374151; border-radius: 10px; background: #1f2937; }
    h1 { font-size: 1.35rem; }
    output { display: block; margin: 20px 0; font-size: 5rem; font-weight: 800; }
    div { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; }
    button { min-height: 46px; border: 1px solid #4b5563; border-radius: 8px; background: #2dd4bf; color: #042f2e; font-weight: 800; cursor: pointer; }
  </style>
</head>
<body>
  <main>
    <h1>${escapeHtml(title)}</h1>
    <output id="count">0</output>
    <div>
      <button id="down">-</button>
      <button id="reset">Reset</button>
      <button id="up">+</button>
    </div>
  </main>
  <script>
    const count = document.querySelector("#count");
    let value = 0;
    function render() { count.textContent = value; }
    document.querySelector("#down").onclick = () => { value -= 1; render(); };
    document.querySelector("#up").onclick = () => { value += 1; render(); };
    document.querySelector("#reset").onclick = () => { value = 0; render(); };
  </script>
</body>
</html>`;
}

function buildLandingHtml(title, subject) {
  return `<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>${escapeHtml(title)}</title>
  <style>
    * { box-sizing: border-box; }
    body { margin: 0; background: #f8fafc; color: #172033; font-family: Arial, sans-serif; }
    header { min-height: 72vh; display: grid; align-content: center; padding: 48px clamp(20px, 7vw, 86px); background: #13201c; color: white; }
    h1 { max-width: 760px; margin: 0; font-size: clamp(2.5rem, 8vw, 5.8rem); line-height: .95; }
    p { max-width: 620px; font-size: 1.12rem; line-height: 1.6; }
    a { display: inline-flex; width: fit-content; margin-top: 16px; padding: 13px 18px; border-radius: 8px; background: #2dd4bf; color: #06201c; font-weight: 800; text-decoration: none; }
    section { padding: 34px clamp(20px, 7vw, 86px); display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; }
    article { padding: 18px; border: 1px solid #d6dde6; border-radius: 8px; background: white; }
    @media (max-width: 720px) { section { grid-template-columns: 1fr; } }
  </style>
</head>
<body>
  <header>
    <h1>${escapeHtml(title)}</h1>
    <p>A focused starter page for ${escapeHtml(subject)}. Replace this copy with your real offer, screenshots, and contact details.</p>
    <a href="#details">View details</a>
  </header>
  <section id="details">
    <article><h2>Fast</h2><p>Single-file HTML that opens directly in a browser.</p></article>
    <article><h2>Responsive</h2><p>Layout adapts cleanly from phones to desktops.</p></article>
    <article><h2>Editable</h2><p>Use this as a base and change the text, colors, and sections.</p></article>
  </section>
</body>
</html>`;
}

function summarize(text, mode) {
  const source = text.replace(/^summari[sz]e:?\s*/i, "").trim();
  if (!source) {
    return "Paste text after 'summarize:' and I will condense it.";
  }

  const sentences = source
    .split(/(?<=[.!?])\s+/)
    .map((sentence) => sentence.trim())
    .filter(Boolean);
  const best = sentences.slice(0, mode === "brief" ? 1 : 3);
  return `Summary:\n${best.map((sentence) => `- ${sentence}`).join("\n")}`;
}

function codeHelp(text, mode) {
  const subject = extractSubject(text) || "the feature";
  const short = mode === "brief";

  if (/button|click/i.test(text)) {
    return [
      "Here is a small click handler:",
      "",
      "```js",
      "const button = document.querySelector('#myButton');",
      "button.addEventListener('click', () => {",
      "  console.log('Clicked');",
      "});",
      "```",
      short ? "" : "Attach it after the button exists in the DOM, usually at the end of the page or inside a DOMContentLoaded handler.",
    ]
      .filter(Boolean)
      .join("\n");
  }

  return `Code approach for ${subject}:\n1. Name the input and output clearly.\n2. Keep state in one object or array.\n3. Put DOM updates in one render function.\n4. Test the empty state and one real example.`;
}

function draftText(text, mode) {
  const subject = extractSubject(text) || "your idea";
  const direct = mode === "brief";
  return direct
    ? `Draft: ${subject.charAt(0).toUpperCase()}${subject.slice(1)}. Keep it clear, useful, and easy to act on.`
    : `Draft:\n${subject.charAt(0).toUpperCase()}${subject.slice(1)}.\n\nThis should be simple, useful, and direct. Start with the main goal, explain the value in plain language, and end with the next action.`;
}

function saveNote(text) {
  const note = text
    .replace(/^(remember|save|note)\s+(that\s+)?/i, "")
    .trim();
  if (!note) {
    return null;
  }

  const notes = JSON.parse(localStorage.getItem(notesKey) || "[]");
  notes.push({ text: note, createdAt: new Date().toISOString() });
  localStorage.setItem(notesKey, JSON.stringify(notes.slice(-25)));
  return `Remembered: ${note}`;
}

function makePlan(text, mode) {
  const prefix =
    mode === "brief"
      ? "Short answer"
      : mode === "builder"
        ? "Maker plan"
        : "Balanced answer";

  if (/ai|assistant|bot/i.test(text)) {
    return `${prefix}:\n1. Decide what the AI should do: chat, answer questions, calculate, remember notes, or use tools.\n2. Build the interface with a message list, text input, send button, and clear button.\n3. Add a response engine. Start local with rules, then connect a real model API when you need stronger answers.\n4. Save chat and notes in localStorage or a small backend file.\n5. Test common prompts, empty inputs, mobile layout, and reset behavior.\n\nThis app is the local first version. It does not send your messages to a server.`;
  }

  if (/website|app|build|make|create|plan/i.test(text)) {
    const subject = extractSubject(text) || "the project";
    return `${prefix} for ${subject}:\n1. Define the main screen and the core action.\n2. Build the smallest working version first.\n3. Add state, validation, and polish.\n4. Test on desktop and mobile.\n\nFor a real model response, connect this UI to your Python agent or an OpenAI API endpoint.`;
  }

  return `${prefix}: I can help with that. Break the goal into a clear input, the result you want, and any constraints. Then I can turn it into a plan, draft, or implementation.`;
}

function generateReply(text) {
  const lower = text.toLowerCase();
  const mode = getMode();

  if (
    /\b(build|make|create|generate)\b/i.test(text) &&
    (mode === "builder" || /\b(app|game|site|website|page|timer|todo|task|counter|tool)\b/i.test(text))
  ) {
    const project = buildProject(text);
    return {
      content:
        `${project.summary}\n\nUse the preview below to test it. Download saves it as ${project.filename}.`,
      project,
    };
  }

  if (/\b(time|date|today)\b/.test(lower)) {
    return new Intl.DateTimeFormat(undefined, {
      dateStyle: "full",
      timeStyle: "medium",
    }).format(new Date());
  }

  if (/^(remember|save|note)\b/i.test(text)) {
    return saveNote(text) || "Tell me what to remember after the word remember.";
  }

  if (/what.*remember|notes?/i.test(text)) {
    const notes = JSON.parse(localStorage.getItem(notesKey) || "[]");
    if (!notes.length) {
      return "I do not have any saved notes yet.";
    }
    return notes.map((note, index) => `${index + 1}. ${note.text}`).join("\n");
  }

  const calculation = calculateExpression(text);
  if (calculation) {
    return calculation;
  }

  if (/^summari[sz]e\b/i.test(text)) {
    return summarize(text, mode);
  }

  if (/\b(code|javascript|html|css|function|handler|bug|debug)\b/i.test(text)) {
    return codeHelp(text, mode);
  }

  if (/\b(write|draft|email|message|paragraph|copy)\b/i.test(text)) {
    return draftText(text, mode);
  }

  return makePlan(text, mode);
}

function addMessage(role, content, project = null) {
  const message = { role, content };
  if (project) {
    message.project = project;
  }
  messages.push(message);
  saveMessages();
  renderMessages();
}

function submitMessage(text) {
  const content = text.trim();
  if (!content) {
    return;
  }

  addMessage("user", content);
  input.value = "";
  input.style.height = "auto";

  window.setTimeout(() => {
    const reply = generateReply(content);
    if (typeof reply === "string") {
      addMessage("assistant", reply);
    } else {
      addMessage("assistant", reply.content, reply.project);
    }
  }, 220);
}

composer.addEventListener("submit", (event) => {
  event.preventDefault();
  submitMessage(input.value);
});

input.addEventListener("input", () => {
  input.style.height = "auto";
  input.style.height = `${input.scrollHeight}px`;
});

input.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    submitMessage(input.value);
  }
});

clearButton.addEventListener("click", () => {
  messages = starterMessages;
  saveMessages();
  renderMessages();
  input.focus();
});

promptButtons.forEach((button) => {
  button.addEventListener("click", () => {
    input.value = button.dataset.prompt || "";
    input.focus();
    input.dispatchEvent(new Event("input"));
  });
});

renderMessages();
