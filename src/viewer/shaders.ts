import { CLEAR, MATERIAL_COUNT } from './materials';

const HEAD = `#version 300 es
precision highp float;
precision highp int;
precision highp sampler2D;
`;

/** Resolves per-structure state (opacity, highlight, exploded offset) from data textures. */
const PART = `
layout(location=0) in vec3 aPos;
layout(location=1) in uint aPart;
layout(location=2) in vec2 aOct;
layout(location=3) in uvec2 aMat;
uniform mat4 uViewProj;
uniform vec3 uOrigin;
uniform float uStep;
uniform float uExplode;
uniform sampler2D uState;
uniform sampler2D uOffset;
const vec4 CULLED = vec4(2.0, 2.0, 2.0, 1.0);
#ifdef CUT
uniform float uCut; // plane beyond which some structures are cut away
uniform vec3 uAcross; // direction in which it moves
centroid out float vKept;
#endif
ivec2 partTexel() { return ivec2(int(aPart) & 63, int(aPart) >> 6); }
/** Position with the exploded offset; w of the offset marks what the plane cuts and, in 64ths, how many steps before it the piece ends, like its section. */
vec3 place(ivec2 tc, vec3 rest) {
  vec4 offset = texelFetch(uOffset, tc, 0);
#ifdef CUT
  vKept = offset.w > 0.5 ? uCut + fract(offset.w) * 64.0 * uStep - dot(rest, uAcross) : 1.0;
#endif
  return rest + offset.xyz * uExplode;
}
`;
/** Goes first in the fragment shaders of the structures. */
const KEPT = `
#ifdef CUT
centroid in float vKept;
#define DROP_CUT if (vKept < 0.0) discard;
#else
#define DROP_CUT
#endif
`;
/** The same shader with the cutting plane. Kept apart because discarding fragments costs time on phones. */
export const withCut = (source: string) => source.replace('\n', '\n#define CUT\n');

export const SURFACE_VS = `${HEAD}${PART}
uniform int uPass; // 0 opaque, 1 translucent
out vec3 vWorld;
out vec3 vRest;
out vec3 vNormal;
out float vAo;
flat out vec4 vState;
flat out uint vMat;
flat out uint vPart;
void main() {
  ivec2 tc = partTexel();
  vec4 s = texelFetch(uState, tc, 0);
  bool opaque = s.r > 0.995;
  if (s.r < 0.004 || opaque != (uPass == 0)) { gl_Position = CULLED; return; }
  vRest = uOrigin + aPos * uStep;
  vWorld = place(tc, vRest);
  vec3 n = vec3(aOct, 1.0 - abs(aOct.x) - abs(aOct.y));
  float t = max(-n.z, 0.0);
  n.xy += mix(vec2(t), vec2(-t), greaterThanEqual(n.xy, vec2(0.0)));
  vNormal = n;
  vAo = float(aMat.y) / 255.0;
  vState = s;
  vMat = aMat.x;
  vPart = aPart;
  gl_Position = uViewProj * vec4(vWorld, 1.0);
}`;

export const SURFACE_FS = `${HEAD}${KEPT}
in vec3 vWorld;
in vec3 vRest;
in vec3 vNormal;
in float vAo;
flat in vec4 vState; // opacity, hover, selected, dimmed
flat in uint vMat;
flat in uint vPart;
uniform vec3 uEye;
uniform vec3 uKey;
uniform vec3 uFill;
uniform vec4 uPalA[${MATERIAL_COUNT}];
uniform vec2 uPalB[${MATERIAL_COUNT}];
uniform sampler2D uAxis;
uniform vec3 uAccent;
uniform float uDetail; // world size of a pixel, fades procedural detail before it aliases
uniform float uPaper; // 1 on a light background: edges darken instead of catching light
uniform int uPass;
out vec4 outColor;

float hash(vec3 p) {
  p = fract(p * 0.3183099 + vec3(0.1, 0.17, 0.13));
  p *= 17.0;
  return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
}
float noise(vec3 x) {
  vec3 i = floor(x), f = fract(x);
  f = f * f * (3.0 - 2.0 * f);
  return mix(mix(mix(hash(i), hash(i + vec3(1,0,0)), f.x), mix(hash(i + vec3(0,1,0)), hash(i + vec3(1,1,0)), f.x), f.y),
             mix(mix(hash(i + vec3(0,0,1)), hash(i + vec3(1,0,1)), f.x), mix(hash(i + vec3(0,1,1)), hash(i + vec3(1,1,1)), f.x), f.y), f.z);
}
vec3 tonemap(vec3 c) {
  c *= 0.78;
  c = (c * (2.51 * c + 0.03)) / (c * (2.43 * c + 0.59) + 0.14);
  return pow(clamp(c, 0.0, 1.0), vec3(1.0 / 2.2));
}
void main() {
  DROP_CUT
  vec3 V = normalize(uEye - vWorld);
  vec3 N = normalize(vNormal);
  if (dot(N, V) < 0.0 && !gl_FrontFacing) N = -N;
  vec4 a = uPalA[vMat];
  vec2 b = uPalB[vMat];
  vec3 albedo = a.rgb;
  float rough = a.a;

  // Slight per-structure variation keeps neighbouring structures distinguishable.
  float id = hash(vec3(float(vPart) * 0.731, float(vPart) * 0.317, 3.7));
  albedo *= vMat == 39u ? 0.985 + 0.03 * id : 0.9 + 0.2 * id;
  float lit = 1.0;

  if (b.y > 0.5) {
    if (b.y < 1.5) {
      vec4 ax = texelFetch(uAxis, ivec2(int(vPart) & 63, int(vPart) >> 6), 0);
      vec3 d = ax.xyz;
      vec3 q = vRest - d * dot(vRest, d) * 0.965;
      float fade = 1.0 - smoothstep(0.02, 0.07, uDetail);
      float f1 = noise(q * 9.0), f2 = noise(q * 26.0);
      float f = mix(0.5, f1 * 0.6 + f2 * 0.4, 0.35 + 0.65 * fade);
      albedo *= 0.8 + 0.4 * f;
      if (fade > 0.0) {
        float e = 0.012;
        vec3 g = vec3(noise((q + vec3(e,0,0)) * 26.0), noise((q + vec3(0,e,0)) * 26.0), noise((q + vec3(0,0,e)) * 26.0)) - f2;
        N = normalize(N - (g - N * dot(g, N)) * 0.55 * fade);
      }
    } else if (b.y < 2.5) {
      float m = noise(vRest * 1.7) * 0.6 + noise(vRest * 6.0) * 0.4;
      albedo *= mix(vec3(0.86, 0.8, 0.7), vec3(1.06, 1.05, 1.03), m);
    } else if (b.y < 3.5) {
      albedo *= 0.88 + 0.24 * noise(vRest * vec3(7.0, 2.0, 7.0));
    } else if (b.y < 4.5) {
      float stripe = (vRest.x + vRest.y + vRest.z) * 3.2;
      float soft = max(fwidth(stripe), 0.04);
      float band = abs(fract(stripe) - 0.5) * 2.0;
      albedo *= mix(1.0, mix(0.82, 1.05, smoothstep(0.5 - soft, 0.5 + soft, band)), 1.0 - smoothstep(0.35, 0.9, soft));
    } else {
      vec4 eye = texelFetch(uAxis, ivec2(int(vPart) & 63, int(vPart) >> 6), 0);
      vec3 q = vRest - eye.xyz;
      if (eye.w < 0.0) {
        // No light reaches the inside of the eyeball: that is why the pupil looks black.
        if (dot(N, q) < 0.0) { albedo *= 0.06; lit = 0.0; }
      } else {
        // Fibres of the iris, from the pupil to the edge: colour only, the relief is that of the model.
        float r = length(q.xy);
        vec2 d = q.xy / max(r, 1e-4);
        r /= eye.w;
        float f = noise(vec3(d * 17.0, r * 2.5)) * 0.55 + noise(vec3(d * 43.0, r * 4.0 + 7.0)) * 0.45;
        albedo *= mix(1.0, 0.45 + 1.1 * f, 1.0 - smoothstep(0.01, 0.04, uDetail));
        albedo *= 1.0 + 0.4 * (1.0 - smoothstep(0.0, 0.16, abs(r - 0.5)));
        albedo *= mix(1.0, 0.3, smoothstep(0.78, 1.0, r));
      }
    }
  }

  float sel = vState.b, hov = vState.g, dim = vState.a;
  albedo = mix(albedo, uAccent, sel * 0.56);
  float ao = (vAo * vAo * 0.55 + vAo * 0.45) * lit;

  float nl = dot(N, uKey), nv = max(dot(N, V), 0.001);
  float w = 0.18 + b.x * 0.34;
  float dif = clamp((nl + w) / (1.0 + w), 0.0, 1.0);
  dif *= 0.45 + 0.55 * dif;
  vec3 warm = mix(vec3(1.0), vec3(1.0, 0.62, 0.5), b.x * (1.0 - smoothstep(0.0, 0.55, nl)));
  vec3 key = vec3(1.0, 0.955, 0.89) * 1.95;
  float hemi = N.y * 0.5 + 0.5;
  vec3 ambient = mix(vec3(0.14, 0.115, 0.1), vec3(0.34, 0.35, 0.37), hemi) + vec3(0.42, 0.48, 0.58) * 0.42 * clamp(dot(N, uFill) * 0.6 + 0.4, 0.0, 1.0);
  vec3 c = albedo * (key * dif * warm * mix(1.0, ao, 0.45) + ambient * ao);

  vec3 H = normalize(uKey + V);
  float nh = max(dot(N, H), 0.0), al = rough * rough;
  float dn = nh * nh * (al * al - 1.0) + 1.0;
  float fr = 0.04 + 0.96 * pow(1.0 - max(dot(H, V), 0.0), 5.0);
  vec3 gloss = key * (al * al / (3.14159 * dn * dn)) * fr * 0.3 * clamp(nl, 0.0, 1.0) * ao;
  c += gloss;
  float rim = pow(1.0 - nv, 3.2);
  c += (1.0 - uPaper) * vec3(0.42, 0.52, 0.64) * rim * 0.42 * (0.35 + 0.65 * hemi) * ao * (0.5 + 0.5 * b.x);
  c *= 1.0 - uPaper * (0.12 + 0.45 * rim);

  c = mix(c, vec3(dot(c, vec3(0.3, 0.55, 0.15))) * mix(0.62, 1.1, uPaper) + 0.12 * uPaper, dim * 0.55);
  c += uAccent * (sel * (0.06 + 0.5 * rim) + hov * (0.05 + 0.4 * rim)) + c * hov * 0.28;
  c = mix(vec3(dot(c, vec3(0.27, 0.58, 0.15))), c, 0.86);
  c = tonemap(c);
  if (uPass == 0) { outColor = vec4(c, 1.0); return; }
  float o = vState.r;
  float alpha = pow(o, mix(1.7, 0.55, pow(1.0 - nv, 1.6)));
  if (vMat == ${CLEAR}u && o > 0.3) {
    // Clear as in life, with the glint of a wet surface; what lies behind the cornea keeps enough of a veil to be told once uncovered.
    vec4 eye = texelFetch(uAxis, ivec2(int(vPart) & 63, int(vPart) >> 6), 0);
    alpha *= mix(eye.w > 0.0 ? 0.1 : 0.6, 1.0, pow(1.0 - nv, 2.0));
    // Where the cornea meets the sclera it is no longer clear.
    if (eye.w > 0.0) alpha = max(alpha, 0.94 * smoothstep(0.78, 0.9, length(vRest.xy - eye.xy) / eye.w));
    c = c * alpha + tonemap(gloss) * (1.0 - alpha);
    outColor = vec4(c, alpha);
    return;
  }
  outColor = vec4(c * alpha, alpha);
}`;

export const DEPTH_FS = `${HEAD}${KEPT}
out vec4 outColor;
void main() {
  DROP_CUT
  outColor = vec4(0.0);
}`;

export const PICK_VS = `${HEAD}${PART}
uniform float uPickMin;
flat out uint vPart;
void main() {
  ivec2 tc = partTexel();
  if (texelFetch(uState, tc, 0).r < uPickMin) { gl_Position = CULLED; return; }
  vPart = aPart + 1u;
  gl_Position = uViewProj * vec4(place(tc, uOrigin + aPos * uStep), 1.0);
}`;

export const PICK_FS = `${HEAD}${KEPT}
flat in uint vPart;
out vec4 outColor;
void main() {
  DROP_CUT
  outColor = vec4(float(vPart & 255u) / 255.0, float(vPart >> 8u) / 255.0, 0.0, 1.0);
}`;

/** Draws selected (b) and hovered (g) structures into a coverage mask. */
export const MASK_VS = `${HEAD}${PART}
uniform float uLeast; // 0 also draws what is not selected, which then hides what lies behind it
flat out float vMask;
void main() {
  ivec2 tc = partTexel();
  vec4 s = texelFetch(uState, tc, 0);
  if (s.b < uLeast || s.r < 0.004) { gl_Position = CULLED; return; }
  vMask = s.b;
  gl_Position = uViewProj * vec4(place(tc, uOrigin + aPos * uStep), 1.0);
}`;

export const MASK_FS = `${HEAD}${KEPT}
flat in float vMask;
uniform vec4 uChannel;
out vec4 outColor;
void main() {
  DROP_CUT
  outColor = uChannel * vMask;
}`;

const QUAD_VS = `${HEAD}
out vec2 vUv;
void main() {
  vec2 p = vec2(float((gl_VertexID << 1) & 2), float(gl_VertexID & 2));
  vUv = p;
  gl_Position = vec4(p * 2.0 - 1.0, 0.0, 1.0);
}`;
export const FULLSCREEN_VS = QUAD_VS;

/** Horizon-style ambient occlusion from the opaque depth buffer. */
export const AO_FS = `${HEAD}
in vec2 vUv;
uniform sampler2D uDepth;
uniform vec4 uProj; // near, far, tan(fov/2)*aspect, tan(fov/2)
uniform float uRadius;
uniform vec2 uTexel;
out vec4 outColor;
// Samples snap to full-resolution texel centres: the half-resolution grid falls exactly between them.
vec3 viewPos(vec2 uv) {
  ivec2 size = textureSize(uDepth, 0);
  ivec2 p = clamp(ivec2(floor(uv * vec2(size))), ivec2(0), size - 1);
  float d = texelFetch(uDepth, p, 0).r * 2.0 - 1.0;
  float z = 2.0 * uProj.x * uProj.y / (uProj.y + uProj.x - d * (uProj.y - uProj.x));
  vec2 c = (vec2(p) + 0.5) / vec2(size);
  return vec3((c * 2.0 - 1.0) * uProj.zw * z, -z);
}
void main() {
  vec2 uv = (floor(gl_FragCoord.xy) * 2.0 + 0.5) / vec2(textureSize(uDepth, 0));
  vec3 P = viewPos(uv);
  if (-P.z > uProj.y * 0.999) { outColor = vec4(1.0, 1.0, 0.0, 1.0); return; }
  vec3 r = viewPos(uv + vec2(uTexel.x, 0.0)) - P, l = P - viewPos(uv - vec2(uTexel.x, 0.0));
  vec3 u = viewPos(uv + vec2(0.0, uTexel.y)) - P, d = P - viewPos(uv - vec2(0.0, uTexel.y));
  vec3 N = normalize(cross(abs(r.z) < abs(l.z) ? r : l, abs(u.z) < abs(d.z) ? u : d));
  float pr = uRadius / (-P.z * 2.0 * uProj.w); // radius in uv.y units
  vec2 toUv = vec2(uProj.w / uProj.z, 1.0) * pr;
  float n = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))));
  float occ = 0.0;
  const int DIRS = 5;
  const int STEPS = 4;
  for (int i = 0; i < DIRS; i++) {
    float ang = (float(i) + n) * 6.2831853 / float(DIRS);
    vec2 dir = vec2(cos(ang), sin(ang)) * toUv;
    float top = 0.12;
    for (int s = 0; s < STEPS; s++) {
      float t = (float(s) + 0.35 + 0.6 * fract(n * 7.13 + float(i) * 0.37)) / float(STEPS);
      vec3 D = viewPos(uv + dir * t * t) - P;
      float L = length(D) + 1e-5;
      float h = dot(D, N) / L;
      float fall = clamp(1.0 - L * L / (uRadius * uRadius), 0.0, 1.0);
      top = max(top, h * fall);
    }
    occ += top - 0.12;
  }
  float ao = clamp(1.0 - occ / float(DIRS) * 1.55, 0.0, 1.0);
  outColor = vec4(ao, clamp(-P.z / uProj.y, 0.0, 1.0), 0.0, 1.0);
}`;

/** Depth-aware blur; multiplied over the opaque image. */
export const AO_APPLY_FS = `${HEAD}
in vec2 vUv;
uniform sampler2D uAo;
uniform vec2 uTexel;
uniform float uSharp;
out vec4 outColor;
void main() {
  vec2 c = texture(uAo, vUv).rg;
  float sum = c.r, wsum = 1.0;
  for (int y = -2; y <= 2; y++) for (int x = -2; x <= 2; x++) {
    if (x == 0 && y == 0) continue;
    vec2 s = texture(uAo, vUv + vec2(x, y) * uTexel).rg;
    float w = exp(-abs(s.g - c.g) * uSharp) * (1.0 - 0.12 * float(abs(x) + abs(y)));
    sum += s.r * w;
    wsum += w;
  }
  float ao = sum / wsum;
  outColor = vec4(mix(vec3(0.05, 0.035, 0.04), vec3(1.0), pow(ao, 1.25)), 1.0);
}`;

export const COMPOSITE_FS = `${HEAD}
in vec2 vUv;
uniform sampler2D uColor;
uniform sampler2D uMask;
uniform vec2 uTexel;
uniform float uOutline; // width in pixels
uniform vec3 uAccentDisplay;
uniform vec3 uBgInner;
uniform vec3 uBgOuter;
uniform float uAspect;
uniform vec4 uGrid; // ruled background: spacing and width of the lines in pixels, strength of the fine and of the main ones
uniform vec3 uGridColor;
uniform float uPaper; // 1 on a light background
uniform float uThrough; // 1 marks a selection also where something hides it
out vec4 outColor;
void main() {
  vec4 c = texture(uColor, vUv);
  vec2 q = (vUv - vec2(0.5, 0.54)) * vec2(uAspect, 1.0);
  float edge0 = length(q);
  vec3 bg = mix(uBgInner, uBgOuter, smoothstep(0.05, 0.85, edge0));
  vec2 fine = step(mod(gl_FragCoord.xy, uGrid.x), vec2(uGrid.y));
  vec2 bold = step(mod(gl_FragCoord.xy, uGrid.x * 5.0), vec2(uGrid.y));
  bg = mix(bg, uGridColor, max(max(fine.x, fine.y) * uGrid.z, max(bold.x, bold.y) * uGrid.w));
  // The rules fade toward the edges of a dark stage, which lifts the body from them.
  bg *= 1.0 - (1.0 - uPaper) * 0.3 * smoothstep(0.6, 1.15, edge0);
  vec3 col = c.rgb + bg * (1.0 - c.a);
  vec2 m = texture(uMask, vUv).rg;
  float around = 0.0;
  float solid = 0.0;
  for (int i = 0; i < 12; i++) {
    float a = float(i) * 0.5235988;
    vec2 d = vec2(cos(a), sin(a)) * uTexel;
    vec2 near = texture(uMask, vUv + d * uOutline).rg;
    around = max(around, mix(near.g, near.r, uThrough));
    if (uPaper > 0.5) solid = max(solid, texture(uColor, vUv + d * uGrid.y).a);
  }
  // Pale bones would melt into the paper without a contour.
  col = mix(col, vec3(0.16, 0.17, 0.17), clamp(solid - c.a, 0.0, 1.0) * 0.62);
  float edge = clamp(around - mix(m.g, m.r, uThrough), 0.0, 1.0);
  float hidden = clamp(m.r - m.g, 0.0, 1.0) * uThrough;
  col = mix(col, uAccentDisplay, hidden * 0.3);
  col = mix(col, uAccentDisplay, edge * 0.95);
  float n = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))));
  outColor = vec4(col + (n - 0.5) / 255.0, 1.0);
}`;
