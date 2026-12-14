const DATA = __DATA__;
const stage = document.querySelector(".ck-stage");
const readout = document.querySelector("[data-readout]");
const still = matchMedia("(prefers-reduced-motion: reduce)");
const SPEEDS = [1 / 8, 1];
let speedIndex = 0;
let angle = 0;
let target = 0;
let frame = 0;
let last = 0;
let visible = false;
let touring = !still.matches;
let idle = 0;
let tilt = M.key.tilt;
let press = null;
let result = null;
let lid = 0;
let lidTarget = 0;
let perDay = 10;
let tourClock = 0;
let tourStep = -1;
let own = true;
let dirty = true;
let held = null;
const comma = (x, digits) => x.toFixed(digits).replace(".", ",");
const lifeText = () => {
  const days = lifeDays(perDay, DATA.perPress);
  return days >= 60 ? `≈ ${Math.round(days / 30)} meses` : `≈ ${Math.round(days)} dias`;
};
const PHASES = { acordando: "acordando", indo: "descendo", voltando: "voltando", desligando: "boost desligando", dormindo: "dormindo" };
const say = (text) => {
  if (readout.textContent !== text) readout.textContent = text;
};
const describe = () => {
  stage.setAttribute("aria-valuenow", String(Math.round((((angle % 360) + 360) % 360))));
  stage.setAttribute("aria-valuetext", `tecla ${tilt < 0 ? "ligada" : "desligada"}, tampa ${lidTarget ? "aberta" : "fechada"}, ${perDay} apertos por dia, autonomia ${lifeText()}`);
};
const show = () => {
  if (press) {
    const f = press.sim.frames[Math.min(press.sim.frames.length - 1, Math.floor(press.time / 0.001))];
    const what = press.side > 0 ? "liga" : "desliga";
    const contact = f.mA >= M.contactMa ? (f.mA >= M.servo.stallMa ? " · no batente" : " · empurrando") : "";
    say(`${what} · ${PHASES[f.phase]} · ${Math.round(f.mA)} mA${contact}`);
    return;
  }
  if (result && result.until > performance.now()) {
    say(result.text);
    return;
  }
  say(`dormindo · ${M.sleepUa} µA · ${lifeText()} · ${perDay}/dia`);
};
const hold = () => {
  held = null;
  touring = false;
  clearTimeout(idle);
  idle = setTimeout(() => {
    touring = !still.matches;
    tourStep = -1;
    tourClock = 0;
    run();
  }, 6000);
};
let queued = null;
const startPress = (side) => {
  if (press) {
    queued = side;
    return;
  }
  press = { side, sim: simulatePress(side, tilt), time: 0 };
  result = null;
  run();
};
const controller = TURN.mount(stage, DATA.turn, {
  follow: (values) => values,
  onHold: () => {
    touring = false;
    clearTimeout(idle);
  },
  onFrame: (turned) => {
    if (!own) {
      const v = turned.values;
      angle = target = v.mesa ?? angle;
      tilt = v.tecla ?? tilt;
      lid = lidTarget = Math.min(1, Math.max(0, (v.tampa ?? 0) / DATA.lidTravel));
      press = null;
      result = null;
      held = v;
    }
  },
});
own = false;
const valuesNow = () => {
  if (held) return held;
  let braco = 0;
  let tecla = tilt;
  if (press) {
    const f = press.sim.frames[Math.min(press.sim.frames.length - 1, Math.floor(press.time / 0.001))];
    braco = f.a;
    tecla = f.tilt;
  }
  return { mesa: angle, braco, tecla, tampa: DATA.lidTravel * (lid * lid * (3 - 2 * lid)) };
};
const draw = () => {
  own = true;
  controller.set(valuesNow());
  own = false;
  dirty = false;
};
const TOUR = [
  [1.5, () => startPress(1)],
  [6, () => startPress(-1)],
  [10.5, () => (lidTarget = 1)],
  [16, () => (lidTarget = 0)],
];
const TOUR_LENGTH = 20;
function tick(now) {
  const dt = last ? Math.min((now - last) / 1000, 1 / 30) : 1 / 60;
  last = now;
  const calm = still.matches;
  if (calm) {
    touring = false;
    clearTimeout(idle);
  }
  if (touring) {
    target += 7 * dt;
    tourClock += dt;
    if (tourClock >= TOUR_LENGTH) {
      tourClock -= TOUR_LENGTH;
      tourStep = -1;
    }
    while (tourStep + 1 < TOUR.length && TOUR[tourStep + 1][0] <= tourClock) TOUR[++tourStep][1]();
  }
  const before = angle;
  angle = calm ? target : angle + (target - angle) * (1 - Math.exp(-dt / 0.12));
  if (Math.abs(target - angle) < 1e-3) angle = target;
  if (angle !== before) dirty = true;
  if (press) {
    press.time += calm ? press.sim.duration : dt * SPEEDS[speedIndex];
    dirty = true;
    if (press.time >= press.sim.duration) {
      const sim = press.sim;
      const side = press.side;
      tilt = sim.frames[sim.frames.length - 1].tilt;
      const word = side > 0 ? "ligada" : "desligada";
      result = {
        until: performance.now() + 3500,
        text: sim.confirmed ? `${word} ✓ · ${Math.round(sim.pushMa)} mA · ${comma(pressCharge(sim.frames), 2)} mAh` : `já estava ${word} · ${M.servo.stallMa} mA`,
      };
      press = null;
      describe();
      if (queued !== null) {
        const next = queued;
        queued = null;
        startPress(next);
      }
    }
  }
  const lidBefore = lid;
  lid = calm ? lidTarget : lid + (lidTarget - lid) * (1 - Math.exp(-dt / 0.35));
  if (Math.abs(lidTarget - lid) < 1e-4) lid = lidTarget;
  if (lid !== lidBefore) dirty = true;
  if (dirty) draw();
  show();
  const waiting = result && result.until > performance.now();
  const settled = !touring && angle === target && !press && lid === lidTarget && !waiting;
  frame = visible && !settled ? requestAnimationFrame(tick) : 0;
}
const run = () => {
  if (!frame && visible) {
    last = 0;
    frame = requestAnimationFrame(tick);
  }
};
new IntersectionObserver(
  (entries) => {
    visible = entries[entries.length - 1].isIntersecting;
    if (visible) run();
    else if (frame) {
      cancelAnimationFrame(frame);
      frame = 0;
    }
  },
  { rootMargin: "120px 0px" },
).observe(stage);
let drag = null;
stage.addEventListener("pointerdown", (event) => {
  hold();
  drag = { from: controller.angleAt(event.clientX, event.clientY, DATA.faceZ, "mesa"), base: target, id: event.pointerId, captured: false };
});
stage.addEventListener("pointermove", (event) => {
  if (!drag || event.pointerId !== drag.id) return;
  hold();
  const delta = controller.angleAt(event.clientX, event.clientY, DATA.faceZ, "mesa") - drag.from;
  if (!drag.captured && Math.abs(delta) > 1.5) {
    drag.captured = true;
    stage.setPointerCapture(event.pointerId);
    stage.setAttribute("data-drag", "");
  }
  if (!drag.captured) return;
  target = drag.base + delta;
  describe();
  run();
});
const release = (event) => {
  if (!drag || event.pointerId !== drag.id) return;
  drag = null;
  stage.removeAttribute("data-drag");
  try {
    stage.releasePointerCapture(event.pointerId);
  } catch {}
};
stage.addEventListener("pointerup", release);
stage.addEventListener("pointercancel", release);
const command = (key, shift = false) => {
  let handled = true;
  if (key === "l") startPress(1);
  else if (key === "d") startPress(-1);
  else if (key === "a") lidTarget = lidTarget ? 0 : 1;
  else if (key === "s") speedIndex = (speedIndex + 1) % SPEEDS.length;
  else if (key === "+" || key === "=") perDay = Math.min(200, perDay + (perDay >= 20 ? 10 : 1));
  else if (key === "-" || key === "_") perDay = Math.max(1, perDay - (perDay > 20 ? 10 : 1));
  else if (key === "arrowleft") target -= shift ? 45 : 15;
  else if (key === "arrowright") target += shift ? 45 : 15;
  else handled = false;
  if (!handled) return false;
  hold();
  result = null;
  describe();
  run();
  return true;
};
for (const button of document.querySelectorAll(".ck-buttons [data-key]")) button.addEventListener("click", () => command(button.dataset.key));
stage.addEventListener("keydown", (event) => {
  if (command(event.key.toLowerCase(), event.shiftKey)) event.preventDefault();
});
draw();
describe();
show();
