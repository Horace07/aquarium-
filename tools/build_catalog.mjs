// Generates aquarium/web/catalog/*.svg and index.json from the drawings below.
//   node tools/build_catalog.mjs
// Contributors can also add a hand-made SVG: follow docs/SPEC.md section 5 and add its entry to index.json.
// Each furniture is drawn with absolute room coordinates (gx, gy, z) and re-anchored on its own origin
// (back-left corner of its footprint), so the page can place it anywhere.
import { mkdirSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const OUT = join(dirname(fileURLToPath(import.meta.url)), "..", "aquarium", "web", "catalog");
const TW = 64, TH = 32, r2 = v => Math.round(v * 100) / 100;

/* ---------- tiny DOM: just enough to build and serialize an SVG tree ---------- */
const node = (tag, attrs = {}) => ({ tag, attrs, children: [], text: null });
let ORIGIN = [0, 0];
const P = (gx, gy, z = 0) => { const x = gx - ORIGIN[0], y = gy - ORIGIN[1]; return [r2((x - y) * TW / 2), r2((x + y) * TH / 2 - z)]; };
const pts = a => a.map(p => p.join(",")).join(" ");
function E(tag, attrs, parent) { const n = node(tag, Object.fromEntries(Object.entries(attrs).map(([k, v]) => [k, typeof v === "number" ? r2(v) : v]))); parent.children.push(n); return n; }
const poly = (points, fill, parent, extra = {}) => E("polygon", { points: pts(points), fill, ...extra }, parent);
const ligne = (a, b, stroke, w, parent, extra = {}) => E("line", { x1: a[0], y1: a[1], x2: b[0], y2: b[1], stroke, "stroke-width": w, "stroke-linecap": "round", ...extra }, parent);
const rect = (x1, y1, x2, y2) => [P(x1, y1), P(x2, y1), P(x2, y2), P(x1, y2)];
function teinte(hex, f) { const n = parseInt(hex.slice(1), 16), c = [n >> 16, (n >> 8) & 255, n & 255].map(v => Math.round(f > 0 ? v + (255 - v) * f : v * (1 + f))); return "#" + c.map(v => v.toString(16).padStart(2, "0")).join(""); }
// tint = true: faces carry data-tint so the page can recolor the piece (sources take the station's color)
function boite(g, gx, gy, w, d, h, coul, z0 = 0, tint = false) {
  const t = f => (tint ? { "data-tint": f } : {});
  poly([P(gx, gy + d, z0), P(gx + w, gy + d, z0), P(gx + w, gy + d, z0 + h), P(gx, gy + d, z0 + h)], teinte(coul, -0.15), g, t(-0.15));
  poly([P(gx + w, gy, z0), P(gx + w, gy + d, z0), P(gx + w, gy + d, z0 + h), P(gx + w, gy, z0 + h)], teinte(coul, -0.35), g, t(-0.35));
  poly([P(gx, gy, z0 + h), P(gx + w, gy, z0 + h), P(gx + w, gy + d, z0 + h), P(gx, gy + d, z0 + h)], teinte(coul, 0.12), g, t(0.12));
}
const faceAvant = (gx, gy, w, d, z) => P(gx + w / 2, gy + d, z);
const anim = (parent, cls) => E("g", { class: cls }, parent);

function serialize(n, ind = "") {
  const a = Object.entries(n.attrs).map(([k, v]) => ` ${k}="${String(v).replace(/&/g, "&amp;").replace(/"/g, "&quot;").replace(/</g, "&lt;")}"`).join("");
  if (!n.children.length && n.text == null) return `${ind}<${n.tag}${a}/>`;
  if (!n.children.length) return `${ind}<${n.tag}${a}>${n.text.replace(/&/g, "&amp;").replace(/</g, "&lt;")}</${n.tag}>`;
  return `${ind}<${n.tag}${a}>\n${n.children.map(c => serialize(c, ind + "  ")).join("\n")}\n${ind}</${n.tag}>`;
}

/* ---------- the catalog ----------
   origin: footprint corner in the room where the drawing was made; w, d: footprint (cells); h: max height (px)
   family: source | workshop | fixed | decor   label: where the station name is painted (local coords)
   mode: avant (front face), va (front face, vertical), dessus (top)   badge: pipeline number position */
const C = [];
const add = def => C.push(def);

add({ id: "mailbox", family: "fixed", name: "Mailbox", tags: ["inbox", "request", "ticket", "mail"], origin: [0.5, 5.9], w: 0.95, d: 0.55, h: 70,
  sound: "inbox", ids: ["drapeau", "lettre"], label: { mode: "avant", at: [1.0, 6.36, 34], len: 26, fs: 7 }, badge: [0.75, 6.18, 58],
  draw: g => {
    boite(g, 0.92, 6.12, 0.12, 0.12, 30, "#8a5f38");
    const X0 = 0.55, X1 = 1.4, Y0 = 6.0, Y1 = 6.36, Z = 30, H = 10, R = (Y1 - Y0) / 2, YC = (Y0 + Y1) / 2;
    const arc = gx => Array.from({ length: 11 }, (_, k) => { const a = Math.PI * k / 10; return P(gx, YC + R * Math.cos(a), Z + H + R * 36 * Math.sin(a)); });
    poly([...arc(X1), ...arc(X0).reverse()], "#5b6b7d", g);
    poly([P(X0, Y1, Z), P(X1, Y1, Z), P(X1, Y1, Z + H), P(X0, Y1, Z + H)], "#3a4a5c", g);
    poly([P(X1, Y0, Z), P(X1, Y1, Z), ...arc(X1)], "#2b3744", g);
    const poignee = P(X1, YC, Z + H + 2); E("rect", { x: poignee[0] - 1, y: poignee[1] - 3, width: 3, height: 6, rx: 1, fill: "#c9cdd3" }, g);
    const [x, y] = P(X1, YC, Z + H + R * 36);
    const f = P(X0 + 0.15, Y1, Z + H + 1); E("rect", { id: "drapeau", x: f[0], y: f[1] - 2, width: 13, height: 3.5, rx: 1, fill: "#e24b4a", style: `transform-origin:${f[0]}px ${f[1]}px` }, g);
    const l = E("g", { id: "lettre" }, g);
    E("rect", { x: x - 9, y: y - 14, width: 18, height: 12, rx: 1.5, fill: "#f3ead8" }, l);
    E("polyline", { points: `${r2(x - 9)},${r2(y - 14)} ${r2(x)},${r2(y - 7)} ${r2(x + 9)},${r2(y - 14)}`, fill: "none", stroke: "#b9a27a", "stroke-width": 1.2 }, l); } });

add({ id: "archive_boxes", family: "fixed", name: "Archive boxes", tags: ["archive", "history", "past work", "web", "search"], origin: [0.4, 0.4], w: 1.8, d: 1.2, h: 60,
  sound: "archive", label: { mode: "avant", at: [1.3, 1.6, 13], len: 58 }, badge: [0.58, 1.55, 33],
  draw: g => { boite(g, 0.4, 0.4, 1.8, 1.2, 26, "#c49a5f"); boite(anim(g, "a-bounce"), 0.55, 0.55, 0.8, 0.8, 24, "#b58a50", 26); boite(g, 1.4, 0.5, 0.7, 0.7, 22, "#d2ab70", 26); } });

add({ id: "cabinet", family: "source", name: "Filing cabinet", tags: ["database", "sql", "warehouse", "files", "storage"], origin: [2.85, 0.4], w: 0.85, d: 0.9, h: 100,
  sound: "drawer", tint: "#3d7a68", label: { mode: "va", at: [3.02, 1.3, 48], len: 84, fs: 10 },
  draw: g => {
    const coul = "#3d7a68";
    boite(g, 2.85, 0.4, 0.85, 0.9, 96, coul, 0, true);
    [70, 46, 22].forEach((z, k) => { const t = k === 1 ? anim(g, "a-slide") : g;
      poly([P(3.2, 1.3, z), P(3.62, 1.3, z), P(3.62, 1.3, z + 18), P(3.2, 1.3, z + 18)], teinte(coul, -0.35), t, { "data-tint": -0.35 });
      const h = P(3.41, 1.3, z + 9); E("rect", { x: h[0] - 4, y: h[1] - 1.5, width: 8, height: 3, rx: 1.5, fill: "#d9d4ca" }, t); });
    [0, 1, 2].forEach(k => { const c = P(3.26 + k * 0.15, 1.3, 88); E("circle", { class: "a-blink", cx: c[0], cy: c[1], r: 2.2, fill: "#2c2a27", style: `animation-delay:${k * .12}s` }, g); }); } });

add({ id: "screen_code", family: "workshop", name: "Code screen", tags: ["code", "sql", "script", "dev", "query"], origin: [9.2, 0.6], w: 1.8, d: 1.0, h: 80,
  sound: "code", label: { mode: "avant", at: [10.1, 1.6, 16], len: 56 }, badge: [9.38, 1.55, 41],
  draw: g => {
    boite(g, 9.2, 0.6, 1.8, 1.0, 34, "#9a6b41"); boite(g, 9.5, 0.7, 1.1, 0.12, 46, "#20252b", 38);
    for (let k = 0; k < 3; k++) poly([P(9.62, 0.82, 74 - k * 10), P(9.62 + 0.55 + (k % 2) * 0.25, 0.82, 74 - k * 10), P(9.62 + 0.55 + (k % 2) * 0.25, 0.82, 71 - k * 10), P(9.62, 0.82, 71 - k * 10)], "#7fd9b8", anim(g, "a-type"));
    const c = P(10.35, 0.82, 52); E("rect", { class: "a-blink", x: c[0], y: c[1] - 3, width: 5, height: 3, fill: "#2c2a27" }, g);
    boite(g, 10.6, 0.75, 0.3, 0.4, 10, "#f3ead8", 34); } });

add({ id: "workbench_gears", family: "workshop", name: "Gear workbench", tags: ["build", "etl", "pipeline", "ci", "tooling", "automation"], origin: [11.6, 0.6], w: 2.0, d: 1.0, h: 70,
  sound: "gears", label: { mode: "avant", at: [12.6, 1.6, 17], len: 62 }, badge: [11.78, 1.55, 43],
  draw: g => {
    boite(g, 11.6, 0.6, 2, 1.0, 36, "#a0522d");
    const [x, y] = P(12.6, 1.1, 36), e = anim(g, "a-spin");
    E("circle", { cx: x, cy: y - 10, r: 11, fill: "none", stroke: "#d9dde3", "stroke-width": 5, "stroke-dasharray": "4 3" }, e);
    E("circle", { cx: x, cy: y - 10, r: 3.5, fill: "#d9dde3" }, e);
    [0, .17, .34].forEach(d => E("circle", { class: "a-spark", cx: x + 13, cy: y - 13, r: 2, fill: "#f2c45a", style: `animation-delay:${d}s` }, g));
    boite(g, 11.8, 0.7, 0.4, 0.3, 10, "#d85a30", 36); } });

add({ id: "screen_chart", family: "workshop", name: "Chart screen", tags: ["report", "dashboard", "bi", "analytics", "kpi"], origin: [14.2, 0.6], w: 1.6, d: 1.0, h: 90,
  sound: "chart", label: { mode: "avant", at: [15.0, 1.6, 16], len: 42 }, badge: [14.38, 1.55, 41],
  draw: g => {
    boite(g, 14.2, 0.6, 1.6, 1.0, 34, "#9a6b41"); boite(g, 14.45, 0.7, 1.1, 0.12, 50, "#2b2f36", 38);
    [[14.6, 14], [14.85, 26], [15.1, 20], [15.35, 34]].forEach(([gx, h], i) =>
      poly([P(gx, 0.82, 46), P(gx + 0.15, 0.82, 46), P(gx + 0.15, 0.82, 46 + h), P(gx, 0.82, 46 + h)], "#f2c45a", E("g", { class: "a-grow", style: `animation-delay:${i * .15}s` }, g))); } });

add({ id: "scale", family: "fixed", name: "Check scale", tags: ["check", "test", "quality", "non-regression"], origin: [14.0, 6.6], w: 1.6, d: 1.0, h: 80,
  sound: "check", ids: ["fleau", "poids-avant", "poids-apres", "verdict-balance"], label: { mode: "avant", at: [14.8, 7.6, 14], len: 50 }, badge: [14.18, 7.55, 37],
  draw: g => {
    boite(g, 14.0, 6.6, 1.6, 1.0, 30, "#7a5536");
    const base = P(14.8, 7.1, 30), piv = [base[0], r2(base[1] - 44)];
    E("rect", { x: base[0] - 12, y: base[1] - 5, width: 24, height: 6, rx: 2, fill: "#b9a27a" }, g); ligne(base, piv, "#d9c79f", 4, g);
    const fl = E("g", { id: "fleau", style: `transform-origin:${piv[0]}px ${piv[1]}px` }, g);
    ligne([piv[0] - 40, piv[1]], [piv[0] + 40, piv[1]], "#d9c79f", 4, fl);
    [-40, 40].forEach((dx, i) => { ligne([piv[0] + dx, piv[1]], [piv[0] + dx, piv[1] + 18], "#d9c79f", 1.5, fl);
      E("ellipse", { cx: piv[0] + dx, cy: piv[1] + 19, rx: 15, ry: 4.5, fill: "#cdb88c" }, fl);
      E("rect", { class: "poids", id: i ? "poids-apres" : "poids-avant", x: piv[0] + dx - 7, y: piv[1] + 6, width: 14, height: 12, rx: 2, fill: i ? "#5dcaa5" : "#ef9f27" }, fl); });
    E("circle", { cx: piv[0], cy: piv[1], r: 4, fill: "#ef9f27" }, g);
    E("text", { id: "verdict-balance", x: piv[0] + 58, y: piv[1] + 4, "font-size": 20, "text-anchor": "middle", "font-weight": 700, fill: "#5dcaa5", opacity: 0 }, g); } });

add({ id: "writing_desk", family: "fixed", name: "Writing desk", tags: ["docs", "writing", "notes", "report", "email"], origin: [11.4, 6.6], w: 1.8, d: 1.0, h: 60,
  sound: "docs", label: { mode: "avant", at: [12.3, 7.6, 16], len: 56 }, badge: [11.58, 7.55, 41],
  draw: g => {
    boite(g, 11.4, 6.6, 1.8, 1.0, 34, "#9a6b41"); boite(g, 11.6, 6.75, 0.65, 0.5, 12, "#2b2f36", 34);
    poly([P(11.7, 6.85, 60), P(12.05, 6.85, 60), P(12.05, 6.85, 47), P(11.7, 6.85, 47)], "#f3ead8", anim(g, "a-tap"));
    for (let k = 0; k < 3; k++) poly([P(12.5, 6.75, 35 + k * 2), P(12.95, 6.75, 35 + k * 2), P(12.95, 7.25, 35 + k * 2), P(12.5, 7.25, 35 + k * 2)], k === 2 ? "#f3ead8" : "#d9cfbd", g); } });

add({ id: "delivery_cabinet", family: "fixed", name: "Delivery cabinet", tags: ["git", "delivery", "release", "deploy", "export"], origin: [9.4, 6.7], w: 0.7, d: 0.7, h: 80,
  sound: "ship", label: { mode: "va", at: [9.75, 7.4, 28], len: 46 }, badge: [9.75, 7.05, 80],
  draw: g => {
    boite(g, 9.4, 6.7, 0.7, 0.7, 72, "#c0563a");
    const [x, y] = faceAvant(9.4, 6.7, 0.7, 0.7, 60); E("rect", { x: x - 7, y: y - 2, width: 14, height: 4, rx: 2, fill: "#3a1c12" }, g);
    E("circle", { class: "a-blink", cx: x, cy: y - 7, r: 2.5, fill: "#3a1c12" }, g); } });

add({ id: "plan_table", family: "fixed", name: "Plan table", tags: ["plan", "thinking", "meeting"], origin: [5.9, 6.5], w: 2.0, d: 2.0, h: 40,
  sound: "plan", label: { mode: "dessus", at: [6.9, 7.5, 21], len: 34 },
  draw: g => {
    poly(rect(5.9, 6.5, 7.9, 8.5), "#6e4f30", g);
    poly(rect(6.05, 6.65, 7.75, 8.35), "none", g, { class: "a-march", stroke: "#b98a4a", "stroke-dasharray": "6 5", "stroke-width": 2 });
    const [x, y] = P(6.9, 7.5); E("rect", { x: x - 3, y: y - 18, width: 6, height: 18, fill: "#5a3e24" }, g);
    E("ellipse", { cx: x, cy: y - 20, rx: 30, ry: 15, fill: "#b07b45" }, g);
    E("rect", { x: x - 12, y: y - 26, width: 16, height: 10, rx: 1, fill: "#f3ead8", transform: `rotate(-12 ${x} ${y})` }, g); } });

add({ id: "coffee_machine", family: "fixed", name: "Coffee machine", tags: ["coffee", "break", "wait"], origin: [4.4, 6.6], w: 0.7, d: 0.7, h: 70,
  sound: "coffee", label: { mode: "avant", at: [4.75, 7.3, 13], len: 22, fs: 9 },
  draw: g => {
    boite(g, 4.4, 6.6, 0.7, 0.7, 26, "#9a6b41"); boite(g, 4.5, 6.7, 0.5, 0.45, 30, "#2b2f36", 26);
    const [x, y] = P(4.75, 7.15, 40); E("circle", { cx: x - 4, cy: y, r: 2.5, fill: "#e24b4a" }, g); E("circle", { cx: x + 4, cy: y, r: 2.5, fill: "#5dcaa5" }, g);
    const [vx, vy] = P(4.75, 6.9, 58), v = E("g", {}, g);
    E("path", { class: "a-steam", d: `M${vx - 3},${vy} q4,-6 0,-12`, stroke: "#d9d4ca", "stroke-width": 2, fill: "none" }, v);
    E("path", { class: "a-steam", d: `M${vx + 4},${vy} q4,-6 0,-12`, stroke: "#d9d4ca", "stroke-width": 2, fill: "none", style: "animation-delay:.5s" }, v); } });

add({ id: "agent_desk", family: "fixed", name: "Agent desk", tags: ["desk", "rest", "idle"], origin: [2.2, 8.4], w: 1.6, d: 0.9, h: 70,
  sound: "desk", label: { mode: "avant", at: [3.0, 9.3, 16], len: 50 },
  draw: g => {
    boite(g, 2.2, 8.4, 1.6, 0.9, 34, "#9a6b41"); boite(g, 2.6, 8.5, 0.8, 0.1, 30, "#3a3f47", 36);
    const [x, y] = P(2.4, 8.6, 34);
    E("polygon", { class: "a-glow", points: `${r2(x - 6)},${r2(y - 20)} ${r2(x + 6)},${r2(y - 20)} ${r2(x + 30)},${r2(y + 6)} ${r2(x - 22)},${r2(y + 10)}`, fill: "#f6d98a" }, g);
    ligne([x, y], [x, y - 22], "#5dcaa5", 2, g);
    E("polygon", { points: `${r2(x - 7)},${r2(y - 20)} ${r2(x + 7)},${r2(y - 20)} ${r2(x + 4)},${r2(y - 29)} ${r2(x - 4)},${r2(y - 29)}`, fill: "#5dcaa5" }, g); } });

add({ id: "plant", family: "decor", name: "Plant", tags: ["decor"], origin: [0, 0], w: 0.5, d: 0.5, h: 70,
  draw: g => {
    boite(g, 0, 0, 0.5, 0.5, 20, "#c8613a");
    const [x, y] = P(0.25, 0.25, 20);
    E("ellipse", { cx: x, cy: y, rx: 9, ry: 4, fill: "#5a3b24" }, g);
    E("path", { d: `M${x - 4},${y} L${x - 2.5},${y - 16} L${x - 9},${y - 24} L${x - 6},${y - 25} L${x},${y - 19} L${x + 6},${y - 25} L${x + 9},${y - 24} L${x + 2.5},${y - 16} L${x + 4},${y} Z`, fill: "#b5d38a" }, g);
    [[-9, -27, 7], [9, -27, 7], [0, -26, 7], [-5, -34, 7], [5, -34, 7], [0, -39, 6]].forEach(([dx, dy, r]) => E("circle", { cx: x + dx, cy: y + dy, r, fill: "#3f7a2e" }, g));
    [[-10, -29], [-6, -36], [-1, -41], [4, -36], [8, -29], [-2, -28], [3, -32]].forEach(([dx, dy]) => E("circle", { cx: x + dx, cy: y + dy, r: 2.2, fill: "#5f9a3e" }, g)); } });

/* ---------- v0.2: furniture for other trades (drawn at origin 0,0) ---------- */
const BOIS = "#9a6b41";
add({ id: "server_rack", family: "source", name: "Server rack", tags: ["server", "infra", "cloud", "database", "kubernetes", "hosting"], origin: [0, 0], w: 0.85, d: 0.9, h: 115,
  sound: "drawer", tint: "#3a3f47", label: { mode: "avant", at: [0.42, 0.9, 101], len: 50, fs: 8 },
  draw: g => {
    boite(g, 0, 0, 0.85, 0.9, 110, "#3a3f47", 0, true);
    for (let k = 0; k < 5; k++) { const z = 12 + k * 16;
      poly([P(0.08, 0.9, z), P(0.77, 0.9, z), P(0.77, 0.9, z + 10), P(0.08, 0.9, z + 10)], "#1c1f24", g);
      const c = P(0.68, 0.9, z + 5); E("circle", { class: "a-blink", cx: c[0], cy: c[1], r: 1.8, fill: "#2c2a27", style: `animation-delay:${k * .1}s` }, g); } } });

add({ id: "card_file", family: "source", name: "Card file", tags: ["crm", "contacts", "customers", "leads", "prospects", "records"], origin: [0, 0], w: 0.85, d: 0.9, h: 75,
  sound: "drawer", tint: "#8a5a44", label: { mode: "avant", at: [0.42, 0.9, 51], len: 44, fs: 7.5 },
  draw: g => {
    const coul = "#8a5a44";
    boite(g, 0, 0, 0.85, 0.9, 56, coul, 0, true);
    [[8, false], [28, true]].forEach(([z, ouvert]) => { const t = ouvert ? anim(g, "a-slide") : g;
      poly([P(0.1, 0.9, z), P(0.75, 0.9, z), P(0.75, 0.9, z + 16), P(0.1, 0.9, z + 16)], teinte(coul, -0.3), t, { "data-tint": -0.3 });
      const h = P(0.42, 0.9, z + 8); E("rect", { x: h[0] - 5, y: h[1] - 1.5, width: 10, height: 3, rx: 1.5, fill: "#d9d4ca" }, t); });
    for (let k = 0; k < 4; k++) { const gx = 0.18 + k * 0.16;
      poly([P(gx, 0.3, 56), P(gx, 0.65, 56), P(gx, 0.65, 70 - (k % 2) * 4), P(gx, 0.3, 70 - (k % 2) * 4)], k === 2 ? "#f2c45a" : "#f3ead8", g); } } });

add({ id: "mail_tray", family: "source", name: "Mail trays", tags: ["email", "mail", "inbox", "messages", "newsletter"], origin: [0, 0], w: 0.85, d: 0.9, h: 85,
  sound: "inbox", tint: "#3f5f8a", label: { mode: "avant", at: [0.42, 0.9, 15], len: 50 },
  draw: g => {
    boite(g, 0, 0, 0.85, 0.9, 30, BOIS);
    for (let k = 0; k < 3; k++) { const z = 30 + k * 10;
      boite(g, 0.12, 0.15, 0.62, 0.62, 4, "#3f5f8a", z, true);
      poly([P(0.18, 0.2, z + 4.5), P(0.66, 0.2, z + 4.5), P(0.66, 0.68, z + 4.5), P(0.18, 0.68, z + 4.5)], "#f3ead8", g); }
    const e = anim(g, "a-bounce"), [x, y] = P(0.42, 0.45, 72);
    E("rect", { x: x - 10, y: y - 7, width: 20, height: 13, rx: 1.5, fill: "#f3ead8" }, e);
    E("polyline", { points: `${r2(x - 10)},${r2(y - 7)} ${r2(x)},${r2(y)} ${r2(x + 10)},${r2(y - 7)}`, fill: "none", stroke: "#b9a27a", "stroke-width": 1.2 }, e); } });

add({ id: "cloud_api", family: "source", name: "API cloud", tags: ["api", "saas", "web service", "rest", "graphql", "integration"], origin: [0, 0], w: 0.85, d: 0.9, h: 100,
  sound: "chart", tint: "#4f7a3f", label: { mode: "avant", at: [0.42, 0.8, 20], len: 36 },
  draw: g => {
    boite(g, 0.1, 0.1, 0.65, 0.7, 40, "#4f7a3f", 0, true);
    [52, 62, 72].forEach((z, k) => { const c = P(0.42, 0.45, z); E("circle", { class: "a-blink", cx: c[0], cy: c[1], r: 2, fill: "#2c2a27", style: `animation-delay:${k * .15}s` }, g); });
    const n = anim(g, "a-bounce"), [x, y] = P(0.42, 0.45, 88);
    [[-12, 3, 9], [12, 3, 9], [0, -2, 12], [-5, 4, 9], [6, 4, 9]].forEach(([dx, dy, r]) => E("circle", { cx: x + dx, cy: y + dy, r, fill: "#e8eef5" }, n));
    E("rect", { x: x - 20, y: y + 3, width: 40, height: 9, rx: 4.5, fill: "#e8eef5" }, n); } });

add({ id: "safe", family: "source", name: "Safe", tags: ["vault", "finance", "accounting", "billing", "payments", "legal"], origin: [0, 0], w: 0.85, d: 0.9, h: 75,
  sound: "drawer", tint: "#5a6a8a", label: { mode: "avant", at: [0.45, 0.85, 56], len: 40, fs: 8 },
  draw: g => {
    boite(g, 0.05, 0.05, 0.8, 0.8, 64, "#5a6a8a", 0, true);
    const c = P(0.45, 0.85, 34);
    E("circle", { cx: c[0], cy: c[1], r: 9, fill: "#d9d4ca" }, g);
    const d = anim(g, "a-spin");
    E("circle", { cx: c[0], cy: c[1], r: 6, fill: "#8a8f96", stroke: "#3a3f47", "stroke-width": 1.5, "stroke-dasharray": "2 2" }, d);
    ligne([c[0], c[1]], [c[0], c[1] - 6], "#3a3f47", 1.5, d);
    const h = P(0.72, 0.85, 34); ligne([h[0], h[1] - 6], [h[0], h[1] + 6], "#d9d4ca", 2.5, g); } });

add({ id: "phone_desk", family: "workshop", name: "Phone desk", tags: ["calls", "phone", "sales", "prospecting", "support", "customer service"], origin: [0, 0], w: 1.8, d: 1.0, h: 80,
  sound: "inbox", label: { mode: "avant", at: [0.9, 1.0, 16], len: 56 }, badge: [0.18, 0.95, 41],
  draw: g => {
    boite(g, 0, 0, 1.8, 1.0, 34, BOIS);
    boite(g, 0.3, 0.3, 0.45, 0.35, 10, "#2b2f36", 34);
    const c = P(0.52, 0.47, 45); E("circle", { cx: c[0], cy: c[1], r: 5, fill: "#3a3f47", stroke: "#8a8f96", "stroke-width": 1, "stroke-dasharray": "1.5 1.5" }, g);
    boite(anim(g, "a-tap"), 0.26, 0.33, 0.53, 0.12, 6, "#e24b4a", 46);
    [0, .2, .4].forEach(d => { const s = P(0.85, 0.35, 66); E("circle", { class: "a-spark", cx: s[0], cy: s[1], r: 1.8, fill: "#f2c45a", style: `animation-delay:${d}s` }, g); });
    boite(g, 1.0, 0.55, 0.35, 0.3, 2, "#f3ead8", 34);
    const [hx, hy] = P(1.45, 0.4, 34); ligne([hx, hy], [hx, hy - 22], "#5b6b7d", 2, g);
    E("path", { d: `M${r2(hx - 9)},${r2(hy - 20)} Q${r2(hx)},${r2(hy - 36)} ${r2(hx + 9)},${r2(hy - 20)}`, fill: "none", stroke: "#2b2f36", "stroke-width": 3 }, g);
    E("ellipse", { cx: hx - 9, cy: hy - 18, rx: 3.5, ry: 5, fill: "#2b2f36" }, g); E("ellipse", { cx: hx + 9, cy: hy - 18, rx: 3.5, ry: 5, fill: "#2b2f36" }, g); } });

add({ id: "campaign_board", family: "workshop", name: "Campaign board", tags: ["campaign", "marketing", "planning", "kanban", "project", "roadmap"], origin: [0, 0], w: 1.6, d: 0.5, h: 110,
  sound: "docs", label: { mode: "avant", at: [0.8, 0.25, 93], len: 60, fs: 8 }, badge: [0.12, 0.25, 104],
  draw: g => {
    [0.25, 1.35].forEach(gx => { ligne(P(gx, 0.25, 34), P(gx - 0.08, 0.45, 0), "#5a3e24", 3, g); ligne(P(gx, 0.25, 34), P(gx + 0.08, 0.05, 0), "#5a3e24", 3, g); });
    poly([P(0.05, 0.25, 30), P(1.55, 0.25, 30), P(1.55, 0.25, 100), P(0.05, 0.25, 100)], "#6b4a2e", g);
    poly([P(0.1, 0.25, 34), P(1.5, 0.25, 34), P(1.5, 0.25, 88), P(0.1, 0.25, 88)], "#f3f0e8", g);
    const COUL = ["#f2c45a", "#5dcaa5", "#f09595", "#9cc3e6"];
    for (let i = 0; i < 3; i++) for (let j = 0; j < 2; j++) { const gx = 0.2 + i * 0.42, z = 70 - j * 18, t = i === 1 && j === 0 ? anim(g, "a-tap") : g;
      poly([P(gx, 0.25, z), P(gx + 0.28, 0.25, z), P(gx + 0.28, 0.25, z + 12), P(gx, 0.25, z + 12)], COUL[(i + j * 2) % 4], t); }
    poly([P(0.2, 0.25, 38), P(1.4, 0.25, 38), P(1.4, 0.25, 43), P(0.2, 0.25, 43)], "#d9d4ca", g);
    poly([P(0.2, 0.25, 38), P(0.9, 0.25, 38), P(0.9, 0.25, 43), P(0.2, 0.25, 43)], "#5dcaa5", anim(g, "a-grow")); } });

add({ id: "lab_bench", family: "workshop", name: "Lab bench", tags: ["experiments", "ml", "data science", "research", "notebook", "tests"], origin: [0, 0], w: 1.8, d: 1.0, h: 80,
  sound: "code", label: { mode: "avant", at: [0.9, 1.0, 16], len: 56 }, badge: [0.18, 0.95, 41],
  draw: g => {
    boite(g, 0, 0, 1.8, 1.0, 34, "#c9c4ba");
    [[0.45, 0.5, "#5dcaa5"], [0.95, 0.45, "#e2a33a"]].forEach(([gx, gy, liq], k) => {
      const [x, y] = P(gx, gy, 34);
      E("path", { d: `M${r2(x - 11)},${r2(y)} L${r2(x - 3)},${r2(y - 16)} L${r2(x - 3)},${r2(y - 26)} L${r2(x + 3)},${r2(y - 26)} L${r2(x + 3)},${r2(y - 16)} L${r2(x + 11)},${r2(y)} Z`, fill: "#e8eef5", opacity: 0.85 }, g);
      E("path", { d: `M${r2(x - 9)},${r2(y - 1)} L${r2(x - 5)},${r2(y - 9)} L${r2(x + 5)},${r2(y - 9)} L${r2(x + 9)},${r2(y - 1)} Z`, fill: liq }, g);
      E("circle", { class: "a-steam", cx: x, cy: y - 30, r: 2.5, fill: liq, style: `animation-delay:${k * .6}s` }, g); });
    boite(g, 1.3, 0.35, 0.35, 0.25, 8, "#5a3e24", 34);
    [1.37, 1.47, 1.57].forEach((gx, k) => { const [x, y] = P(gx, 0.47, 42); E("rect", { x: x - 2, y: y - 16, width: 4, height: 18, rx: 2, fill: ["#f09595", "#9cc3e6", "#f2c45a"][k] }, g); }); } });

/* ---------- build ---------- */
mkdirSync(OUT, { recursive: true });
const index = {};
for (const f of C) {
  ORIGIN = f.origin;
  const root = node("g", {});
  f.draw(root);
  const loc = a => a && [r2(a[0] - f.origin[0]), r2(a[1] - f.origin[1]), a[2]];
  const left = P(f.origin[0], f.origin[1] + f.d)[0], right = P(f.origin[0] + f.w, f.origin[1])[0], bottom = P(f.origin[0] + f.w, f.origin[1] + f.d)[1];
  const vb = [r2(left - 40), -f.h - 20, r2(right - left + 80), r2(bottom + f.h + 30)];
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${vb.join(" ")}" data-w="${f.w}" data-d="${f.d}">\n${root.children.map(c => serialize(c, "  ")).join("\n")}\n</svg>\n`;
  writeFileSync(join(OUT, `${f.id}.svg`), svg);
  index[f.id] = { name: f.name, family: f.family, tags: f.tags, w: f.w, d: f.d, h: f.h, sound: f.sound || null, tint: f.tint || null, ids: f.ids || [],
    label: f.label ? { ...f.label, at: loc(f.label.at) } : null, badge: loc(f.badge) || null };
}
writeFileSync(join(OUT, "index.json"), JSON.stringify(index, null, 1) + "\n");
console.log(`${C.length} meubles -> ${OUT}`);
