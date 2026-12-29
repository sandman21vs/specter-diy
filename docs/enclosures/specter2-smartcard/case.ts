// Specter 2 smartcard case. Runs in SolidCraft (run_script) on an empty design.
// Axes = Waveshare STEP: X across, +Y towards the USB ports, glass face at Z 0.
// "d" is depth behind the glass, so Z = -d. All mm.
const OX = 36, OY = 59.8, RIM = 0.5, BACK = 31.2, FLOOR = 29.2;
const GX = 33.8, GY = 57.6, LEDGE = 1.9;           // glass 66.8 x 114.4 + 0.4 per side
const CX = 31.3, CY0 = -49.5, CY1 = 55.2;
const STAND = 11.2, PLATE = 12.4;                  // standoff face 11.18, chassis 1.2 thick
const HOLES = [[25, -43.75], [-25, -43.75], [25, 48.25], [-25, 48.25]];
const SEAT = 15.4;                                  // top of the screw heads
const BAT = { w: 40, l: 51.8, t: 5, y0: -17 }; // 504050 cell, measured 51.x long
const CAM_BACK = 7.15;                             // the camera is glued to the back of the board; lens tip 4.8 further back
const UART = -8.6, USBD = 8.82, CAMY = -44.75, CARDY = -5.27, BTN = [-9.3, -17.65, -26];
const NFC = { y: 36.5, hole: 11, d: 28.2 };           // bare M5Stack RFID Unit 2 board, 42.7 x 20.6 x 1, flat on the back wall
const CARD = 23.39 + 2.8;                            // near face of a card in the reader: 2.8 measured, hat's 1 mm board included
const CD0 = 25.45, CD1 = 27.7, CW = 27.4;             // card channel: depths and half width; the card is 0.76 x 54
const HAT = { x: -20.2, y0: -34.28, y1: 23.73, d: 23.39, gap: 0.3 }; // the hat's card reader tongue: outer edge, sides, underside

function box(name: string, x0: number, x1: number, y0: number, y1: number, d0: number, d1: number, op = "new", target?: string) {
  const p: any = { length: x1 - x0, width: y1 - y0, height: d1 - d0, corner: [x0, y0, -d1], operation: op, name };
  if (op === "new") p.body_name = target ?? name; else p.targets = [target];
  return solid.box(p);
}
function cyl(name: string, x: number, y: number, d0: number, d1: number, dia: number, op: string, target: string) {
  const p: any = { diameter: dia, height: d1 - d0, base: [x, y, -d1], operation: op, name };
  if (op === "new") p.body_name = target; else p.targets = [target];
  return solid.cylinder(p);
}
// profile in (x, d), extruded from y0 to y1
function prism(name: string, pts: number[][], y0: number, y1: number, target: string) {
  sketch.create({ plane: { origin: [0, y0, 0], x_dir: [1, 0, 0], y_dir: [0, 0, -1] }, name: name + "S" });
  sketch.line({ points: pts, closed: true });
  sketch.finish({});
  solid.extrude({ distance: y1 - y0, operation: "join", targets: [target], name });
}
function vround(body: string, x0: number, x1: number, y0: number, y1: number, d: number, r: number, name: string) {
  solid.fillet({ body, edges: [[x0, y0, -d], [x1, y0, -d], [x0, y1, -d], [x1, y1, -d]], radius: r, name });
}
function cutter(name: string, x0: number, x1: number, y0: number, y1: number, d0: number, d1: number, r: number, target: string) {
  box(name, x0, x1, y0, y1, d0, d1);
  vround(name, x0, x1, y0, y1, (d0 + d1) / 2, r, name + "_r");
  solid.combine({ target, tools: [name], operation: "cut", name: name + "_cut" });
}

// shallow dish in an outer wall: flat floor, 45 deg flanks (print without support), soft corners.
// The box is the dish at the outer surface; side "x" is the -X wall, "y" the +Y wall.
function dish(name: string, side: string, a0: number, a1: number, d0: number, d1: number, deep: number) {
  const f = side === "x" ? -OX + deep : OY - deep;     // where the floor is
  const P = (a: number, d: number, t: number): number[] => side === "x" ? [f - t, a, -d] : [a, f + t, -d];
  if (side === "x") box(name, f - deep - 1, f, a0, a1, d0, d1); else box(name, a0, a1, f, f + deep + 1, d0, d1);
  const am = (a0 + a1) / 2, dm = (d0 + d1) / 2;
  solid.chamfer({ body: name, edges: [P(a0, dm, 0), P(a1, dm, 0), P(am, d0, 0), P(am, d1, 0)], distance: deep, name: name + "_c" });
  const h = deep / 2;
  solid.fillet({ body: name, edges: [P(a0 + h, d0 + h, h), P(a1 - h, d0 + h, h), P(a0 + h, d1 - h, h), P(a1 - h, d1 - h, h)], radius: 4.5, name: name + "_r" });
  solid.fillet({ body: name, edges: [P(am, d0 + deep, 0)], radius: 3.5, name: name + "_floor" });
  solid.combine({ target: "Case", tools: [name], operation: "cut", name: name + "_cut" });
  solid.fillet({ body: "Case", edges: [P(am, d0, deep)], radius: 2, name: name + "_rim" });
}

// ---------- Case ----------
box("Case", -OX, OX, -OY, OY, -RIM, BACK);
vround("Case", -OX, OX, -OY, OY, 15, 6, "Corners");
solid.chamfer({ body: "Case", edges: [[OX, 0, -BACK]], distance: 2.4, name: "BackChamfer" });
solid.chamfer({ body: "Case", edges: [[OX, 0, RIM]], distance: 0.6, name: "RimChamfer" });
cutter("GlassPocket", -GX, GX, -GY, GY, -RIM - 1, LEDGE, 2.9, "Case");
cutter("Cavity", -CX, CX, CY0, CY1, LEDGE - 0.5, FLOOR, 1.5, "Case");
// four posts, webbed to the walls
for (const s of [1, -1]) for (const e of [1, -1]) {
  const y = e > 0 ? 48.25 : -43.75, n = "" + s + e;
  cyl("Post" + n, s * 25, y, PLATE, FLOOR + 0.5, 8.4, "join", "Case");
  box("PostWebX" + n, s > 0 ? 25 : -CX - 0.5, s > 0 ? CX + 0.5 : -25, y - 1.45, y + 1.45, PLATE, FLOOR + 0.5, "join", "Case");
  box("PostWebY" + n, s * 25 - 1.5, s * 25 + 1.5, e > 0 ? y : CY0 - 0.5, e > 0 ? CY1 + 0.5 : y, PLATE, FLOOR + 0.5, "join", "Case");
}
HOLES.forEach(([x, y], i) => {
  cyl("Screw" + i, x, y, PLATE - 1, BACK + 1, 2.9, "cut", "Case");
  // 90 deg countersink, 4.7 wide where the top of the head sits (SEAT); prints without support
  cyl("Head" + i, x, y, SEAT + 0.35, BACK + 1, 5.4, "cut", "Case");
  solid.cone({ radius: 2.7, top_radius: 1.45, height: 1.25, base: [x, y, -SEAT - 0.35], operation: "cut", targets: ["Case"], name: "HeadCone" + i });
});
// dishes: the wall is 1.5 thick around the USB port and the buttons
dish("UsbDish", "y", UART - 13.6, UART + 13.6, 2.6, 17.2, 3.1);
dish("SideDish", "x", -34, 17.5, 2.6, 17.2, 2.8);
// UART: a seat for the plug's body (up to 14 x 8.6), then a hole just larger than the port, so only the
// metal tip goes through; the OTG port stays closed
function slot(name: string, w: number, h: number, r: number, y0: number) {
  box(name, UART - w / 2, UART + w / 2, y0, 61, USBD - h / 2, USBD + h / 2);
  const e = (sx: number, sd: number) => [UART + sx * w / 2, 58, -USBD + sd * h / 2];
  solid.fillet({ body: name, edges: [e(1, 1), e(1, -1), e(-1, 1), e(-1, -1)], radius: r, name: name + "_r" });
  solid.combine({ target: "Case", tools: [name], operation: "cut", name: name + "_cut" });
}
slot("PlugSeat", 14, 8.6, 4, 56.3);
slot("PlugWay", 10, 4.2, 2.05, 54);
// card slot, microSD, buttons
box("CardSlot", -OX - 1, -CX + 1, CARDY - CW, CARDY + CW, CD0, CD1, "cut", "Case");
box("SdSlot", -OX - 1, -CX + 1, -4, 10.4, 6.3, 8.8, "cut", "Case");
box("SdScoop", -OX - 1, -32.4, -4.8, 11.2, 5.4, 11.4, "cut", "Case");
// ledge from the slot to over the reader (top 9.0 in the STEP, 9.15 measured), so a microSD cannot slip past it into the case.
// its first step is level with the reader's mouth (7.95 to 8.85) and ends 0.4 before the board
prism("SdLedge", [[-CX - 0.2, 8.8], [-30.6, 8.8], [-30.6, 9.4], [-29, 9.4], [-29, 9.8], [-CX, 12.1], [-CX - 0.2, 12.1]], -4.4, 10.8, "Case");
const BX = -31.6, PEGS = [-27.6, -17.65, -7.7], PEGD = 19.5; // wall face behind the button strip; its pegs
box("BtnRecess", BX, -CX + 1, -30.3, -5, 4.2, 22, "cut", "Case");
BTN.forEach((y, i) => solid.cylinder({ diameter: 5.4, height: 7, base: [-38, y, -8], axis: "X", operation: "cut", targets: ["Case"], name: "BtnHole" + i }));
PEGS.forEach((y, i) => solid.cylinder({ diameter: 3, height: 4, base: [-34.6, y, -PEGD], axis: "X", operation: "cut", targets: ["Case"], name: "PegHole" + i }));
// camera funnel, from the lens to the back: 23.2 wide outside, 9.5 at the lens, so 30 deg per side stay
// clear. On the hat's side it is flat as far as the hat's edge (Y -37.77), then opens to the full circle.
const FUN = { d0: 12.9, r0: 4.75, r1: 11.6, wall: 1 };
const funR = (d: number) => FUN.r0 + (d - FUN.d0) * (FUN.r1 - FUN.r0) / (BACK - FUN.d0);
function funnel(name: string, add: number, d0: number, d1: number, op: string) {
  const y = -38.95 + add * 0.9;
  solid.cone({ radius: funR(d1) + add, top_radius: funR(d0) + add, height: d1 - d0, base: [0, CAMY, -d1], operation: "new", body_name: name, name });
  sketch.create({ plane: { origin: [-20, 0, 0], x_dir: [0, 1, 0], y_dir: [0, 0, 1] }, name: name + "FlatS" });
  sketch.line({ points: [[y, -5], [y, -25.2], [y + 5.9, -31.1], [y + 5.9, -40], [y + 30, -40], [y + 30, -5]], closed: true });
  sketch.finish({});
  solid.extrude({ distance: 40, operation: "cut", targets: [name], name: name + "Flat" });
  solid.combine({ target: "Case", tools: [name], operation: op, name: name + "_" + op });
}
funnel("CamBoss", FUN.wall, FUN.d0, FLOOR + 0.5, "join");
funnel("CamHole", 0, FUN.d0 - 1, BACK + 0.1, "cut");
// NFC board: two hooks on the long edges, a pin in its round hole
for (const s of [1, -1]) {
  sketch.create({ plane: { origin: [-13, 0, 0], x_dir: [0, 1, 0], y_dir: [0, 0, 1] }, name: "NfcClipS" + s });
  sketch.line({ points: [[0, 29.4], [0, 28.1], [-0.5, 28.05], [0, 27.55], [1.2, 27.55], [2.5, 28.85], [2.5, 29.4]].map(([u, d]) => [NFC.y + s * (10.5 + u), -d]), closed: true });
  sketch.finish({});
  solid.extrude({ distance: 12, operation: "join", targets: ["Case"], name: "NfcClip" + s });
}
cyl("NfcPin", NFC.hole, NFC.y, NFC.d + 0.1, FLOOR + 0.5, 5.2, "join", "Case");
// room under the board's red plug: its solder pins stick out 0.55 (measured) and would lift the board
box("NfcPinPocket", 14, 22.6, NFC.y - 6, NFC.y + 6, FLOOR - 0.5, FLOOR + 0.8, "cut", "Case");
// stop behind the hat's header edge: takes the push of inserting a card. A 70 deg ramp leads the hat's edge in
prism("HatStop", [[CX + 0.5, FLOOR + 0.5], [29.8, FLOOR + 0.5], [29.8, 23], [CX, 18.9], [CX + 0.5, 18.9]], -20, 10, "Case");
// three ribs behind the hat's card reader: with the chassis rests on the other side it sits in a sandwich.
// READER is measured over board and reader together (1 + 4); 0.2 is left free.
const READER = 5;
for (const [i, y] of [[0, -28], [1, CARDY], [2, 17.5]]) box("ReaderRib" + i, -19.8, 12.5, y - 1.2, y + 1.2, HAT.d + READER + 0.2, FLOOR + 0.2, "join", "Case");
// the hat's 2x20 connector has long pins on the far side, for stacking on a Raspberry Pi: 14.6 from the
// connector's face to the tips (14.85 at most), so d 29.5 to 29.75. A pocket in the back takes the tips.
box("PinPocket", 22.4, 29.1, -31.4, 24, 27, 30.2, "cut", "Case");
// wider at pins 1 to 10: a low 2x5 socket (E-Simpo, 2.54 mm, PH 3.5) sits there and feeds the NFC board
box("PlugPocket", 22.2, 29.5, -31.6, -16.8, 27, 30.2, "cut", "Case");
// lane for the NFC wires beside their plug, against the side wall. The lip leaves 2.4 of its 3 mm open
prism("WireRib", [[27.1, 29.6], [27.1, 21], [28.3, 21], [28.3, 29.6]], 40.8, 45.2, "Case");
prism("WireLip", [[28.2, 22.4], [28.2, 21], [28.9, 21], [28.9, 21.7]], 40.8, 42.2, "Case");
// card channel, from the slot to the reader's mouth: the back carries its floor and sides, the chassis its roof
prism("CardGuide", [[-CX - 0.2, 29.4], [-CX - 0.2, CD1], [-21, CD1], [-21, 29.4]], -33, 22.5, "Case");
box("CardSide0", -CX - 0.2, -22.3, CARDY - CW - 1.8, CARDY - CW, CD0 + 0.3, 29.4, "join", "Case");
box("CardSide1", -CX - 0.2, -22.3, CARDY + CW, CARDY + CW + 1.8, CD0 + 0.3, 29.4, "join", "Case");
// lead-in: the slot opens 45 deg on all four sides over the last 1.2 mm, on the back through the case's own chamfer
box("CardLead", -OX - 1.8, -OX + 1.2, CARDY - CW - 2.4, CARDY + CW + 2.4, CD0 - 2.4, CD1 + 2.4);
solid.chamfer({ body: "CardLead", edges: [[-OX + 1.2, CARDY, 2.4 - CD0], [-OX + 1.2, CARDY, -CD1 - 2.4], [-OX + 1.2, CARDY - CW - 2.4, -26.6], [-OX + 1.2, CARDY + CW + 2.4, -26.6]], distance: 2.4, name: "CardLead_c" });
solid.combine({ target: "Case", tools: ["CardLead"], operation: "cut", name: "CardLead_cut" });

// Specter logo, 0.6 deep. LOGO must be in a folder SolidCraft is allowed to read.
const LOGO = ""; // e.g. "<allowed folder>/specter-icon.svg", from references/
const PUPILS = LOGO.replace("specter-icon", "specter-pupils");
if (LOGO) {
  // three colours, all 0.6 deep and flush: ghost, whites of the eyes, and pupils in the case's own colour
  const deep = { distance: 0.6 };
  sketch.create({ plane: { origin: [0, -5, 0.6 - BACK], x_dir: [1, 0, 0], y_dir: [0, -1, 0] }, name: "LogoS" });
  sketch.insert_svg({ path: LOGO, at: [0, 0], align: "center", height: 36, fixed: true });
  sketch.finish({});
  sketch.create({ plane: { origin: [0, -5, 0.6 - BACK], x_dir: [1, 0, 0], y_dir: [0, -1, 0] }, name: "LogoPupilS" });
  sketch.insert_svg({ path: PUPILS, at: [2.3976, 9.3032], align: "center", height: 3.2221, fixed: true }); // where the icon has them
  sketch.finish({});
  solid.extrude({ sketch: "LogoS", profiles: [0, 1, 2, 3, 4, 5, 6, 7, 8], ...deep, operation: "cut", targets: ["Case"], name: "Logo" });
  solid.extrude({ sketch: "LogoPupilS", profiles: [0, 1], ...deep, operation: "join", targets: ["Case"], name: "LogoPupils" });
  solid.extrude({ sketch: "LogoS", profiles: [0], ...deep, operation: "new", body_name: "LogoInlay", name: "LogoInlay" });
  solid.extrude({ sketch: "LogoS", profiles: [3], ...deep, operation: "new", body_name: "EyeWhites", name: "LogoEye0" });
  solid.extrude({ sketch: "LogoS", profiles: [2, 4, 5, 6, 7, 8], ...deep, operation: "join", targets: ["EyeWhites"], name: "LogoEye1" });
  solid.extrude({ sketch: "LogoPupilS", profiles: [0, 1], ...deep, operation: "cut", targets: ["LogoInlay", "EyeWhites"], name: "LogoPupilCut" });
}

// NFC mark on the back, over the reader: three waves between four corners that frame its board. 0.6 deep, second colour.
{
  const arc = (cx: number, cy: number, r: number, a: number, b: number, n: number) =>
    Array.from({ length: n + 1 }, (_, i) => { const t = (a + (b - a) * i / n) * Math.PI / 180; return [cx + r * Math.cos(t), cy + r * Math.sin(t)]; });
  const band = (r0: number, r1: number, cx: number, cy: number, a: number, b: number, n: number) => [...arc(cx, cy, r1, a, b, n), ...arc(cx, cy, r0, b, a, n)];
  const W = 19.7, H = 11.2, L = 6.7, RO = 3.7, T = 1.4;  // corners: half width and height, leg, outer radius, stroke
  sketch.create({ plane: { origin: [0, NFC.y, 0.6 - BACK], x_dir: [1, 0, 0], y_dir: [0, -1, 0] }, name: "NfcMarkS" });
  for (const r of [4, 7.2, 10.4]) sketch.line({ points: band(r - 0.8, r + 0.8, -7, 0, -42, 42, 24), closed: true });
  for (const sx of [1, -1]) for (const sy of [1, -1])
    sketch.line({ points: [[W - L, H], ...arc(W - RO, H - RO, RO, 90, 0, 10), [W, H - L], [W - T, H - L], ...arc(W - RO, H - RO, RO - T, 0, 90, 10), [W - L, H - T]].map(([x, y]) => [sx * x, sy * y]), closed: true });
  sketch.finish({});
  const all = [0, 1, 2, 3, 4, 5, 6];
  solid.extrude({ sketch: "NfcMarkS", profiles: all, distance: 0.6, operation: "cut", targets: ["Case"], name: "NfcMarkCut" });
  solid.extrude({ sketch: "NfcMarkS", profiles: all, distance: 0.6, operation: "new", body_name: "NfcMark", name: "NfcMark" });
  solid.combine({ target: "NfcMark", tools: all.slice(1).map((i) => `NfcMark (${i + 1})`), operation: "join", name: "NfcMarkJoin" });
}

// Signature, raised 0.6 on the inside of the back, in the free strip between the card reader and the hat's pins.
// A body of its own, for the second colour. It adds to the floor, so nothing shows on the outside.
const SIGN = ""; // path of your own SVG; mine is not in the repo. Pick the profiles below to match it
if (SIGN) {
  sketch.create({ plane: { origin: [18, -5, -FLOOR], x_dir: [0, 1, 0], y_dir: [-1, 0, 0] }, name: "SignS" });
  sketch.insert_svg({ path: SIGN, at: [0, 0], align: "center", height: 8.4, fixed: true });
  sketch.finish({});
  solid.extrude({ sketch: "SignS", profiles: [0, 1, 2, 4, 5, 6], distance: 0.6, operation: "new", body_name: "Signature", name: "Signature" }); // 3 is the hole of the D
  // the strokes come out as six bodies; keep them in one
  solid.combine({ target: "Signature", tools: [2, 3, 4, 5, 6].map((i) => `Signature (${i})`), operation: "join", name: "SignJoin" });
}

// ---------- Chassis: battery tray ----------
// its flat underside sits 1 mm below the standoff faces, so each standoff goes into a round seat and the chassis
// cannot slide. No deeper: the parts of the display board under it reach d 9.96, one connector 10.3 (see FpcRelief)
const UNDER = 10.2, SEATD = 5.6;                      // the standoffs are 5.5 wide
box("Chassis", -21.5, 21.5, -21.2, 47, UNDER, PLATE);
box("ChBarCam", -29.4, 29.4, -48.1, -39.4, UNDER, PLATE, "join", "Chassis");
for (const s of [1, -1]) {
  box("ChArm" + s, s > 0 ? 14 : -21.5, s > 0 ? 21.5 : -14, -41, -21, UNDER, PLATE, "join", "Chassis");
  box("ChEar" + s, s > 0 ? 18 : -29.4, s > 0 ? 29.4 : -18, 43.9, 52.6, UNDER, PLATE, "join", "Chassis");
}
const by1 = BAT.y0 + BAT.l + 0.8, bw = BAT.w / 2 + 0.4;
for (const s of [1, -1]) box("ChRail" + s, s > 0 ? bw : -bw - 1.1, s > 0 ? bw + 1.1 : -bw, BAT.y0 - 1.6, by1 + 1.6, PLATE - 0.2, PLATE + 4, "join", "Chassis");
// the wall next to the header socket is open in the middle: room to slide double-sided tape under the battery
box("ChRailGap", bw - 1, bw + 2, BAT.y0 + 9, by1 - 9, PLATE, PLATE + 5, "cut", "Chassis");
box("ChEnd0", -bw - 1.1, bw + 1.1, BAT.y0 - 1.6, BAT.y0, PLATE - 0.2, PLATE + 4, "join", "Chassis");
box("ChEnd1", -bw - 1.1, bw - 9, by1, by1 + 1.6, PLATE - 0.2, PLATE + 4, "join", "Chassis"); // the gap lets the leads out
box("ChStrap0", -12, 12, 0, 4, UNDER - 1, PLATE + 1, "cut", "Chassis");
box("ChStrap1", -12, 12, 16, 20, UNDER - 1, PLATE + 1, "cut", "Chassis");
box("ChUsbArm", UART - 6.4, UART + 6.4, 45, 54.4, UNDER, PLATE, "join", "Chassis");
box("ChUsbSeat", UART - 5, UART + 5, 47.1, 55, UNDER - 1, STAND, "cut", "Chassis"); // over the port's shell
box("FpcRelief", -10.6, 10.6, 7.2, 15, UNDER - 1, STAND, "cut", "Chassis");         // over the display's connector
// ring around the lens, open towards the edge
box("CamRing", -9, 9, -49.2, -36, UNDER, PLATE, "join", "Chassis");
cyl("CamRingHole", 0, CAMY, UNDER - 1, PLATE + 1, 9.5, "cut", "Chassis");
// two flat arms squeeze the ends of the display board's header socket (Y -30.82 to 20.48) and keep the chassis on
// the board while the set is turned over. GRIP is the squeeze at each end
const GRIP = 0.12;
box("ClawArm0", 19, 28.8, -33.2, -30.82 + GRIP, UNDER, PLATE, "join", "Chassis");
box("ClawArm1", 19, 28.8, 20.48 - GRIP, 21.5, UNDER, PLATE, "join", "Chassis");
// lead-in on the side that goes over the socket first
solid.chamfer({ body: "Chassis", edges: [[25.5, -30.82 + GRIP, -UNDER], [25.5, 20.48 - GRIP, -UNDER]], distance: 0.4, name: "ClawLead" });
HOLES.forEach(([x, y], i) => cyl("ChHole" + i, x, y, UNDER - 1, PLATE + 1, 2.9, "cut", "Chassis"));
HOLES.forEach(([x, y], i) => {
  cyl("ChSeat" + i, x, y, UNDER - 1, STAND, SEATD, "cut", "Chassis");
  solid.cone({ radius: SEATD / 2, top_radius: SEATD / 2 + 0.4, height: 0.4, base: [x, y, -UNDER - 0.4], operation: "cut", targets: ["Chassis"], name: "ChSeatLead" + i });
});
// cradle for the hat's card reader: wall along its mouth, three rests under it, a stop at each side
const wx = HAT.x - HAT.gap, wy0 = HAT.y0 - 2, wy1 = HAT.y1 + 1.9;
box("CrFoot", wx - 1.5, wx + 0.5, wy0, wy1, UNDER, PLATE, "join", "Chassis");
box("CrWall", wx - 1.5, wx, wy0, wy1, PLATE - 0.2, CD0 + 0.1, "join", "Chassis");
box("CrRest0", wx - 0.1, wx + 5, wy0, wy0 + 7.3, PLATE - 0.2, HAT.d, "join", "Chassis");
for (const [i, a, b] of [[1, -9.6, -1], [2, 17, wy1]]) prism("CrRest" + i, [[wx - 0.1, HAT.d], [wx + 4, HAT.d], [wx + 4, HAT.d - 1], [wx - 0.1, HAT.d - 5.1]], a, b, "Chassis");
box("CrSide0", wx - 1.5, wx + 4, wy0, HAT.y0 - HAT.gap, HAT.d - 0.2, 27.5, "join", "Chassis");
box("CrSide1", wx - 1.5, wx + 4, HAT.y1 + HAT.gap, wy1, HAT.d - 0.2, 27.5, "join", "Chassis");
// roof of the card channel: a ledge out to the case wall, 45 deg underneath
prism("CrRoof", [[wx - 1.4, CD0 + 0.1], [-29.6, CD0 + 0.1], [-30.4, CD0 - 0.7], [-30.4, CD0 - 1.2], [wx - 1.4, CD0 - 9.7]], CARDY - CW - 1.5, CARDY + CW + 1.5, "Chassis");

// ---------- Signs under the buttons: reset, boot, power; 0.5 deep in the flat strip between their dish and the card slot ----------
{
  const arc = (r0, r1, a0, a1) => {                     // ring piece, degrees, counterclockwise
    const n = 24, at = (r, i) => { const t = (a0 + (a1 - a0) * i / n) * Math.PI / 180; return [r * Math.cos(t), r * Math.sin(t)]; };
    return [...Array.from({ length: n + 1 }, (_, i) => at(r1, i)), ...Array.from({ length: n + 1 }, (_, i) => at(r0, n - i))];
  };
  const bar = (x0, x1, y0, y1) => [[x0, y0], [x1, y0], [x1, y1], [x0, y1]];
  const signs = [
    [arc(1.1, 1.7, 70, 345), [[0.2, 0.55], [0.75, 2.05], [1.75, 0.95]]],            // reset: arrow going round clockwise
    [bar(-0.3, 0.3, 0.3, 1.75), [[-1.15, 0.45], [0, -0.7], [1.15, 0.45]], bar(-1.5, 1.5, -1.75, -1.2)], // boot: arrow into a tray
    [arc(1.15, 1.75, 130, 410), bar(-0.3, 0.3, 0.1, 1.85)]];                          // power
  signs.forEach((polys, i) => polys.forEach((points, k) => {
    const name = "Sign" + i + k;
    sketch.create({ plane: { origin: [0.5 - OX, BTN[i], -20.6], x_dir: [0, -1, 0], y_dir: [0, 0, 1] }, name: name + "S" });
    sketch.line({ points, closed: true });
    sketch.finish({});
    solid.extrude({ sketch: name + "S", distance: 0.6, operation: "cut", targets: ["Case"], name });
  }));
}

// ---------- Built-in support for the roof of the card slot, a printing aid like Prusa's: pull it out by its foot ----------
// heights over the print bed, on 0.2 mm layers. The foot stands on the bed, 1 mm away from the case. Separate ribs climb from it
// at about 45 deg over the slot's floor, so nothing starts in the air or touches the floor; two empty layers under the roof.
{
  const h = (z) => BACK - z, w = CW - 0.5, inner = -CX + 0.1, foot = -OX - 1, top = 5.4;
  box("SlotSupport", foot - 3.5, foot, CARDY - w, CARDY + w, h(top), h(0));
  const n = 11, t = 0.84, step = (2 * w - t) / (n - 1);
  const side = [[foot - 0.5, 1.8], [-34.5, 4.4], [-33.6, 4.8], [inner, 4.8], [inner, top], [foot - 0.5, top]].map(([x, z]) => [x, h(z)]);
  for (let i = 0; i < n; i++) prism("SlotSupRib" + i, side, CARDY - w + i * step, CARDY - w + i * step + t, "SlotSupport");
}

// ---------- Built-in supports for the chassis: under the ledge round each screw hole, which would start in the air ----------
// a disc on the bed with a 1 mm wide ring on top, one empty layer (0.2) below the ledge; push it out through the screw hole
HOLES.forEach(([x, y], i) => {
  cyl("SeatSupDisc" + i, x, y, UNDER, STAND - 0.2, 4.4, "new", "SeatSupport" + i);
  cyl("SeatSupCup" + i, x, y, UNDER + 0.4, STAND, 2.4, "cut", "SeatSupport" + i);
});

// ---------- Buttons: one strip, each cap on its own springy arm, pressed into the wall by three pegs ----------
const T = 0.9;                                       // arm thickness; the switches start 0.3 behind it
box("Buttons", BX, BX + T, -29.9, -5.4, 17.3, 21.7);
BTN.forEach((y, i) => {
  box("BtnArm" + i, BX, BX + T, y - 2.25, y + 2.25, 8, 17.5, "join", "Buttons");
  solid.cylinder({ diameter: 6.9, height: T, base: [BX, y, -8], axis: "X", operation: "join", targets: ["Buttons"], name: "BtnPad" + i });
  solid.cylinder({ diameter: 4.9, height: 2.6, base: [-34.1, y, -8], axis: "X", operation: "join", targets: ["Buttons"], name: "BtnCap" + i });
});
PEGS.forEach((y, i) => {
  // hexagonal, 2.84 over the corners in a 3.0 hole: goes in by hand (3.2 did not); a drop of glue holds it
  sketch.create({ plane: { origin: [-33.6, 0, 0], x_dir: [0, 1, 0], y_dir: [0, 0, 1] }, name: "PegS" + i });
  sketch.line({ points: [0, 1, 2, 3, 4, 5].map(k => [y + 1.42 * Math.cos(k * Math.PI / 3), -PEGD + 1.42 * Math.sin(k * Math.PI / 3)]), closed: true });
  sketch.finish({});
  solid.extrude({ distance: 2.1, operation: "join", targets: ["Buttons"], name: "Peg" + i });
  solid.cylinder({ diameter: 2.6, height: 0.8, base: [-34.3, y, -PEGD], axis: "X", operation: "join", targets: ["Buttons"], name: "PegTip" + i });
});

solid.chamfer({ body: "Buttons", edges: BTN.map(y => [-34.1, y, -8 + 2.45]), distance: 0.5, name: "BtnCapChamfer" });

// ---------- Reference parts (not printed) ----------
box("Glass", -33.4, 33.4, -57.2, 57.2, 0, 1.65);
vround("Glass", -33.4, 33.4, -57.2, 57.2, 0.8, 2.5, "GlassCorners");
box("Lcd", -30.23, 30.23, -49, 54.38, 1.65, 5.55);
box("Pcb", -30, 30, -49, 53.5, 5.55, 7.15);
HOLES.forEach(([x, y], i) => cyl("Standoff" + i, x, y, 7.15, 11.18, 5.5, "new", "Standoff" + i));
const ref: [string, number, number, number, number, number, number][] = [
  ["Header40F", 22.47, 29.07, -30.82, 20.48, 7.25, 12.35], ["UsbUart", -13.07, -4.13, 47.6, 54.95, 7.24, 10.4],
  ["UsbOtg", 4.13, 13.07, 47.6, 54.95, 7.24, 10.4], ["MicroSD", -30.21, -15.21, -4.86, 11.24, 7.15, 9],
  ["Speaker", -28.94, -24.14, 28.36, 34.12, 7.15, 11.5], ["BatConn", 23.45, 29.05, 21.77, 28.77, 7.15, 11.05],
  ["RtcConn", 23.8, 28.85, -38.93, -34.57, 7.15, 10.29], ["LcdFpc", -9.3, 9.3, 8.35, 13.75, 7.15, 10.3],
  ["CamFpc", -5.56, 5.55, -26.51, -20.71, 7.15, 9.17], ["C6Module", -21.05, -7.85, -48.81, -32.21, 7.15, 9.61],
  ["Inductor", 15.76, 22.56, 34.31, 41.62, 7.15, 9.96],
  ["PinHeader", 23.23, 28.31, -30.57, 20.23, 12.35, 14.89], ["HatSocket", 23.23, 28.31, -30.57, 20.23, 14.89, 23.39],
  ["CardSocket", -20.2, 13.4, -34.2, 23.6, 24.31, HAT.d + READER], ["Card", -71.8, 13.8, -32.27, 21.73, CARD, CARD + 0.76],
  ["Battery", -20, 20, BAT.y0 + 0.3, BAT.y0 + 0.3 + 51.8, PLATE, PLATE + BAT.t],
  ["NfcConn", 14.7, 22.85, NFC.y - 5, NFC.y + 5, NFC.d - 5.2, NFC.d], ["CameraHead", -4.25, 4.25, CAMY - 4.25, CAMY + 4.25, CAM_BACK, CAM_BACK + 2]];
for (const [n, a, b, c, d, e, f] of ref) box(n, a, b, c, d, e, f);
cyl("Lens", 0, CAMY, CAM_BACK + 2, CAM_BACK + 4.8, 7.3, "new", "Lens");
box("NfcBoard", -21.35, 21.35, NFC.y - 10.3, NFC.y + 10.3, NFC.d, NFC.d + 1);
for (const [r, x] of [[1.414, -21.35], [3.536, 21.35]]) solid.chamfer({ body: "NfcBoard", edges: [[x, NFC.y - 10.3, -NFC.d - 0.5], [x, NFC.y + 10.3, -NFC.d - 0.5]], distance: r, name: "NfcCorner" + (x > 0 ? 1 : 0) });
for (const s of [1, -1]) {
  cyl("NfcNotch" + s, NFC.hole, NFC.y + s * 7.975, 28, 29.4, 7.2, "cut", "NfcBoard");
  box("NfcNotchB" + s, 7.4, 14.6, s > 0 ? NFC.y + 7.975 : NFC.y - 11, s > 0 ? NFC.y + 11 : NFC.y - 7.975, 28, 29.4, "cut", "NfcBoard");
}
cyl("NfcHole", NFC.hole, NFC.y, 28, 29.4, 5.7, "cut", "NfcBoard");
// the hat's long pins, 0.64 square, on their solder joints
box("HatPins", 23.4, 28.14, -30.4, 20.06, 24.4, 24.7);
for (let i = 0; i < 20; i++) for (const x of [24.5, 27.04]) {
  const y = -29.3 + 2.54 * i;
  box("HatPin" + i + (x > 26 ? "b" : "a"), x - 0.32, x + 0.32, y - 0.32, y + 0.32, 24.5, 14.89 + 14.6, "join", "HatPins");
}
// the loose male header: 0.64 square pins, 11.55 long, 3 mm on the short side (display board), 6 on the long one (hat).
// A thin plate hidden in the plastic keeps the 40 pins in one body.
const hdr = (name: string, half: number, d: number, n = 20) => {
  sketch.create({ plane: { origin: [0, 0, -d], x_dir: [1, 0, 0], y_dir: [0, 1, 0] }, name });
  for (let i = 0; i < n; i++) for (const x of [24.5, 27.04]) {
    const y = -29.3 + 2.54 * i;
    sketch.line({ points: [[x - half, y - half], [x + half, y - half], [x + half, y + half], [x - half, y + half]], closed: true });
  }
  sketch.finish({});
};
const all40 = Array.from({ length: 40 }, (_, i) => i);
box("HeaderPins", 24.32, 27.22, -29.47, 19.13, 13.4, 13.8);
hdr("HeaderPinS", 0.32, 9.35);
solid.extrude({ sketch: "HeaderPinS", profiles: all40, distance: -11.55, operation: "join", targets: ["HeaderPins"], name: "HeaderPinsJoin" });
solid.combine({ target: "PinHeader", tools: ["HeaderPins"], operation: "cut", keep_tools: true, name: "HeaderBore" });
hdr("HeaderHoleS", 0.45, 12.35);
solid.extrude({ sketch: "HeaderHoleS", profiles: all40, distance: 4, operation: "cut", targets: ["Header40F"], name: "BoardSocketHoles" });
hdr("HatHoleS", 0.45, 14.89);
solid.extrude({ sketch: "HatHoleS", profiles: all40, distance: -7, operation: "cut", targets: ["HatSocket"], name: "HatSocketHoles" });
appearance.assign({ bodies: ["HeaderPins"], color: "#d9a520", opacity: 1 });
appearance.assign({ bodies: ["PinHeader"], color: "#1c1e22", opacity: 1 });
// NFC plug: 2x5 socket on pins 1 to 10, plain face on the hat. Wires only on the row of pin 1; the other
// row carries 5 V and the console, so its legs are cut flush
box("NfcPlug", 23.23, 28.31, -30.57, -17.87, 24.7, 28.2);
hdr("NfcPlugS", 0.45, 28.2, 5);
solid.extrude({ sketch: "NfcPlugS", profiles: Array.from({ length: 10 }, (_, i) => i), distance: 4, operation: "cut", targets: ["NfcPlug"], name: "NfcPlugHoles" });
for (let i = 0; i < 5; i++) box("NfcLeg" + i, 22.17, 23.6, -29.55 + 2.54 * i, -29.05 + 2.54 * i, 28.2, 28.6, i ? "join" : "new", "NfcPlugLeg0");
appearance.assign({ bodies: ["NfcPlug"], color: "#1c1e22", opacity: 1 });
box("GrovePlug", 22.85, 26, 32, 41, 23.4, 27.8);
// its four wires (1.1 mm): between the two rows of pins, a loop of slack beside the battery, the lane, the NFC board.
// Points are [x, y, d]
const WIRES: [string, string, number[][]][] = [
  ["WireGnd", "#30343a", [[22, -19.14, 27.9], [21.3, -19.14, 27.9], [21.3, -15.33, 27.9], [22, -15.33, 27.9], [23.4, -15.33, 29.1], [26.1, -15.33, 29.1], [26.1, 20.1, 29.1], [27.9, 22.8, 28.2],
    [27.9, 29.8, 28.2], [27.9, 29.8, 16.3], [30.5, 43.4, 16.3], [30.5, 43.4, 26.8], [30.5, 33.5, 26.8], [26.6, 33.5, 25.6]]],
  ["WireScl", "#e8e8e8", [[22, -24.22, 27.9], [20, -24.22, 26.3], [20, -15.33, 26.3], [22, -15.33, 26.4], [23.4, -15.33, 27.7], [26.1, -15.33, 27.7], [26.1, 20.1, 27.7], [27.9, 22.8, 26.95],
    [27.9, 28.5, 26.95], [27.9, 28.5, 15], [30.5, 44.7, 15], [30.5, 44.7, 28.1], [30.5, 35.5, 28.1], [29.2, 35.5, 28.1], [26.6, 35.5, 25.6]]],
  ["WireSda", "#f0c419", [[22, -26.76, 27.9], [18.7, -26.76, 26.5], [18.7, -12.79, 26.5], [26, -12.79, 26.5], [26, 19.2, 26.5], [25.2, 20.6, 27.35], [25.2, 22.8, 28.2],
    [25.2, 29.8, 28.2], [25.2, 29.8, 16.3], [29, 43.4, 16.3], [29, 43.4, 26.8], [29, 37.5, 26.8], [26.6, 37.5, 25.6]]],
  ["Wire3v3", "#d23b2f", [[22, -29.3, 27.9], [17.4, -29.3, 25.3], [17.4, -12.79, 25.3], [26, -12.79, 25.3], [26, 19.2, 25.3], [25.2, 20.6, 26.2], [25.2, 22.8, 26.95],
    [25.2, 28.5, 26.95], [25.2, 28.5, 15], [29, 44.7, 15], [29, 44.7, 28.1], [29, 39.5, 28.1], [27.8, 39.5, 28.1], [26.6, 39.5, 25.6]]]];
// corners cut twice, so that they read as bends
const bend = (p: number[][], r: number) => p.flatMap((q, i) => {
  if (!i || i === p.length - 1) return [q];
  const to = (o: number[]) => { const l = Math.hypot(...o.map((v, k) => v - q[k])), t = Math.min(r, l * 0.4) / l; return q.map((v, k) => v + (o[k] - v) * t); };
  return [to(p[i - 1]), to(p[i + 1])];
});
for (const [name, color, pts] of WIRES) {
  const y0 = pts[0][1], path = bend(bend(pts, 1.1), 0.4);
  sketch.create3d({ name: name + "Path" });
  sketch.line3d({ points: path.map(([x, y, d]) => [x, y, -d]) });
  sketch.finish({});
  sketch.create({ plane: { origin: [22, y0, -27.9], x_dir: [0, 1, 0], y_dir: [0, 0, 1] }, name: name + "S" });
  sketch.circle.center({ center: [0, 0], diameter: 1.1 });
  sketch.finish({});
  solid.sweep({ sketch: name + "S", path_sketch: name + "Path", path: path.slice(1).map((_, i) => "w" + (i + 1)), operation: "new", body_name: name, name });
  solid.cylinder({ diameter: 0.5, height: 1.1, base: [22, y0, -27.95], axis: "X", operation: "join", targets: [name], name: name + "Tip" });
  appearance.assign({ bodies: [name], color, opacity: 1 });
}
// four M2.5x8 countersunk screws (90 deg head, 4.7 wide, length measured with the head, 1.5 mm hex key)
HOLES.forEach(([x, y], i) => {
  cyl("StandoffBore" + i, x, y, 7.15, 11.18, 2.5, "cut", "Standoff" + i);
  cyl("Bolt" + i, x, y, SEAT - 8, SEAT - 0.5, 2.5, "new", "Bolt" + i);
  solid.cone({ radius: 2.35, top_radius: 1.25, height: 1.1, base: [x, y, -SEAT], operation: "join", targets: ["Bolt" + i], name: "BoltHead" + i });
  sketch.create({ plane: { origin: [x, y, -SEAT], x_dir: [1, 0, 0], y_dir: [0, 1, 0] }, name: "BoltKeyS" + i });
  sketch.line({ points: [0, 1, 2, 3, 4, 5].map(k => [0.866 * Math.cos(k * Math.PI / 3), 0.866 * Math.sin(k * Math.PI / 3)]), closed: true });
  sketch.finish({});
  solid.extrude({ distance: 0.9, operation: "cut", targets: ["Bolt" + i], name: "BoltKey" + i });
});
inspect.measure({}).bodies.map((b: any) => b.name + " " + (b.volume_mm3 ?? 0).toFixed(0))
