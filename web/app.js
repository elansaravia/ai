const messages = document.querySelector("#messages");
const form = document.querySelector("#form");
const input = document.querySelector("#input");
const status = document.querySelector("#status");
const reset = document.querySelector("#reset");
const voice = document.querySelector("#voice");
const mark = document.querySelector("#mark");
const webToken = window.localStorage.getItem("phoenixWebToken") || "";

function drawMark() {
  const ctx = mark.getContext("2d");
  ctx.clearRect(0, 0, 56, 56);
  ctx.fillStyle = "#111416";
  ctx.fillRect(0, 0, 56, 56);
  ctx.strokeStyle = "#e3b15e";
  ctx.lineWidth = 3;
  ctx.beginPath();
  ctx.moveTo(28, 47);
  ctx.bezierCurveTo(14, 35, 15, 18, 28, 8);
  ctx.bezierCurveTo(42, 18, 42, 35, 28, 47);
  ctx.stroke();
  ctx.strokeStyle = "#91c7b1";
  ctx.beginPath();
  ctx.moveTo(28, 47);
  ctx.bezierCurveTo(21, 32, 27, 21, 37, 13);
  ctx.stroke();
}

function addMessage(role, text) {
  const node = document.createElement("div");
  node.className = `message ${role}`;
  node.textContent = text;
  messages.appendChild(node);
  messages.scrollTop = messages.scrollHeight;
}

function setStatus(text) {
  status.textContent = text;
}

async function sendMessage(text) {
  addMessage("user", text);
  setStatus("Thinking...");
  input.disabled = true;
  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: apiHeaders(),
      body: JSON.stringify({ message: text }),
    });
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.error || "Request failed");
    addMessage("phoenix", payload.answer);
    setStatus("Ready");
  } catch (error) {
    addMessage("system", `Error: ${error.message}`);
    setStatus("Error");
  } finally {
    input.disabled = false;
    input.focus();
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  const text = input.value.trim();
  if (!text) return;
  input.value = "";
  sendMessage(text);
});

reset.addEventListener("click", async () => {
  await fetch("/api/reset", { method: "POST", headers: apiHeaders() });
  messages.innerHTML = "";
  addMessage("system", "Chat reset.");
  setStatus("Ready");
});

function apiHeaders() {
  const headers = { "Content-Type": "application/json" };
  if (webToken) headers.Authorization = `Bearer ${webToken}`;
  return headers;
}

function startVoice() {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRecognition) {
    addMessage("system", "Voice input is not supported in this browser. Try Chrome or Edge.");
    return;
  }

  const recognition = new SpeechRecognition();
  recognition.lang = "en-US";
  recognition.interimResults = false;
  recognition.maxAlternatives = 3;
  voice.classList.add("listening");
  setStatus("Listening...");

  recognition.onresult = (event) => {
    const transcript = Array.from(event.results[0])
      .map((result) => result.transcript)
      .sort((a, b) => b.length - a.length)[0]
      .trim();
    input.value = transcript;
    setStatus("Voice captured. Edit or send.");
  };

  recognition.onerror = (event) => {
    addMessage("system", `Voice error: ${event.error}`);
    setStatus("Ready");
  };

  recognition.onend = () => {
    voice.classList.remove("listening");
    if (status.textContent === "Listening...") setStatus("Ready");
    input.focus();
  };

  recognition.start();
}

voice.addEventListener("click", startVoice);
window.addEventListener("keydown", (event) => {
  if (event.ctrlKey && event.key.toLowerCase() === "w") {
    event.preventDefault();
    startVoice();
  }
});

input.addEventListener("input", () => {
  input.style.height = "auto";
  input.style.height = `${input.scrollHeight}px`;
});

drawMark();
addMessage("system", "Phoenix is ready. Press Ctrl+W for browser voice input.");
input.focus();
