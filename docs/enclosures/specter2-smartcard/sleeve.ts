// Slip-on sleeve for the Specter 2 smartcard case. Runs in SolidCraft (run_script) on an empty design.
// Same axes as case.ts: X across, +Y towards the USB port, glass face at Z 0, depth d = -Z. All mm.
// The case goes in USB end first. Prints standing on its closed end, without supports.
const OX = 36, OY = 59.8, RIM = 0.5, BACK = 31.2;     // outside of the case
const GAP = 0.3;                                       // free space round the case
const WALL = 1.8, FLOOR = 2;                           // sides and back; closed end
const RELIEF = 0.6;                                    // the inside steps back over the glass, only the 1.6 rim touches
const IX = OX + GAP, IY = OY + GAP, IF = RIM + GAP, IB = BACK + GAP;   // cavity
const EX = IX + WALL, EY = IY + FLOOR, EF = IF + RELIEF + 1.8, EB = IB + WALL; // outside
const MID = (BACK - RIM) / 2, GRIP = 22, GRIPY = -30;  // finger openings: width, and how far down they go (power button at -28.5)

function box(name: string, x0: number, x1: number, y0: number, y1: number, d0: number, d1: number, op = "new", target?: string) {
  const p: any = { length: x1 - x0, width: y1 - y0, height: d1 - d0, corner: [x0, y0, -d1], operation: op, name };
  if (op === "new") p.body_name = target ?? name; else p.targets = [target];
  return solid.box(p);
}
const cut = (tool: string) => solid.combine({ target: "Sleeve", tools: [tool], operation: "cut", name: tool + "_cut" });

// shell: 45 deg on every edge that starts near the bed
box("Sleeve", -EX, EX, -OY, EY, -EF, EB);
solid.chamfer({ body: "Sleeve", edges: [[-EX, EY, -MID], [EX, EY, -MID]], distance: 4.5, name: "EndCorners" });
solid.chamfer({ body: "Sleeve", edges: [[-EX, 0, EF], [EX, 0, EF], [0, EY, EF]], distance: 1.6, name: "FrontEdge" });
solid.chamfer({ body: "Sleeve", edges: [[-EX, 0, -EB], [EX, 0, -EB], [0, EY, -EB]], distance: 2.8, name: "BackEdge" });
box("Room", -IX, IX, -OY - 5, IY, -IF, IB);
solid.fillet({ body: "Room", edges: [[-IX, IY, -MID], [IX, IY, -MID]], radius: 6, name: "RoomCorners" });
solid.chamfer({ body: "Room", edges: [[-IX, 0, -IB], [IX, 0, -IB]], distance: 2.2, name: "RoomBack" });
cut("Room");
box("Relief", -33.6, 33.6, -OY - 5, 57.4, -IF - RELIEF, 1);
cut("Relief");

// finger openings in both side walls, from the open end down
for (const [n, x] of [["GripA", -EX - 2], ["GripB", IX - 3]] as [string, number][]) {
  const x1 = x + WALL + 5, xm = (x + x1) / 2;
  box(n, x, x1, -OY - 5, GRIPY, MID - GRIP / 2, MID + GRIP / 2);
  solid.fillet({ body: n, edges: [[xm, GRIPY, -MID - GRIP / 2], [xm, GRIPY, -MID + GRIP / 2]], radius: 8, name: n + "_r" });
  cut(n);
}
// lead-in at the mouth
solid.chamfer({ body: "Sleeve", edges: [[0, -OY, -IB], [0, -OY, IF + RELIEF]], distance: 0.9, name: "Mouth" });

// latch: a springy tongue in the button side, its 0.7 bump drops into the end of the dish round the buttons and microSD
const LD = 9.9, LW = 12, LY0 = 12.5, LY1 = 41, S = 1;
box("SlitTop", -EX - 1, -IX + 0.5, LY0 - S, LY0, LD - LW / 2 - S, LD + LW / 2 + S, "cut", "Sleeve");
box("SlitA", -EX - 1, -IX + 0.5, LY0 - S, LY1, LD - LW / 2 - S, LD - LW / 2, "cut", "Sleeve");
box("SlitB", -EX - 1, -IX + 0.5, LY0 - S, LY1, LD + LW / 2, LD + LW / 2 + S, "cut", "Sleeve");
sketch.create({ plane: { origin: [0, 0, -LD - 4], x_dir: [1, 0, 0], y_dir: [0, 1, 0] }, name: "BumpS" });
sketch.line({ points: [[-IX - 0.3, 14.8], [-IX, 14.8], [-IX + 1, 15.8], [-IX + 1, 16.2], [-IX, 17.2], [-IX - 0.3, 17.2]], closed: true });
sketch.finish({});
solid.extrude({ distance: 8, operation: "join", targets: ["Sleeve"], name: "Bump" });

// ghost, engraved 0.6 deep in the front, head towards the open end. LOGO must be in a folder SolidCraft is allowed to read.
const LOGO = ""; // e.g. "<allowed folder>/specter-icon.svg", from references/
if (LOGO) {
  const H = 46, Y = 6, k = H / 36, plane = { origin: [0, Y, EF - 0.6], x_dir: [-1, 0, 0], y_dir: [0, -1, 0] };
  sketch.create({ plane, name: "GhostS" });
  sketch.insert_svg({ path: LOGO, at: [0, 0], align: "center", height: H, fixed: true });
  sketch.finish({});
  sketch.create({ plane, name: "PupilS" });
  sketch.insert_svg({ path: LOGO.replace("specter-icon", "specter-pupils"), at: [2.3976 * k, 9.3032 * k], align: "center", height: 3.2221 * k, fixed: true });
  sketch.finish({});
  solid.extrude({ sketch: "GhostS", profiles: [0], distance: 1, operation: "cut", targets: ["Sleeve"], name: "Ghost" });
  solid.extrude({ sketch: "PupilS", profiles: [0, 1], distance: 1, operation: "cut", targets: ["Sleeve"], name: "Pupils" });
}
