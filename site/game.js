const elements = Object.fromEntries(
  ["edition", "seconds", "title", "instruction", "play", "start", "share", "feedback", "watch"]
    .map((id) => [id, document.getElementById(id)]),
);
const names = {
  diamond: "rombo", "tilted-diamond": "rombo inclinado", triangle: "triángulo",
  "down-triangle": "triángulo invertido", cross: "cruz", circle: "círculo",
};
const secondsToPlay = 30;
let challenge;
let timer;
let startTime;
let phase;
let result;

async function matchesAnswer(value) {
  const data = new TextEncoder().encode(challenge.date + "|" + value);
  const bytes = new Uint8Array(await crypto.subtle.digest("SHA-256", data));
  return Array.from(bytes, b=>b.toString(16).padStart(2,"0")).join("") === challenge.check;
}

function setPhase(next) {
  phase = next;
  elements.play.replaceChildren();
  const memory = challenge.type === "memory";
  const finished = next === "done";
  const changedBoard = Boolean(challenge.after);
  const hidden = next === "mask" || (memory && !changedBoard && next === "solve");
  const columns = challenge.columns ?? 4;
  const sequence = challenge.type === "sequence";
  elements.instruction.textContent = memory && next === "look"
    ? `Tienes ${challenge.look_seconds ?? 6} segundos para memorizar las casillas.`
    : challenge.prompt;
  const board = document.createElement("div");
  board.className = "board";
  board.style.setProperty("--columns", sequence && !challenge.columns ? 6 : columns);
  const symbols = changedBoard && next !== "look" ? challenge.after : challenge.symbols;
  symbols.forEach((shape, index) => {
    const coordinate = sequence ? "" : "ABCDEF"[index % columns] + (Math.floor(index / columns) + 1);
    const pickCell = challenge.type === "odd" || changedBoard;
    const target = memory && index === challenge.target && (hidden || finished);
    const tile = makeTile(hidden ? "" : shape, coordinate, pickCell && next === "solve");
    if (target) {
      tile.classList.add("focus");
      if (hidden) tile.append("?");
    }
    if (pickCell) {
      tile.addEventListener("click", () => finish(index));
    }
    board.append(tile);
  });
  if (sequence) {
    const empty = makeTile("", "", false);
    empty.textContent = "?";
    board.append(empty);
  }
  elements.play.append(board);
  if (challenge.choices.length && next !== "look") {
    const choices = document.createElement("div");
    choices.className = "board";
    challenge.choices.forEach((shape, index) => {
      const choice = makeTile(shape, "ABCD"[index], !finished);
      choice.addEventListener("click", () => finish(index));
      choices.append(choice);
    });
    elements.play.append(choices);
  }
}

function makeTile(shape, label, clickable) {
  const tile = document.createElement(clickable ? "button" : "div");
  tile.className = "tile";
  if (clickable) tile.type = "button";
  if (label) {
    const coordinate = document.createElement("span");
    coordinate.className = "cell";
    coordinate.textContent = label;
    tile.append(coordinate);
  }
  if (shape) {
    const drawing = document.createElement("span");
    const isNumber = /^\d+$/.test(shape);
    drawing.className = isNumber ? "tile-number" : "shape " + shape;
    if (isNumber) drawing.textContent = shape;
    drawing.setAttribute("aria-hidden", "true");
    tile.append(drawing);
    tile.setAttribute("aria-label", [label, isNumber ? shape : names[shape]].filter(Boolean).join(", "));
  }
  return tile;
}

async function finish(guess) {
  if (!["solve", "look", "mask"].includes(phase)) return;
  clearInterval(timer);
  const elapsed = (performance.now() - startTime) / 1000;
  const seconds = Math.min(secondsToPlay, Math.ceil(elapsed));
  phase = "checking";
  const won = guess !== null && elapsed < secondsToPlay && await matchesAnswer(guess);
  elements.feedback.textContent = (won ? `¡Lo pillaste en ${seconds} s! ` :
    elapsed >= secondsToPlay ? "¡Tiempo! " : "Casi. ") + "Déjalo en los comentarios.";
  result = won ? `Lo pillé en ${seconds} s` : "¿Tú lo pillas?";
  elements.seconds.textContent = Math.max(0, secondsToPlay - Math.ceil(elapsed));
  setPhase("done");
  elements.start.hidden = false;
  elements.start.textContent = "Volver a jugar";
  elements.share.hidden = false;
}

function updateClock() {
  const elapsed = (performance.now() - startTime) / 1000;
  const lookSeconds = challenge.look_seconds ?? 6;
  const left = Math.max(0, Math.ceil(secondsToPlay - elapsed));
  elements.seconds.textContent = left;
  if (!left) finish(null);
  else if (phase === "look" && elapsed >= lookSeconds) setPhase(challenge.after ? "mask" : "solve");
  else if (phase === "mask" && elapsed >= lookSeconds + .55) setPhase("solve");
}

elements.start.addEventListener("click", () => {
  elements.start.hidden = true;
  elements.share.hidden = true;
  elements.feedback.textContent = "";
  const memory = challenge.type === "memory";
  startTime = performance.now();
  setPhase(memory ? "look" : "solve");
  updateClock();
  timer = setInterval(updateClock, 100);
});

elements.share.addEventListener("click", async () => {
  const message = `Píllalo en 30 · Reto ${challenge.number}. ${result}.`;
  try {
    if (navigator.share) await navigator.share({ text: message, url: location.href });
    else {
      await navigator.clipboard.writeText(message + " " + location.href);
      elements.feedback.textContent = "Resultado copiado.";
    }
  } catch (error) {
    if (error.name !== "AbortError") elements.feedback.textContent = message;
  }
});

try {
  const response = await fetch("./reto.json", { cache: "no-store" });
  if (!response.ok) throw new Error("Reto no disponible");
  challenge = await response.json();
  elements.title.textContent = challenge.label[0] + challenge.label.slice(1).toLowerCase();
  elements.edition.textContent = `Reto ${String(challenge.number).padStart(3, "0")}`;
  elements.instruction.textContent = "Pulsa Jugar para empezar. Tienes 30 segundos.";
  elements.start.hidden = false;
  elements.watch.href = challenge.video;
  elements.watch.hidden = false;
} catch {
  elements.instruction.textContent = "El reto todavía no está disponible. Prueba en un momento.";
}
