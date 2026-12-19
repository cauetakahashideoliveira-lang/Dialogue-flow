// Modelo do clicador a pilha: uma única fonte de verdade para o movimento, a leitura e a legenda.
// Unidades: mm, graus, segundos, mA. Este arquivo é inlinado na página (o build tira os "export").
// Nada aqui importa outro módulo, para que o mesmo texto rode no Node e no navegador.

export const M = {
  // Geometria no plano y-z (corte pelo eixo do servo). Os dois eixos são paralelos a x.
  lever: { pivot: [0, 33], rollerY: 15, rollerZ: 27, rollerR: 2.2, range: 24 },
  key: { pivot: [0, 19], poly: [[-18, 16.5], [18, 16.5], [18, 21.5], [0, 23], [-18, 21.5]], tilt: 6 },
  // Servo MG90S a 5 V: 0,1 s por 60° sem carga, torque de travamento 1,8 kgf·cm.
  servo: { speed: 600, stallTorque: 0.1766, freeMa: 180, stallMa: 700 },
  // Tecla de parede típica: 3 N para virar.
  keyForce: 3.0,
  // INA219: acima deste valor o braço encostou em algo.
  contactMa: 260,
  // Firmware: o servo trava há 150 ms → solta e volta.
  stallHold: 0.15,
  wake: 0.03,
  // Energia: 2 pilhas AAA NiMH (Eneloop 800 mAh), conversor boost 5 V com 85 % de eficiência.
  cells: { count: 2, mAh: 800, volts: 1.2, usable: 0.8, selfPerYear: 0.15 },
  boostEff: 0.85,
  sleepUa: 20,
};

const rad = (d) => (d * Math.PI) / 180;
const rot = ([y, z], [cy, cz], deg) => {
  const c = Math.cos(rad(deg));
  const s = Math.sin(rad(deg));
  const dy = y - cy;
  const dz = z - cz;
  return [cy + dy * c - dz * s, cz + dy * s + dz * c];
};

// Centro do rolete (lado +1 = +y, "liga"; lado -1 = -y, "desliga") com o braço no ângulo a.
export function rollerAt(side, a) {
  return rot([side * M.lever.rollerY, M.lever.rollerZ], M.lever.pivot, a);
}

// Distância de um ponto ao polígono convexo da tecla inclinada t (negativa se dentro).
export function keyDistance(p, t) {
  const poly = M.key.poly.map((q) => rot(q, M.key.pivot, t));
  let inside = true;
  let best = Infinity;
  for (let i = 0; i < poly.length; i++) {
    const a = poly[i];
    const b = poly[(i + 1) % poly.length];
    const ab = [b[0] - a[0], b[1] - a[1]];
    const ap = [p[0] - a[0], p[1] - a[1]];
    const cross = ab[0] * ap[1] - ab[1] * ap[0];
    if (cross > 0) inside = false;
    const u = Math.max(0, Math.min(1, (ap[0] * ab[0] + ap[1] * ab[1]) / (ab[0] * ab[0] + ab[1] * ab[1])));
    best = Math.min(best, Math.hypot(ap[0] - ab[0] * u, ap[1] - ab[1] * u));
  }
  return inside ? -best : best;
}

export const gapAt = (side, a, t) => keyDistance(rollerAt(side, a), t) - M.lever.rollerR;

// Maior inclinação (no sentido do lado apertado) que o rolete deixa a tecla ter.
// Lado +1 empurra a ponta +y para baixo: t só pode diminuir.
export function pushedTilt(side, a, t) {
  if (gapAt(side, a, t) >= 0) return t;
  const end = -side * M.key.tilt;
  if (gapAt(side, a, end) < 0) return null;
  let lo = end;
  let hi = t;
  for (let i = 0; i < 40; i++) {
    const mid = (lo + hi) / 2;
    if (gapAt(side, a, mid) >= 0) lo = mid;
    else hi = mid;
  }
  return lo;
}

// Ângulo em que o rolete encosta na tecla parada em t, vindo de a0 rumo a a1.
export function contactAngle(side, a0, a1, t) {
  if (gapAt(side, a1, t) >= 0) return a1;
  let lo = a0;
  let hi = a1;
  for (let i = 0; i < 40; i++) {
    const mid = (lo + hi) / 2;
    if (gapAt(side, mid, t) >= 0) lo = mid;
    else hi = mid;
  }
  return lo;
}

// Corrente do servo para um torque de carga (N·m), linear entre livre e travado.
export const currentFor = (torque) => M.servo.freeMa + (M.servo.stallMa - M.servo.freeMa) * Math.min(1, torque / M.servo.stallTorque);
export const leverArm = () => Math.hypot(M.lever.rollerY, M.lever.rollerZ - M.lever.pivot[1]) / 1000;

// Um aperto inteiro, simulado em passos de 1 ms a partir da tecla em t0.
// Devolve a linha do tempo: { t, a, tilt, mA, phase } a cada passo, e o resumo.
export function simulatePress(side, t0) {
  const dt = 0.001;
  const target = -side * (M.lever.range - 2);
  const pushMa = currentFor(M.keyForce * leverArm());
  const frames = [];
  let a = 0;
  let tilt = t0;
  let time = 0;
  let phase = "acordando";
  let stall = 0;
  let snapping = false;
  let flipped = false;
  let peak = 0;
  let pushSeen = false;
  const end = -side * M.key.tilt;
  while (time < 2) {
    let mA = 0;
    if (phase === "acordando") {
      if (time >= M.wake) phase = "indo";
    } else if (phase === "indo") {
      const want = a + Math.sign(target - a) * Math.min(Math.abs(target - a), M.servo.speed * dt);
      const pushed = pushedTilt(side, want, tilt);
      if (pushed === null) {
        a = contactAngle(side, a, want, end);
        mA = M.servo.stallMa;
        stall += dt;
        if (stall >= M.stallHold) phase = "voltando";
      } else {
        const pushing = pushed !== tilt && !snapping;
        a = want;
        tilt = pushed;
        if (pushing) {
          pushSeen = true;
          mA = pushMa;
        } else mA = M.servo.freeMa;
        stall = 0;
        if (Math.abs(a - target) < 1e-9) phase = "voltando";
      }
    } else if (phase === "voltando") {
      a -= Math.sign(a) * Math.min(Math.abs(a), M.servo.speed * dt);
      mA = M.servo.freeMa;
      if (Math.abs(a) < 1e-9) {
        a = 0;
        phase = "desligando";
        stall = time;
      }
    } else if (phase === "desligando") {
      if (time - stall >= M.wake) break;
    }
    // A tecla é biestável: passou do meio, a mola a leva ao outro batente.
    if (side * tilt < 0 && side * t0 > 0) {
      snapping = true;
      flipped = true;
    }
    if (snapping) {
      tilt += (end - tilt) * (1 - Math.exp(-dt / 0.012));
      if (Math.abs(end - tilt) < 0.01) tilt = end;
    }
    peak = Math.max(peak, mA);
    frames.push({ t: time, a, tilt, mA, phase });
    time += dt;
  }
  frames.push({ t: time, a: 0, tilt, mA: 0, phase: "dormindo" });
  return { frames, flipped, pushSeen, peak, duration: time, pushMa, confirmed: pushSeen && flipped };
}

// Carga gasta por aperto (mAh), tirada da bateria pelo boost.
export function pressCharge(frames) {
  const volts = M.cells.count * M.cells.volts;
  let mAs = 0;
  for (let i = 1; i < frames.length; i++) mAs += ((frames[i].mA * 5) / (M.boostEff * volts)) * (frames[i].t - frames[i - 1].t);
  return mAs / 3600;
}

// Autonomia em dias para n apertos por dia.
export function lifeDays(perDay, perPress) {
  const usable = M.cells.mAh * M.cells.usable;
  const sleep = (M.sleepUa / 1000) * 24;
  const self = (M.cells.mAh * M.cells.selfPerYear) / 365;
  return usable / (sleep + self + perDay * perPress);
}
