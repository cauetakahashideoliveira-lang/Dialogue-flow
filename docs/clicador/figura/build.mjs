// Figura do clicador a pilha (skill anatomy, modo 3D).
// node build.mjs [--light] [--audit [--quick]] [--verify]  →  escreve clicador[-light].html aqui.
import { readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const KIT = join(HERE, "../../../.claude/skills/anatomy");
const k = await import(join(KIT, "kit/iso-kit.mjs"));
const G = await import(join(KIT, "kit/lathe.mjs"));
const A = await import(join(KIT, "kit/audit.mjs"));
const { turning } = await import(join(KIT, "kit/turn-build.mjs"));
const TA = await import(join(KIT, "kit/turn-audit.mjs"));
const { turnScript } = await import(join(KIT, "scripts/inline-kit.mjs"));
import { M, simulatePress, pressCharge, lifeDays } from "./model.mjs";

const argv = process.argv.slice(2);
const theme = argv.includes("--light") ? "light" : "dark";
const WIDTH = 680;
const HEIGHT = 540;
const AZIMUTH = 222;
const ELEVATION = 31;

// ---------- medidas (mm) ----------
const PLATTER_R = 84;
const CX = 14; // centro do prato (o conjunto gira em torno dele)
const PLATTER_H = 6;
const BASE = { x: CX - 104, y: -104, w: 208, d: 208, r: 104 };
const BASE_H = 10;
const FOOT_H = 5;
const BEARING_H = 4;
const PLATE = { x: -40, y: -56, w: 106, d: 112, r: 5 }; // espelho 4x4 da parede
const PLATE_Z0 = PLATTER_H;
const PLATE_Z1 = PLATE_Z0 + 6;
const [, ZS] = M.lever.pivot; // altura do eixo do servo
const [, KZ] = M.key.pivot; // altura do eixo da tecla
const KEY_X = [-23.6, -4.4];
const CHEEK = 2.9;
const BOX = { x: 6, y: -24, w: 54, d: 52, r: 2 };
const TAPE_Z = PLATE_Z1 + 1;
const FLOOR_Z = TAPE_Z + 2;
const WALL = 2;
const TOP_Z = 42;
const LID_H = 2.5;
const LID_TRAVEL = 36;
const SERVO = { x: 6, y: -5.9, w: 27, d: 22.8, r: 1 };
const SERVO_Z0 = ZS - 6.1;
const SERVO_Z1 = ZS + 6.1;
const CELL_R = 5.25;
const CELL_L = 44.5;
const HOLDER = { x: 8.5, y: -5.9, w: 48.5, d: 22.8, r: 1 }; // mesma faixa em y que o servo: nada cruza o plano das paredes da frente
const CELL_Y = [0, 11];
const PCB = { x: 35, y: -21, w: 21, d: 46, r: 1.2 };
const PCB_Z0 = 30;
const PCB_Z1 = 31.6;

const RIM = Array.from({ length: 72 }, (_, i) => [CX + (BASE.w / 2) * Math.cos((i * Math.PI) / 36), (BASE.w / 2) * Math.sin((i * Math.PI) / 36)]);
const P = k.fitProjection([...RIM.map(([x, y]) => [x, y, -BASE_H - FOOT_H - BEARING_H]), ...RIM.map(([x, y]) => [x, y, -BEARING_H]), [CX, 0, TOP_Z + LID_H + LID_TRAVEL + 4]], WIDTH, HEIGHT, { pad: 10, azimuth: AZIMUTH, elevation: ELEVATION });
const at = (p) => k.iso(p, P);
const S = (paths, style) => k.solidSvg(paths, style);
const L = (d, style) => k.lineSvg(d, style);
const D = (points, style) => k.dotsSvg(points, style);
const VERT = (x, y) => G.frameOf([x, y, 0], [0, 0, 1], [1, 0, 0], [0, 1, 0]);
const frameOf = (o, a, u) => {
  const axis = G.unit3(a);
  const uu = u ? G.unit3(G.sub3(u, G.mul3(axis, G.dot3(u, axis)))) : G.frameAlong(o, axis).u;
  return { o, a: axis, u: uu, v: G.cross3(axis, uu) };
};
const ALONG_X = (x, y, z) => frameOf([x, y, z], [1, 0, 0], [0, 0, 1]);
const MINUS_X = (x, y, z) => frameOf([x, y, z], [-1, 0, 0], [0, 0, 1]);

export const R = A.recorder(P);
const put = (item) => R.put({ ...item, shapes: item.shapes.map((shape, index) => R.solid(Object.assign(shape, { name: shape.name ?? (index ? `${item.name}#${index + 1}` : item.name) }))) });

// ---------- bancada (estática) ----------
const Z_BASE = -BEARING_H;
function stand() {
  const z0 = Z_BASE - BASE_H - FOOT_H;
  for (const deg of [45, 135, 225, 315]) {
    const x = CX + 74 * Math.cos((deg * Math.PI) / 180);
    const y = 74 * Math.sin((deg * Math.PI) / 180);
    const svg = S(k.cylinder(x, y, 8, z0, 1.6, P, 28), { tone: "lo" }) + S(k.cylinder(x, y, 6.2, z0 + 1.6, FOOT_H - 1.6, P, 28), { tone: "mid" });
    put({ name: `stand.foot.${deg}`, layer: "back", at: [x, y, z0], svg, shapes: [A.cylinder(x, y, 8, z0, 1.6, { ground: true }), A.cylinder(x, y, 6.2, z0 + 1.6, FOOT_H - 1.6)] });
  }
  const TICK_R = BASE.w / 2 - 5;
  const ticks = k.radialTicks(CX, 0, TICK_R, 72, 6, Z_BASE, [1.2, 2.1], P);
  const screws = [30, 150, 270].map((deg) => [CX + (BASE.w / 2 - 12) * Math.cos((deg * Math.PI) / 180), (BASE.w / 2 - 12) * Math.sin((deg * Math.PI) / 180)]);
  const svg =
    S(k.cylinder(CX, 0, BASE.w / 2, Z_BASE - BASE_H, BASE_H, P, 160, 1.6), { tone: "mid", inner: L(k.sideArc(CX, 0, BASE.w / 2, Z_BASE - BASE_H + 3.5, P, 160), { tone: "faint" }) }) +
    L(k.ring(CX, 0, TICK_R, Z_BASE, P, 160), { tone: "lo" }) +
    L(ticks.minor, { tone: "lo" }) +
    L(ticks.major, { tone: "mid" }) +
    L(screws.map(([x, y]) => k.ring(x, y, 2.2, Z_BASE, P, 16)).join(""), { tone: "lo" }) +
    D(screws.map(([x, y]) => at([x, y, Z_BASE])), { size: 0.5 });
  put({ name: "stand.base", layer: "back", at: [CX, 0, Z_BASE - BASE_H], bias: 4, svg, shapes: [A.cylinder(CX, 0, BASE.w / 2, Z_BASE - BASE_H, BASE_H, { ground: true })] });
  const bearing = S(k.cylinder(CX, 0, 40, Z_BASE, BEARING_H, P, 72, 0.6), { tone: "lo", inner: L(k.sideArc(CX, 0, 40, Z_BASE + 1.6, P, 72), { tone: "faint" }) });
  put({ name: "stand.bearing", layer: "back", at: [CX, 0, Z_BASE], svg: bearing, shapes: [A.cylinder(CX, 0, 40, Z_BASE, BEARING_H)] });
}

// ---------- peças vivas ----------
export const T = turning(P, { recorder: R });
const mesa = T.group("mesa", { turn: { pivot: [CX, 0] } });
const braco = T.group("braco", { parent: mesa, hinge: { point: [0, 0, ZS], axis: [1, 0, 0], range: [-M.lever.range, M.lever.range] } });
const tecla = T.group("tecla", { parent: mesa, hinge: { point: [-14, 0, KZ], axis: [1, 0, 0], range: [-M.key.tilt, M.key.tilt] } });
const tampa = T.group("tampa", { parent: mesa, slide: { direction: [0, 0, 1], travel: LID_TRAVEL } });
const live = T.layer("clicador");
T.stack(["back", "clicador", "front"]);
const ON = { group: mesa, layer: live };
const prism = (name, plan, z0, z1, extra = {}) => T.prism({ name, ...ON, plan, z: z0, h: z1 - z0, steps: extra.steps ?? 2, tone: "mid", ...extra });

// Prato giratório e espelho
T.round({ name: "mesa.prato", ...ON, F: VERT(CX, 0), s0: 0, s1: PLATTER_H, r: PLATTER_R, tone: "mid", crease: "lo", material: "steel", details: { ribs: { s0: 0, s1: PLATTER_H, count: 220, fade: [0.08, 0.5], tone: "lo" }, bolts: [{ s: PLATTER_H, r: PLATTER_R - 6, count: 12, phase: 0.5, size: 0.5, tone: "mid" }] } });
const plateScrews = [[12, -49], [12, 49]].map(([x, y]) => ({ at: [PLATE_Z1, x, y], normal: [0, 0, 1], size: 0.55, tone: "mid" }));
prism("parede.espelho", PLATE, PLATE_Z0, PLATE_Z1, { steps: 6, bevel: 1.2, tone: "hi", crease: "lo", details: { dots: plateScrews, rings: plateScrews.map((d) => ({ at: d.at, normal: [0, 0, 1], r: 2.4, tone: "lo" })) } });

// Interruptor de tecla: base, duas bochechas com mancal, tecla basculante
const MOD = { x: -27, y: -23, w: 26, d: 46, r: 1.4 };
prism("tecla.base", MOD, PLATE_Z1, PLATE_Z1 + 2, { bevel: 0.4, material: "gunmetal" });
for (const [side, x0] of [["-", -27], ["+", -1 - CHEEK]]) prism(`tecla.bochecha${side}`, { x: x0, y: -21, w: CHEEK, d: 42, r: 0.6 }, PLATE_Z1 + 2, KZ + 1, { bevel: 0.3, material: "gunmetal", details: { dots: [{ at: [KZ + 1, x0 + CHEEK / 2, -17], normal: [0, 0, 1], size: 0.4 }, { at: [KZ + 1, x0 + CHEEK / 2, 17], normal: [0, 0, 1], size: 0.4 }] } });
const keyF = { o: [KEY_X[0], 0, 0], a: [1, 0, 0], u: [0, 1, 0], v: [0, 0, 1] };
const keyPart = T.prism({ name: "tecla.tecla", group: tecla, layer: live, F: keyF, polygon: M.key.poly, s0: 0, s1: KEY_X[1] - KEY_X[0], tone: "hi", crease: "lo", bevel: 0.5 });
for (const [side, x0, dir] of [["-", KEY_X[0], -1], ["+", KEY_X[1], 1]]) T.round({ name: `tecla.mancal${side}`, group: tecla, layer: live, F: frameOf([x0, 0, KZ], [dir, 0, 0], [0, 0, 1]), s0: 0, s1: 0.5, r: 1.8, tone: "mid", material: "steel" });
// marcas I e O gravadas nas duas metades da tecla
const slopeZ = (y) => 23 - (1.5 * Math.abs(y)) / 18;
T.plane({ part: keyPart, o: [-14, 10, slopeZ(10) + 0.01], u: [1, 0, 0], v: G.unit3([0, 1, -1.5 / 18]), svg: `<path class="iso-line" data-tone="mid" d="M-0.35 -2.2L0.35 -2.2L0.35 2.2L-0.35 2.2Z"/>` });
T.plane({ part: keyPart, o: [-14, -10, slopeZ(10) + 0.01], u: [1, 0, 0], v: G.unit3([0, 1, 1.5 / 18]), svg: `<circle class="iso-line" data-tone="mid" cx="0" cy="0" r="2" fill="none"/>` });

// Servo MG90S deitado: caixa, orelhas, torre de engrenagens
const servoTop = [[SERVO_Z1, 26, -2], [SERVO_Z1, 26, 13]].map(([s, x, y]) => ({ at: [s, x, y], normal: [0, 0, 1], size: 0.45, tone: "lo" }));
const servoCase = prism("servo.caixa", SERVO, SERVO_Z0, SERVO_Z1, { steps: 2, bevel: 0.5, tone: "hi", crease: "lo", material: "gunmetal", details: { seams: [SERVO_Z0 + 2.2, SERVO_Z1 - 2.4], dots: servoTop } });
T.plane({ part: servoCase, o: [19, 5.5, SERVO_Z1 + 0.01], u: [0, 1, 0], v: [-1, 0, 0], svg: `<text class="iso-face-text" data-tone="lo" font-size="3.2" text-anchor="middle" transform="translate(0 1.1)">MG90S</text>` });
for (const [side, y0] of [["-", SERVO.y - 4.7], ["+", SERVO.y + SERVO.d]]) {
  const ear = { x: 22, y: y0, w: 2.5, d: 4.7, r: 0.4 };
  const yc = y0 + 2.35;
  prism(`servo.orelha${side}`, ear, SERVO_Z0, SERVO_Z1, { material: "gunmetal", details: { dots: [{ at: [ZS, 22, yc], normal: [-1, 0, 0], size: 0.45 }], rings: [{ at: [ZS, 22, yc], normal: [-1, 0, 0], r: 1.1, tone: "lo" }] } });
}
T.round({ name: "servo.torre", ...ON, F: MINUS_X(SERVO.x, 0, ZS), s0: 0, s1: 3.5, r: 5.6, tone: "mid", material: "gunmetal", details: { seams: [1.4] } });

// Braço: chifre do servo, viga, travessa (a peça a observar), garfos e roletes
const B = { group: braco, layer: live };
const HORN = [SERVO.x - 3.5, SERVO.x - 5.9];
T.round({ name: "braco.chifre", ...B, F: MINUS_X(HORN[0], 0, ZS), s0: 0, s1: HORN[0] - HORN[1], r: 6, tone: "hi", crease: "lo", details: { bolts: [{ s: HORN[0] - HORN[1], r: 0, count: 1, size: 0.55, tone: "mid" }, { s: HORN[0] - HORN[1], r: 4.2, count: 6, phase: 0.25, size: 0.35, tone: "lo" }] } });
const BAR = { x: -18, y: -17.5, w: 8, d: 35, r: 1 };
T.prism({ name: "braco.viga", ...B, F: MINUS_X(HORN[1], 0, ZS), polygon: [[-2.5, -2], [2.5, -2], [2.5, 2], [-2.5, 2]].map(([y, z]) => [z, y]), s0: 0, s1: HORN[1] - (BAR.x + BAR.w), tone: "mid", bevel: 0.3, material: "steel" });
const BAR_Z0 = ZS - 2;
T.prism({ name: "braco.travessa", ...B, plan: BAR, z: BAR_Z0, h: 4, steps: 3, bevel: 0.5, tone: "hi", lit: true, material: "steel", details: { dots: [-12, 12].map((y) => ({ at: [BAR_Z0 + 4, -14, y], normal: [0, 0, 1], size: 0.45 })) } });
const FORK_Z0 = M.lever.rollerZ - 1;
for (const side of [1, -1]) {
  const yc = side * M.lever.rollerY;
  for (const [tag, x0] of [["a", BAR.x], ["b", BAR.x + BAR.w - 1]]) {
    const outer = tag === "a" ? -1 : 1;
    prism(`braco.garfo${side > 0 ? "+" : "-"}${tag}`, { x: x0, y: yc - 1.8, w: 1, d: 3.6, r: 0.3 }, FORK_Z0, BAR_Z0, { ...B, group: braco, material: "steel", details: { dots: [{ at: [M.lever.rollerZ, outer > 0 ? x0 + 1 : x0, yc], normal: [outer, 0, 0], size: 0.42 }] } });
  }
  T.round({ name: `braco.rolete${side > 0 ? "+" : "-"}`, ...B, F: ALONG_X(BAR.x + 1, yc, M.lever.rollerZ), s0: 0, s1: BAR.w - 2, r: M.lever.rollerR, tone: "mid", material: "rubber", details: { seams: [0.8, BAR.w - 2.8] } });
}

// Caixa: fita dupla face, fundo, paredes (a frente abraça o servo)
prism("caixa.fita", k.insetPlan(BOX, 1.5), PLATE_Z1, TAPE_Z, { tone: "lo", steps: 4 });
prism("caixa.fundo", BOX, TAPE_Z, FLOOR_Z, { steps: 4, bevel: 0.4, tone: "mid" });
const X1 = BOX.x + BOX.w;
const Y0 = BOX.y;
const Y1 = BOX.y + BOX.d;
const wallOpts = { tone: "hi", crease: "lo", steps: 2 };
const sideMinus = prism("caixa.lado-", { x: BOX.x, y: Y0, w: BOX.w - WALL, d: WALL, r: 0.6 }, FLOOR_Z, TOP_Z, { ...wallOpts, details: { seams: [TOP_Z - 3] } });
const sidePlus = prism("caixa.lado+", { x: BOX.x, y: Y1 - WALL, w: BOX.w - WALL, d: WALL, r: 0.6 }, FLOOR_Z, TOP_Z, { ...wallOpts, details: { seams: [TOP_Z - 3] } });
// As paredes laterais longas fecham um anel com a frente e o fundo: cortá-las na traseira do servo quebra o ciclo de pintura.
for (const part of [sideMinus, sidePlus]) T.split(part, { n: [1, 0, 0], d: SERVO.x + SERVO.w });
prism("caixa.fundo-traseiro", { x: X1 - WALL, y: Y0, w: WALL, d: BOX.d, r: 0.6 }, FLOOR_Z, TOP_Z, { ...wallOpts, details: { seams: [TOP_Z - 3] } });
prism("caixa.frente-", { x: BOX.x, y: Y0 + WALL, w: WALL, d: SERVO.y - Y0 - WALL, r: 0.3 }, FLOOR_Z, TOP_Z, wallOpts);
prism("caixa.frente+", { x: BOX.x, y: SERVO.y + SERVO.d, w: WALL, d: Y1 - WALL - SERVO.y - SERVO.d, r: 0.3 }, FLOOR_Z, TOP_Z, wallOpts);
prism("caixa.frente-baixo", { x: BOX.x, y: SERVO.y, w: WALL, d: SERVO.d, r: 0.3 }, FLOOR_Z, SERVO_Z0, wallOpts);
// Acima do servo fica uma fresta aberta até a tampa: a caixa do servo é a própria frente ali.

// Suporte de pilhas: base, cabeceiras com contatos, duas AAA em série
const HOLDER_Z0 = FLOOR_Z;
const HOLDER_Z1 = HOLDER_Z0 + 1;
prism("pilhas.berco", HOLDER, HOLDER_Z0, HOLDER_Z1, { tone: "lo" });
const END_T = 1.2;
const CONTACT_T = 0.8;
for (const [tag, x0] of [["-", HOLDER.x], ["+", HOLDER.x + HOLDER.w - END_T]]) prism(`pilhas.cabeceira${tag}`, { x: x0, y: HOLDER.y, w: END_T, d: HOLDER.d, r: 0.4 }, HOLDER_Z1, SERVO_Z0, { tone: "mid" });
const CELL_Z = HOLDER_Z1 + CELL_R;
const CELL_X0 = HOLDER.x + END_T + CONTACT_T;
for (const [index, yc] of CELL_Y.entries()) {
  const forward = index === 0;
  for (const [tag, x0] of [["-", HOLDER.x + END_T], ["+", CELL_X0 + CELL_L]]) prism(`pilhas.contato${index}${tag}`, { x: x0, y: yc - 2.4, w: CONTACT_T, d: 4.8, r: 0.3 }, CELL_Z - 2.4, CELL_Z + 2.4, { material: "brass" });
  const body = forward ? [0, CELL_L - 0.8] : [0.8, CELL_L];
  const nub = forward ? [CELL_L - 0.8, CELL_L] : [0, 0.8];
  T.round({ name: `pilhas.aaa${index}`, ...ON, F: ALONG_X(CELL_X0, yc, CELL_Z), s0: body[0], s1: body[1], r: CELL_R, tone: "hi", crease: "lo", details: { seams: [body[0] + 4, body[1] - 4], rules: [{ points: [[body[0] + 8, 0, CELL_R], [body[0] + 16, 0, CELL_R]], tone: "lo", free: true }] } });
  T.round({ name: `pilhas.polo${index}`, ...ON, F: ALONG_X(CELL_X0, yc, CELL_Z), s0: nub[0], s1: nub[1], r: 1.9, tone: "mid", material: "steel" });
}

// Placa: espaçadores, placa-base, módulo nRF52840 com blindagem e antena, INA219 com shunt, boost com indutor e capacitor
for (const [x, y] of k.corners(PCB, 2.4)) T.round({ name: `placa.espacador.${x}.${y}`, ...ON, F: VERT(x, y), s0: FLOOR_Z, s1: PCB_Z0, r: 1.4, tone: "mid", material: "brass" });
const pcbScrews = k.corners(PCB, 2.4).map(([x, y]) => ({ at: [PCB_Z1, x, y], normal: [0, 0, 1], size: 0.5, tone: "mid" }));
prism("placa.base", PCB, PCB_Z0, PCB_Z1, { steps: 3, tone: "mid", material: "gunmetal", details: { dots: pcbScrews, rings: pcbScrews.map((d) => ({ at: d.at, normal: [0, 0, 1], r: 1.6, tone: "lo" })) } });
const XIAO = { x: 38.4, y: -19.5, w: 17.5, d: 21, r: 0.6 };
prism("placa.nrf", XIAO, PCB_Z1, PCB_Z1 + 1, { tone: "mid", material: "gunmetal", details: { dots: [0, 1, 2, 3, 4, 5].map((i) => ({ at: [PCB_Z1 + 1, XIAO.x + 0.9, XIAO.y + 3 + i * 3], normal: [0, 0, 1], size: 0.35, tone: "lo" })) } });
prism("placa.blindagem", { x: 41.5, y: -16.5, w: 11.5, d: 12, r: 0.5 }, PCB_Z1 + 1, PCB_Z1 + 2.8, { bevel: 0.35, tone: "hi", material: "chrome" });
prism("placa.antena", { x: 51, y: -3.2, w: 3, d: 3.6, r: 0.3 }, PCB_Z1 + 1, PCB_Z1 + 1.8, { material: "gunmetal" });
prism("placa.ina219", { x: 39.5, y: 5, w: 3, d: 3, r: 0.2 }, PCB_Z1, PCB_Z1 + 1, { material: "gunmetal" });
prism("placa.shunt", { x: 44.5, y: 4.5, w: 6.3, d: 3.2, r: 0.2 }, PCB_Z1, PCB_Z1 + 0.7, { tone: "hi", material: "gunmetal" });
prism("placa.boost", { x: 39.5, y: 13, w: 2.2, d: 3, r: 0.2 }, PCB_Z1, PCB_Z1 + 1, { material: "gunmetal" });
T.round({ name: "placa.indutor", ...ON, F: VERT(45, 14.5), s0: PCB_Z1, s1: PCB_Z1 + 3, r: 2.6, tone: "mid", material: "gunmetal" });
T.round({ name: "placa.capacitor", ...ON, F: VERT(51.5, 15), s0: PCB_Z1, s1: PCB_Z1 + 6.5, r: 2.6, tone: "hi", crease: "lo", material: "steel", details: { seams: [PCB_Z1 + 1.2] } });
prism("placa.conector", { x: 35.6, y: 2, w: 2.6, d: 7.8, r: 0.3 }, PCB_Z1, PCB_Z1 + 2.6, { material: "gunmetal", details: { dots: [0, 1, 2].map((i) => ({ at: [PCB_Z1 + 2.6, 36.9, 3.4 + 2.54 * i], normal: [0, 0, 1], size: 0.42, tone: "mid" })) } });

// Tampa: desliza para cima e mostra o miolo
const lidScrews = k.corners(BOX, 3).map(([x, y]) => ({ at: [TOP_Z + LID_H, x, y], normal: [0, 0, 1], size: 0.5, tone: "mid" }));
const lid = T.prism({ name: "tampa.tampa", group: tampa, layer: live, plan: BOX, z: TOP_Z, h: LID_H, steps: 4, bevel: 0.8, tone: "hi", crease: "lo", details: { seams: [TOP_Z + 0.9], dots: lidScrews, rings: lidScrews.map((d) => ({ at: d.at, normal: [0, 0, 1], r: 1.5, tone: "lo" })) } });
T.round({ name: "tampa.led", group: tampa, layer: live, F: VERT(50, 18), s0: TOP_Z + LID_H, s1: TOP_Z + LID_H + 0.6, r: 1.6, tone: "mid", material: "chrome" });
T.plane({ part: lid, o: [33, 2, TOP_Z + LID_H + 0.01], u: [0, 1, 0], v: [-1, 0, 0], svg: `<text class="iso-face-text" data-tone="lo" font-size="4" text-anchor="middle" transform="translate(0 1.4)">CLICADOR</text><path class="iso-line" data-tone="faint" d="M-15 -3.6L15 -3.6L15 4.2L-15 4.2Z"/>` });

// ---------- estados alcançáveis ----------
export const follow = (values) => values;
const sims = [[1, M.key.tilt], [1, -M.key.tilt], [-1, -M.key.tilt], [-1, M.key.tilt]].map(([side, t0]) => simulatePress(side, t0));
export const poses = () => {
  const out = [];
  for (let deg = 0; deg < 360; deg += 1) out.push({ mesa: deg, braco: 0, tecla: deg % 2 ? M.key.tilt : -M.key.tilt, tampa: deg % 90 < 45 ? 0 : LID_TRAVEL * ((deg % 45) / 45) });
  for (let deg = 0; deg < 360; deg += 30) for (const sim of sims) for (let i = 0; i < sim.frames.length; i += 4) out.push({ mesa: deg + i * 0.01, braco: sim.frames[i].a, tecla: sim.frames[i].tilt, tampa: 0 });
  return out;
};

stand();
const verify = argv.includes("--verify");
const out = T.build({ statics: R.items, poses, verify });
A.settle(R, P);
const layerOf = (name) => R.items.filter((item) => item.layer === name).sort((a, b) => a.key - b.key).map((item) => item.svg);
const BACK = [`<path class="iso-halo" d="${k.haloOf(k.insetPlan(BASE, 6), Z_BASE - BASE_H - FOOT_H, BASE_H, P)}"/>`, ...layerOf("back")];
if (argv.includes("--audit")) {
  A.auditOrExit(R, P);
  TA.orbitOrExit(T, R, P, {
    sweep: { at: (x) => follow({ mesa: x, braco: 0, tecla: M.key.tilt, tampa: 0 }), from: 0, to: 360, frame: 0.3 },
    clips: sims.map((sim, n) => ({ name: `aperto${n}`, at: (t) => { const f = sim.frames[Math.min(sim.frames.length - 1, Math.round(t / 0.001))]; return { mesa: 30 + 20 * t, braco: f.a, tecla: f.tilt, tampa: 0 }; }, from: 0, to: sim.duration, frame: 1 / 240 })).concat([{ name: "tampa", at: (t) => ({ mesa: 60 + 10 * t, braco: 0, tecla: M.key.tilt, tampa: LID_TRAVEL * Math.min(1, t) }), from: 0, to: 1, frame: 1 / 60 }]),
    quick: argv.includes("--quick"),
    only: argv.find((a) => a.startsWith("--only="))?.slice(7).split(",") ?? null,
    log: argv.includes("--verbose") ? (text) => console.log(`  … ${text}`) : null,
  });
}

// ---------- página ----------
const perPress = pressCharge(sims[0].frames);
const DATA = { turn: out.data, lidTravel: LID_TRAVEL, perPress, faceZ: PLATTER_H };
const LABEL = "Um clicador a pilha colado num espelho de parede, sobre um prato giratório: uma caixa com duas pilhas AAA, uma placa Bluetooth e um micro servo cujo braço desce um rolete sobre uma das metades da tecla.";
const backSvg = k.figureSvg({ width: WIDTH, height: HEIGHT, label: LABEL, body: BACK });
const frontSvg = `<svg xmlns="http://www.w3.org/2000/svg" class="iso-svg iso-layer" viewBox="0 0 ${WIDTH} ${HEIGHT}" aria-hidden="true">${layerOf("front").join("")}</svg>`;
const stage = `<div class="ck-stage iso-stage iso-turn" tabindex="0" role="slider" aria-label="Clicador: arraste para girar; L liga, D desliga, A abre a tampa, S muda a velocidade, + e − mudam os apertos por dia" aria-valuemin="0" aria-valuemax="359" aria-valuenow="0">${backSvg}${out.layerSvg("clicador", { width: WIDTH, height: HEIGHT })}${frontSvg}</div>`;
const MODEL = readFileSync(join(HERE, "model.mjs"), "utf8").replace(/^export /gm, "");
const LIVE = MODEL + "\n" + readFileSync(join(HERE, "live.js"), "utf8").replace("__DATA__", JSON.stringify(DATA));
const CSS = out.css + "\n" + readFileSync(join(HERE, "clicador.css"), "utf8");
const days = lifeDays(10, perPress);
const body = k.plateHtml({
  fig: "Fig 1",
  title: "Clicador a pilha",
  hint: "Arraste para girar",
  readout: `dormindo · ${M.sleepUa} µA`,
  keys: [
    { mark: "lit", label: "A travessa do braço: o servo a inclina e um dos roletes empurra a metade da tecla" },
    { mark: "raised", label: "Duas AAA NiMH, placa nRF52840 (Bluetooth), INA219 e boost de 5 V que só liga no aperto" },
  ],
  caption: `O Claude manda “liga” pela Central, a central Bluetooth na tomada repassa e o clicador acorda. O boost liga o servo, a travessa inclina e o rolete de cima empurra a tecla até ela virar (${Math.round(sims[0].pushMa)} mA); depois o rolete bate no batente, a corrente sobe para ${M.servo.stallMa} mA, o firmware solta e volta. O INA219 vê as duas fases e confirma o aperto. Cada aperto dura ${sims[0].duration.toFixed(2).replace(".", ",")} s e gasta ${perPress.toFixed(2).replace(".", ",")} mAh; dormindo, a ${M.sleepUa} µA, duas AAA de ${M.cells.mAh} mAh duram cerca de ${Math.round(days / 30)} meses com 10 apertos por dia.`,
  body: `<style>${CSS}</style>${stage}<div class="ck-buttons" role="group" aria-label="Comandos do clicador"><button type="button" data-key="l">Liga</button><button type="button" data-key="d">Desliga</button><button type="button" data-key="a">Tampa</button><button type="button" data-key="s">Velocidade</button><button type="button" data-key="-">− apertos</button><button type="button" data-key="+">+ apertos</button></div>`,
});
const page = k.pageHtml({ title: "Clicador a pilha", theme, body, script: turnScript() + (verify ? `window.__isoVerify = ${JSON.stringify(out.verify)};\n` : "") + LIVE, width: 720 });
const name = `clicador${verify ? "-verify" : ""}${theme === "light" ? "-light" : ""}.html`;
writeFileSync(join(HERE, name), page);
console.log(`wrote ${name} · ${(page.length / 1024).toFixed(0)} KB · ${out.report.parts} parts · ${out.report.layers.map((l) => `${l.name}: ${l.planar} planes, ${l.framed} framed, ${l.dynamic} dynamic`).join(" · ")} · build ${out.report.seconds.toFixed(1)} s`);
