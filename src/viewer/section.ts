/** Edge of a section, from its lower end to its upper one. */
interface Edge { x0: number; y0: number; x1: number; y1: number }
/** Coordinate along which a plane moves: x (0), y (1) or z (2). */
export type Axis = 0 | 1 | 2;
/** `level` is how many steps its face stands before the plane: where two solids run into each other, the higher one covers the other. */
export interface Solid { id: number; start: number; count: number; material: number; level: number }
export interface Section { vertices: ArrayBuffer; indices: Uint32Array<ArrayBuffer>; ranges: Map<number, [number, number]> }

/**
 * Flat faces that fill closed solids opened by a plane across the axis, in the units and vertex layout of a decoded layer.
 * The plane has to lie between two steps, so that it never touches a vertex.
 */
export function section(source: ArrayBuffer, triangles: Uint32Array, solids: Solid[], plane: number, axis: Axis = 2): Section {
  const at = new Uint16Array(source);
  /** The coordinates that run across the section and up it. */
  const side = axis === 0 ? 2 : 0;
  const up = axis === 1 ? 2 : 1;
  const corners: number[] = [];
  const look = new Map(solids.map((s) => [s.id, s]));
  const ranges = new Map<number, [number, number]>();
  for (const { id, start, count } of solids) {
    const edges: Edge[] = [];
    for (let i = start; i < start + count; i += 3) {
      const cut: number[] = [];
      for (let k = 0; k < 3; k++) {
        let a = triangles[i + k] * 6;
        let b = triangles[i + ((k + 1) % 3)] * 6;
        if (at[a + axis] > plane === at[b + axis] > plane) continue;
        // Always from back to front: the triangles on both sides of an edge then agree on the point to the last bit.
        if (at[a + axis] > at[b + axis]) [a, b] = [b, a];
        const t = (plane - at[a + axis]) / (at[b + axis] - at[a + axis]);
        cut.push(at[a + side] + (at[b + side] - at[a + side]) * t, at[a + up] + (at[b + up] - at[a + up]) * t);
      }
      if (cut.length < 4 || cut[1] === cut[3]) continue;
      const [x0, y0, x1, y1] = cut[1] < cut[3] ? cut : [cut[2], cut[3], cut[0], cut[1]];
      edges.push({ x0, y0, x1, y1 });
    }
    const first = corners.length / 3;
    fill(edges, (left, right, low, high) => {
      corners.push(id, xAt(left, low), low, id, xAt(right, low), low, id, xAt(right, high), high, id, xAt(left, high), high);
    });
    const quads = (corners.length / 3 - first) / 4;
    if (quads) ranges.set(id, [(first / 4) * 6, quads * 6]);
  }
  const total = corners.length / 3;
  const vertices = new ArrayBuffer(total * 12);
  const u16 = new Uint16Array(vertices);
  const u8 = new Uint8Array(vertices);
  const back = Math.floor(plane);
  for (let v = 0; v < total; v++) {
    const { material, level } = look.get(corners[v * 3])!;
    u16[v * 6 + side] = Math.round(corners[v * 3 + 1]);
    u16[v * 6 + up] = Math.round(corners[v * 3 + 2]);
    u16[v * 6 + axis] = back + level;
    u16[v * 6 + 3] = corners[v * 3];
    // The normal (0, 0) of bytes 8 and 9 faces the front; (127, 0), the left; (0, 127), upwards.
    if (axis < 2) u8[v * 12 + 8 + axis] = 127;
    u8[v * 12 + 10] = material;
    u8[v * 12 + 11] = 255;
  }
  const indices = new Uint32Array((total / 4) * 6);
  for (let q = 0; q < total / 4; q++) indices.set([0, 1, 2, 0, 2, 3].map((k) => q * 4 + k), q * 6);
  return { vertices, indices, ranges };
}

const xAt = (e: Edge, y: number) => e.x0 + ((e.x1 - e.x0) * (y - e.y0)) / (e.y1 - e.y0);

/** Divides the area enclosed by the edges into trapezoids, each as tall as its two sides allow. */
function fill(edges: Edge[], trapezoid: (left: Edge, right: Edge, low: number, high: number) => void) {
  edges.sort((a, b) => a.y0 - b.y0);
  const levels = [...new Set(edges.flatMap((e) => [e.y0, e.y1]))].sort((a, b) => a - b);
  let open = new Map<Edge, { right: Edge; from: number }>();
  let crossing: Edge[] = [];
  let next = 0;
  levels.forEach((low, i) => {
    const now: typeof open = new Map();
    const high = levels[i + 1];
    if (high !== undefined) {
      crossing = crossing.filter((e) => e.y1 > low);
      while (next < edges.length && edges[next].y0 <= low) crossing.push(edges[next++]);
      const middle = (low + high) / 2;
      crossing.sort((a, b) => xAt(a, middle) - xAt(b, middle));
      for (let k = 0; k + 1 < crossing.length; k += 2) {
        const right = crossing[k + 1];
        const before = open.get(crossing[k]);
        now.set(crossing[k], before?.right === right ? before : { right, from: low });
      }
    }
    for (const [left, side] of open) if (now.get(left) !== side) trapezoid(left, side.right, side.from, low);
    open = now;
  });
}
