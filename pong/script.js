const canvas = document.getElementById("game");
const ctx = canvas.getContext("2d");
const playerScoreEl = document.getElementById("playerScore");
const cpuScoreEl = document.getElementById("cpuScore");
const statusEl = document.getElementById("status");
const startButton = document.getElementById("startButton");
const resetButton = document.getElementById("resetButton");

const state = {
  running: false,
  winner: null,
  keys: new Set(),
  lastTime: 0,
  playerScore: 0,
  cpuScore: 0,
  paddleWidth: 14,
  paddleHeight: 104,
  ballSize: 14,
  player: { x: 34, y: 218, speed: 560 },
  cpu: { x: 912, y: 218, speed: 430 },
  ball: { x: 480, y: 270, vx: 410, vy: 190 },
};

function clamp(value, min, max) {
  return Math.max(min, Math.min(max, value));
}

function resetBall(direction = Math.random() > 0.5 ? 1 : -1) {
  state.ball.x = canvas.width / 2;
  state.ball.y = canvas.height / 2;
  state.ball.vx = direction * 410;
  state.ball.vy = (Math.random() * 260 + 110) * (Math.random() > 0.5 ? 1 : -1);
}

function resetGame() {
  state.running = false;
  state.winner = null;
  state.playerScore = 0;
  state.cpuScore = 0;
  state.player.y = (canvas.height - state.paddleHeight) / 2;
  state.cpu.y = (canvas.height - state.paddleHeight) / 2;
  resetBall();
  updateHud("Press Space to start");
  draw();
}

function updateHud(message) {
  playerScoreEl.textContent = state.playerScore;
  cpuScoreEl.textContent = state.cpuScore;
  statusEl.textContent = message;
  startButton.textContent = state.running ? "Pause" : "Start";
}

function startGame() {
  if (state.running) return;
  if (state.winner) {
    resetGame();
  }
  state.running = true;
  state.lastTime = performance.now();
  updateHud("Playing");
  requestAnimationFrame(loop);
}

function togglePause() {
  if (state.running) {
    state.running = false;
    updateHud("Paused - press Space");
    return;
  }

  startGame();
}

function scorePoint(side) {
  if (side === "player") {
    state.playerScore += 1;
    resetBall(-1);
  } else {
    state.cpuScore += 1;
    resetBall(1);
  }

  if (state.playerScore >= 7 || state.cpuScore >= 7) {
    state.running = false;
    state.winner = state.playerScore > state.cpuScore ? "Player" : "CPU";
    updateHud(`${state.winner} wins - press Space`);
    return;
  }

  updateHud("Playing");
}

function movePlayer(dt) {
  let direction = 0;
  if (state.keys.has("w") || state.keys.has("arrowup")) direction -= 1;
  if (state.keys.has("s") || state.keys.has("arrowdown")) direction += 1;
  state.player.y = clamp(
    state.player.y + direction * state.player.speed * dt,
    0,
    canvas.height - state.paddleHeight
  );
}

function moveCpu(dt) {
  const ballCenter = state.ball.y + state.ballSize / 2;
  const ballComingAtCpu = state.ball.vx > 0;
  const target = ballComingAtCpu
    ? ballCenter - state.paddleHeight / 2
    : canvas.height / 2 - state.paddleHeight / 2;
  const distance = target - state.cpu.y;
  const step = clamp(distance, -state.cpu.speed * dt, state.cpu.speed * dt);
  state.cpu.y = clamp(state.cpu.y + step, 0, canvas.height - state.paddleHeight);
}

function rectsOverlap(ax, ay, aw, ah, bx, by, bw, bh) {
  return ax < bx + bw && ax + aw > bx && ay < by + bh && ay + ah > by;
}

function bounceFromPaddle(paddle, isPlayer) {
  const paddleCenter = paddle.y + state.paddleHeight / 2;
  const ballCenter = state.ball.y + state.ballSize / 2;
  const offset = (ballCenter - paddleCenter) / (state.paddleHeight / 2);
  const speed = getReturnSpeed(isPlayer);
  state.ball.vx = speed * (isPlayer ? 1 : -1);
  state.ball.vy = isPlayer ? offset * 430 : getCpuReturnVelocity(speed);
  state.ball.x = isPlayer
    ? paddle.x + state.paddleWidth + 0.5
    : paddle.x - state.ballSize - 0.5;
}

function getReturnSpeed(isPlayer) {
  const nextSpeed = Math.abs(state.ball.vx) + (isPlayer ? 28 : 12);
  if (isPlayer) return Math.min(nextSpeed, 760);

  const playerNeedsHelp = state.cpuScore >= state.playerScore || state.cpuScore >= 5;
  return Math.min(nextSpeed, playerNeedsHelp ? 540 : 620);
}

function getCpuReturnVelocity(speed) {
  const playerCenter = state.player.y + state.paddleHeight / 2;
  const ballCenter = state.ball.y + state.ballSize / 2;
  const horizontalDistance = state.ball.x - (state.player.x + state.paddleWidth);
  const travelTime = horizontalDistance / speed;
  const playerNeedsHelp = state.cpuScore >= state.playerScore || state.cpuScore >= 5;
  const targetPadding = playerNeedsHelp
    ? state.paddleHeight * 0.14
    : state.paddleHeight * 0.32;
  const targetCenter = clamp(
    playerCenter,
    targetPadding,
    canvas.height - targetPadding
  );

  return clamp((targetCenter - ballCenter) / travelTime, -360, 360);
}

function update(dt) {
  if (!state.running) return;

  movePlayer(dt);
  moveCpu(dt);

  state.ball.x += state.ball.vx * dt;
  state.ball.y += state.ball.vy * dt;

  if (state.ball.y <= 0 || state.ball.y + state.ballSize >= canvas.height) {
    state.ball.y = clamp(state.ball.y, 0, canvas.height - state.ballSize);
    state.ball.vy *= -1;
  }

  if (
    rectsOverlap(
      state.ball.x,
      state.ball.y,
      state.ballSize,
      state.ballSize,
      state.player.x,
      state.player.y,
      state.paddleWidth,
      state.paddleHeight
    ) && state.ball.vx < 0
  ) {
    bounceFromPaddle(state.player, true);
  }

  if (
    rectsOverlap(
      state.ball.x,
      state.ball.y,
      state.ballSize,
      state.ballSize,
      state.cpu.x,
      state.cpu.y,
      state.paddleWidth,
      state.paddleHeight
    ) && state.ball.vx > 0
  ) {
    bounceFromPaddle(state.cpu, false);
  }

  if (state.ball.x + state.ballSize < 0) {
    scorePoint("cpu");
    return;
  }

  if (state.ball.x > canvas.width) {
    scorePoint("player");
  }
}

function drawNet() {
  ctx.fillStyle = "rgba(244, 247, 251, 0.28)";
  for (let y = 18; y < canvas.height; y += 34) {
    ctx.fillRect(canvas.width / 2 - 2, y, 4, 18);
  }
}

function draw() {
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  ctx.fillStyle = "#060708";
  ctx.fillRect(0, 0, canvas.width, canvas.height);

  drawNet();

  ctx.fillStyle = "#43d9ad";
  ctx.fillRect(state.player.x, state.player.y, state.paddleWidth, state.paddleHeight);

  ctx.fillStyle = "#ffcc66";
  ctx.fillRect(state.cpu.x, state.cpu.y, state.paddleWidth, state.paddleHeight);

  ctx.fillStyle = "#f4f7fb";
  ctx.fillRect(state.ball.x, state.ball.y, state.ballSize, state.ballSize);
}

function loop(now) {
  if (!state.running) {
    draw();
    return;
  }

  const dt = Math.min((now - state.lastTime) / 1000, 0.033);
  state.lastTime = now;
  update(dt);
  draw();
  requestAnimationFrame(loop);
}

function setPointerPaddle(clientY) {
  const rect = canvas.getBoundingClientRect();
  const y = ((clientY - rect.top) / rect.height) * canvas.height;
  state.player.y = clamp(y - state.paddleHeight / 2, 0, canvas.height - state.paddleHeight);
}

canvas.addEventListener("mousemove", (event) => setPointerPaddle(event.clientY));
canvas.addEventListener("touchmove", (event) => {
  event.preventDefault();
  setPointerPaddle(event.touches[0].clientY);
}, { passive: false });
canvas.addEventListener("pointerdown", (event) => {
  setPointerPaddle(event.clientY);
  if (!state.running && !state.winner) startGame();
});

window.addEventListener("keydown", (event) => {
  const key = event.key.toLowerCase();
  state.keys.add(key);
  if (key === " " || key === "spacebar") {
    event.preventDefault();
    togglePause();
  }
});

window.addEventListener("keyup", (event) => {
  state.keys.delete(event.key.toLowerCase());
});

startButton.addEventListener("click", togglePause);
resetButton.addEventListener("click", resetGame);

resetGame();
