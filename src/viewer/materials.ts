/**
 * Tissue palette. The order is the material code written into the geometry
 * by the pipeline (pipeline/layers.py), so entries must not be reordered.
 */
interface Tissue {
  /** sRGB base colour. */
  color: string;
  rough: number;
  /** Subsurface softness, 0 (bone, enamel) to 1 (soft tissue). */
  sss: number;
  /** Procedural detail: 0 none, 1 muscle fibre, 2 bone grain, 3 fascia weave, 4 hatching of what is only drawn as a scheme, 5 iris and retina. */
  pattern: number;
}
const t = (color: string, rough: number, sss: number, pattern = 0): Tissue => ({ color, rough, sss, pattern });

const TISSUES: Tissue[] = [
  /* bone        */ t('#e2d5b8', 0.62, 0.15, 2),
  /* cartilage   */ t('#c3d2d6', 0.42, 0.45),
  /* suture      */ t('#c9b48e', 0.7, 0.15, 2),
  /* enamel      */ t('#f3eee0', 0.22, 0.2),
  /* root        */ t('#dcc79d', 0.6, 0.2),
  /* muscle      */ t('#93332c', 0.52, 0.7, 1),
  /* tendon      */ t('#d8cab2', 0.4, 0.4, 1),
  /* fascia      */ t('#cfc6bb', 0.5, 0.45, 3),
  /* ligament    */ t('#d3cbb0', 0.48, 0.35, 1),
  /* capsule     */ t('#c4c3b2', 0.5, 0.4),
  /* artery      */ t('#c5352d', 0.36, 0.5),
  /* vein        */ t('#3c64a6', 0.38, 0.45),
  /* partery     */ t('#5478b4', 0.38, 0.45),
  /* pvein       */ t('#c4503f', 0.38, 0.5),
  /* myocardium  */ t('#8f302c', 0.4, 0.7, 1),
  /* valve       */ t('#e0d5c4', 0.45, 0.4),
  /* nerve       */ t('#e6c04c', 0.42, 0.4),
  /* cortex      */ t('#cfa79b', 0.48, 0.6),
  /* white       */ t('#e6dccb', 0.5, 0.5),
  /* nucleus     */ t('#b08594', 0.5, 0.5),
  /* cerebellum  */ t('#c29a93', 0.5, 0.6),
  /* brainstem   */ t('#d9c2ab', 0.5, 0.5),
  /* csf         */ t('#6fa3bd', 0.25, 0.7),
  /* dura        */ t('#b9adab', 0.55, 0.45, 3),
  /* sclera      */ t('#efe9e0', 0.25, 0.4),
  /* clear       */ t('#a9c6cf', 0.12, 0.5),
  /* iris        */ t('#5f7c80', 0.35, 0.3, 5),
  /* gland       */ t('#cf9a6c', 0.48, 0.6),
  /* mucosa      */ t('#cf8379', 0.36, 0.7),
  /* intestine   */ t('#d79c88', 0.36, 0.7),
  /* liver       */ t('#6f2b22', 0.32, 0.55),
  /* kidney      */ t('#7e342c', 0.34, 0.55),
  /* spleen      */ t('#66293a', 0.36, 0.55),
  /* lung        */ t('#c98a88', 0.5, 0.75),
  /* airway      */ t('#cfc9bd', 0.45, 0.4),
  /* bile        */ t('#6f8a4c', 0.34, 0.5),
  /* bladder     */ t('#cfa36f', 0.38, 0.6),
  /* peritoneum  */ t('#e0c07c', 0.45, 0.65),
  /* lymph       */ t('#79a866', 0.42, 0.55),
  /* skin        */ t('#bd8f72', 0.55, 0.85),
  /* nail        */ t('#dfb8a6', 0.3, 0.5),
  /* gonad       */ t('#d3b19b', 0.42, 0.6),
  /* uterus      */ t('#c0706c', 0.4, 0.7),
  /* stomach     */ t('#cd8b78', 0.36, 0.7),
  /* pancreas    */ t('#d6a978', 0.48, 0.6),
  /* fat         */ t('#e2c87f', 0.45, 0.65),
  /* pleura      */ t('#c9b9bd', 0.35, 0.5),
  /* tongue      */ t('#c0665f', 0.42, 0.75),
  /* erectile    */ t('#b9716a', 0.45, 0.7),
  /* cut muscle  */ t('#a8453d', 0.62, 0.5),
  /* conduction, as a scheme  */ t('#c8e060', 0.4, 0.3, 4),
  /* valve, as a scheme       */ t('#e0d5c4', 0.45, 0.4, 4),
  /* myocardium, as a scheme  */ t('#8f302c', 0.4, 0.7, 4),
  /* nerve, as a scheme       */ t('#e6c04c', 0.42, 0.4, 4),
  /* pericardium, as a scheme */ t('#c9b9bd', 0.45, 0.5, 4),
  /* artery, as a scheme      */ t('#c5352d', 0.36, 0.5, 4),
  /* thalamus and hypothalamus  */ t('#c98f63', 0.5, 0.5),
  /* caudate nucleus, putamen   */ t('#94709a', 0.5, 0.5),
  /* globus pallidus            */ t('#bd93ae', 0.5, 0.5),
  /* amygdaloid body            */ t('#7c76a6', 0.5, 0.5),
  /* hippocampus                */ t('#a7a45f', 0.5, 0.5),
  /* cingulate, parahippocampal */ t('#cdb27c', 0.48, 0.6),
  /* corpus callosum            */ t('#f0e8d2', 0.5, 0.45),
  /* fornix                     */ t('#dcc173', 0.5, 0.45),
  /* internal capsule           */ t('#c3d0c4', 0.5, 0.45),
  /* vermis                     */ t('#a86a63', 0.5, 0.6),
  /* choroid plexus             */ t('#c4574c', 0.4, 0.6),
  /* red nucleus                */ t('#b04a40', 0.5, 0.5),
  /* claustrum, as a scheme           */ t('#94709a', 0.5, 0.5, 4),
  /* outer capsules, as a scheme      */ t('#dfe3d2', 0.5, 0.45, 4),
  /* subthalamic nucleus, as a scheme */ t('#c98f63', 0.5, 0.5, 4),
  /* dentate gyrus, as a scheme       */ t('#c3bd5c', 0.5, 0.5, 4),
  /* dentate nucleus, as a scheme     */ t('#8d5a7c', 0.5, 0.5, 4),
  /* cerebellar peduncle, as a scheme */ t('#d6c08f', 0.5, 0.5, 4),
  /* cingulate gyrus, as a scheme     */ t('#cdb27c', 0.48, 0.6, 4),
  /* cerebellar peduncle              */ t('#d6c08f', 0.5, 0.5),
  /* cut cortex                       */ t('#b78d81', 0.62, 0.5),
  /* cut white matter                 */ t('#cbbd9d', 0.62, 0.4),
  /* cut cerebellar cortex            */ t('#a57870', 0.62, 0.5),
  /* cut brainstem                    */ t('#bd9d79', 0.62, 0.45),
  /* cut corpus callosum              */ t('#e2d5b3', 0.62, 0.4),
  /* muscle of each compartment of the leg: anterior, lateral, posterior superficial, posterior deep */
  t('#4a6a4c', 0.52, 0.5, 1), t('#3f6f92', 0.52, 0.5, 1), t('#6b3f5a', 0.52, 0.5, 1), t('#b07c40', 0.52, 0.5, 1),
  /* the same, cut */
  t('#365e3b', 0.62, 0.5), t('#2a6698', 0.62, 0.5), t('#61294d', 0.62, 0.5), t('#c06d23', 0.62, 0.5),
  /* cut bone    */ t('#d9caa6', 0.62, 0.2),
  /* cut artery  */ t('#ab1a12', 0.5, 0.4),
  /* cut artery, as a scheme  */ t('#ab1a12', 0.5, 0.4, 4),
  /* layers of the femur, as schemes but for the area of the cartilage: periosteum, articular cartilage, inner wall of the compact bone */
  t('#b0607f', 0.5, 0.5), t('#86b6cf', 0.42, 0.45), t('#d9caa6', 0.62, 0.2, 4),
  /* spongy bone, epiphysial line, endosteum, yellow marrow */
  t('#b97a58', 0.62, 0.3, 4), t('#356f96', 0.5, 0.4), t('#983a50', 0.5, 0.5), t('#e0b23c', 0.45, 0.6, 4),
];

const toLinear = (c: number) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
export function hexToLinear(hex: string): [number, number, number] {
  const n = parseInt(hex.slice(1), 16);
  return [toLinear((n >> 16) / 255), toLinear(((n >> 8) & 255) / 255), toLinear((n & 255) / 255)];
}

export const MATERIAL_COUNT = TISSUES.length;
/** Transparent media of the eye: cornea, chamber, lens and vitreous body. */
export const CLEAR = 25;
/** What the solid section of a tissue is painted with: cut muscle for the myocardium, the pericardium without its hatching, darker shades for the great masses of the brain. */
export const CUT_FACE: Record<number, number> = { 14: 49, 52: 49, 54: 46 };
for (let own = 56; own < 76; own++) CUT_FACE[own] = own;
// Pieces that the atlas completed are cut as one.
Object.assign(CUT_FACE, { 17: 76, 18: 77, 20: 78, 21: 79, 22: 22, 27: 27, 62: 80, 73: 75, 74: 61 });
// The leg: bone, membrane, septa, arteries, nerves and the muscles by compartment.
Object.assign(CUT_FACE, { 0: 89, 7: 7, 8: 8, 10: 90, 16: 16, 55: 91, 81: 85, 82: 86, 83: 87, 84: 88 });
// The layers of the femur.
for (let own = 92; own < 99; own++) CUT_FACE[own] = own;
/** rgb = linear albedo, a = roughness. */
export const PALETTE_A = new Float32Array(TISSUES.flatMap((m) => [...hexToLinear(m.color), m.rough]));
/** x = subsurface, y = pattern. */
export const PALETTE_B = new Float32Array(TISSUES.flatMap((m) => [m.sss, m.pattern]));
