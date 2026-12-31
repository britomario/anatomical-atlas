/**
 * Downloads and decodes one geometry layer off the main thread.
 * Input layout: header (3×u32), delta-coded position byte planes, octahedral normal planes,
 * material and occlusion planes, then varint high-watermark index codes. See pipeline/pack.py.
 */
export interface DecodeRequest {
  id: number;
  url: string;
  bytes: number;
  /** [vertexOffset, vertexCount, partIndex] triples. */
  ranges: Uint32Array;
}
export type DecodeMessage =
  | { id: number; type: 'progress'; loaded: number }
  | { id: number; type: 'done'; vertices: ArrayBuffer; indices: Uint32Array<ArrayBuffer> }
  | { id: number; type: 'error'; message: string };

const post = (m: DecodeMessage, transfer: Transferable[] = []) =>
  (self as unknown as { postMessage(m: unknown, t: Transferable[]): void }).postMessage(m, transfer);

self.onmessage = async (e: MessageEvent<DecodeRequest>) => {
  const { id, url, ranges } = e.data;
  try {
    const res = await fetch(url);
    if (!res.ok || !res.body) throw new Error(`${res.status} ${url}`);
    let loaded = 0;
    const counted = res.body.pipeThrough(
      new TransformStream<Uint8Array<ArrayBuffer>, Uint8Array<ArrayBuffer>>({
        transform(chunk, ctl) {
          loaded += chunk.byteLength;
          post({ id, type: 'progress', loaded });
          ctl.enqueue(chunk);
        },
      }),
    );
    const buf = await new Response(counted.pipeThrough(new DecompressionStream('gzip'))).arrayBuffer();
    const { vertices, indices } = decode(buf, ranges);
    post({ id, type: 'done', vertices, indices }, [vertices, indices.buffer]);
  } catch (err) {
    post({ id, type: 'error', message: String(err) });
  }
};

function decode(buf: ArrayBuffer, ranges: Uint32Array) {
  const [nv, ni, nc] = new Uint32Array(buf, 0, 3);
  const src = new Uint8Array(buf, 12);
  const vertices = new ArrayBuffer(nv * 12);
  const u16 = new Uint16Array(vertices);
  const u8 = new Uint8Array(vertices);
  let p = 0;
  for (let axis = 0; axis < 3; axis++) {
    const lo = p;
    const hi = p + nv;
    let acc = 0;
    for (let i = 0, o = axis; i < nv; i++, o += 6) {
      const z = src[lo + i] | (src[hi + i] << 8);
      acc = (acc + ((z >>> 1) ^ -(z & 1))) & 0xffff;
      u16[o] = acc;
    }
    p += nv * 2;
  }
  for (let c = 8; c < 10; c++) {
    let acc = 0;
    for (let i = 0, o = c; i < nv; i++, o += 12) {
      acc = (acc + src[p + i]) & 0xff;
      u8[o] = acc;
    }
    p += nv;
  }
  for (let c = 10; c < 12; c++) {
    for (let i = 0, o = c; i < nv; i++, o += 12) u8[o] = src[p + i];
    p += nv;
  }
  for (let r = 0; r < ranges.length; r += 3) {
    const end = ranges[r] + ranges[r + 1];
    for (let v = ranges[r]; v < end; v++) u16[v * 6 + 3] = ranges[r + 2];
  }
  const indices = new Uint32Array(ni);
  const end = p + nc;
  let hw = 0;
  for (let i = 0; p < end; i++) {
    let b = src[p++];
    let code = b & 0x7f;
    for (let s = 7; b & 0x80; s += 7) {
      b = src[p++];
      code |= (b & 0x7f) << s;
    }
    indices[i] = hw - code;
    if (code === 0) hw++;
  }
  return { vertices, indices };
}
