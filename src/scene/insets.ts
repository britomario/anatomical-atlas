import type { Insets } from '../viewer/camera';

/** Same condition as the mobile block of styles.css: narrow screens and phones on their side. */
export const compact = matchMedia('(max-width: 860px), (max-width: 960px) and (max-height: 500px)');

/** Area covered by the panels, read from their layout so that the body stays centred in what is left. */
export function measureInsets(): Insets {
  const out: Insets = { left: 0, right: 0, top: 0, bottom: 0 };
  const { innerWidth: w, innerHeight: h } = window;
  for (const el of document.querySelectorAll<HTMLElement>('[data-dock]')) {
    const edge = (compact.matches && el.dataset.dockCompact) || el.dataset.dock;
    if (!el.offsetWidth || edge === 'none') continue;
    if (edge === 'left') out.left = Math.max(out.left, el.offsetLeft + el.offsetWidth);
    else if (edge === 'right') out.right = Math.max(out.right, w - el.offsetLeft);
    else if (edge === 'top') out.top = Math.max(out.top, el.offsetTop + el.offsetHeight);
    else out.bottom = Math.max(out.bottom, h - el.offsetTop);
  }
  return out;
}
