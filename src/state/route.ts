import { INTERIORS, isWithin, ORGANS } from '../data/interior';
import { stage } from '../scene/navigate';
import { app, enter, leave, select, type AppState } from './app';

/** What can be explored from within has a short address of its own even when it is a region: #/leg. */
const short = (target: string) => ORGANS.find((id) => INTERIORS[id].whole === target) ?? target;

/** #/structure-id, #/structure-id/L, #/region:arm, #/leg, #/heart/inside, #/brain/inside/structure-id, #/about */
function hashOf(s: AppState): string {
  if (s.about) return '#/about';
  if (s.inside) return `#/${s.inside}/inside${s.selection && s.selection !== s.inside ? `/${s.selection}` : ''}`;
  return s.selection ? `#/${short(s.selection)}${s.side ? `/${s.side}` : ''}` : '#/';
}

function open(hash: string, first = false) {
  const [name = '', second, part] = hash.replace(/^#\/?/, '').replace(/%3A/i, ':').split('/');
  if (name === 'about') {
    app.set({ about: true });
    return;
  }
  app.set({ about: false });
  const { atlas, inside, selection } = app.get();
  if (name in INTERIORS && second === 'inside') {
    const known = part && isWithin(atlas!, name, part) ? part : null;
    if (inside !== name) enter(name, known);
    else select(known);
    // There is no earlier view to go back to when the page starts here.
    if (first) app.set({ outside: null });
    else if (inside || known) known ? stage.scene?.frame(known) : stage.scene?.home();
    return;
  }
  if (inside) leave();
  const target = INTERIORS[name]?.whole ?? name;
  if (!target) select(null);
  else if (target !== (inside ? app.get().selection : selection)) {
    select(target, { side: second === 'L' || second === 'R' ? second : null });
    stage.scene?.frame(target);
  }
}

const stepBack = (): string | null => history.state?.back ?? null;
/** What a step back from the next address returns to. */
const leftBehind = ({ selection, inside }: AppState) => selection ?? (inside && INTERIORS[inside].whole);

/** Keeps the address bar and the selection in step, so every structure has its own link. */
export function startRouting() {
  if (!history.state) history.replaceState({ back: null }, '');
  open(location.hash, true);
  app.set({ back: stepBack() });
  window.addEventListener('hashchange', () => {
    // An address typed by hand or followed from a link starts an entry of its own.
    if (!history.state) history.replaceState({ back: leftBehind(app.get()) }, '');
    if (location.hash !== hashOf(app.get())) open(location.hash);
    app.set({ back: stepBack() });
  });
  app.subscribe((s, prev) => {
    if (s.selection === prev.selection && s.side === prev.side && s.about === prev.about && s.inside === prev.inside) return;
    const next = hashOf(s);
    if (next === (location.hash || '#/')) return;
    if (s.selection !== prev.selection || s.inside !== prev.inside) history.pushState({ back: leftBehind(prev) }, '', next);
    else if (s.about !== prev.about) history.pushState(history.state, '', next);
    else history.replaceState(history.state, '', next);
    app.set({ back: stepBack() });
  });
}
