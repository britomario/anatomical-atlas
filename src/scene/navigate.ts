import { app, enter, select, type SelectOptions } from '../state/app';
import type { Scene } from './scene';

/** The live 3D view, absent while loading or when the browser has no WebGL 2. */
export const stage: { scene: Scene | null; frames: Set<() => void> } = { scene: null, frames: new Set() };

/** Selects from a list, link or search result and turns the body towards it. */
export function go(target: string, options: SelectOptions = {}) {
  select(target, options);
  if (app.get().selection === target) stage.scene?.frame(target);
}

/** Goes into an organ, to one of its parts when given. */
export function explore(organ: string, target: string | null = null) {
  enter(organ, target);
  if (target && app.get().selection === target) stage.scene?.frame(target);
}

export const preview = (target: string | null) => stage.scene?.highlight(target);
