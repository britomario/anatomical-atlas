import type { LayerId } from '../data/types';

/** Interface swatches, matched to the tissue colours used on the body. */
export const LAYER_COLOR: Record<LayerId, string> = {
  skin: '#c79a80',
  fascia: '#cfc6b4',
  'muscle-s': '#b04a3f',
  'muscle-d': '#7f302a',
  bone: '#e4d9bd',
  joint: '#b9c7c6',
  cns: '#d6a99b',
  'brain-in': '#d6a99b',
  nerve: '#e0bd52',
  sense: '#9fb7c9',
  artery: '#c93d34',
  vein: '#4e74b0',
  heart: '#a13c36',
  'heart-in': '#a13c36',
  'leg-in': '#b04a3f',
  'thigh-in': '#b04a3f',
  'femur-in': '#e4d9bd',
  lymph: '#7fae6b',
  digestive: '#cf8f77',
  respiratory: '#d39a98',
  urinary: '#a65a45',
  repro: '#cd9a86',
  endocrine: '#c08a52',
};
