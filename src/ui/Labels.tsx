import { useEffect, useRef, useState } from 'preact/hooks';
import { INTERIORS, schemeOf } from '../data/interior';
import type { Lang, Side } from '../data/types';
import { useI18n } from '../i18n';
import { compact, measureInsets } from '../scene/insets';
import { stage } from '../scene/navigate';
import { app, select } from '../state/app';
import { useStore } from '../state/store';

interface Label { id: string; side: Side; column: 'left' | 'right'; lines: string[]; half: number; x: number; y: number; ax: number; ay: number }

const ABBREVIATIONS: Record<Lang, [RegExp, string][]> = {
  pt: [[/^Músculo /, 'M. '], [/^Artéria /, 'A. '], [/^Veia /, 'V. '], [/^Nervo /, 'N. '], [/^Ligamento /, 'Lig. ']],
  en: [[/ muscle$/, ''], [/ artery$/, ' a.'], [/ vein$/, ' v.'], [/ nerve$/, ' n.'], [/ ligament$/, ' lig.']],
};
const shorten = (name: string, lang: Lang) => ABBREVIATIONS[lang].reduce((n, [from, to]) => n.replace(from, to), name);

const LINE = 17.5;
const GAP = 9;
const SETTLE = 150;
const pen = document.createElement('canvas').getContext('2d')!;
const font = () => `${compact.matches ? 12 : 13.5}px "Atlas Serif"`;

/** Breaks a name into even lines that fit a column of the given width. */
function breakLines(text: string, width: number): string[] {
  const fill = (limit: number) =>
    text.split(' ').reduce<string[]>((lines, word) => {
      const longer = `${lines.at(-1)} ${word}`;
      if (lines.length && pen.measureText(longer).width <= limit) lines[lines.length - 1] = longer;
      else lines.push(word);
      return lines;
    }, []);
  let lines = fill(width);
  for (let w = width - 8; w > 40; w -= 8) {
    const even = fill(w);
    if (even.length > lines.length) break;
    lines = even;
  }
  return lines;
}

/** Plate-style names with leader lines, placed whenever the body stops moving. */
export function Labels() {
  const { lang, t, tx } = useI18n();
  const atlas = useStore(app, (s) => s.atlas)!;
  const [labels, setLabels] = useState<Label[]>([]);
  const [steady, setSteady] = useState(false);
  const timer = useRef(0);

  useEffect(() => {
    const layout = () => {
      const { scene } = stage;
      if (!scene) return;
      const { viewer } = scene;
      const { width, height } = viewer.camera;
      const inset = measureInsets();
      const free = { left: inset.left + 14, right: width - inset.right - 14, top: inset.top + 8, bottom: height - inset.bottom - 8 };
      const textWidth = Math.round(Math.min(236, Math.max(104, (free.right - free.left) * 0.28)));
      pen.font = font();
      // In a section cut across the nerves are mere points: they are looked for on a finer grid.
      const { inside } = app.get();
      const fine = !!inside && INTERIORS[inside].axis === 1;
      const units = new Map<string, { id: string; side: Side; count: number; least: number; best: number; x: number; y: number }>();
      let min = Infinity;
      let max = -Infinity;
      for (const [part, seen] of viewer.survey(fine ? 480 : 240)) {
        const p = atlas.parts[part];
        if (seen.x > free.left && seen.x < free.right) {
          min = Math.min(min, seen.x);
          max = Math.max(max, seen.x);
        }
        if (seen.x < free.left || seen.x > free.right || seen.y < free.top || seen.y > free.bottom) continue;
        const id = scene.pickUnit(part);
        const key = `${id}/${p.side}`;
        const u = units.get(key) ?? { id, side: p.side, count: 0, least: !fine ? 5 : viewer.parts[part].thin ? 1 : 20, best: 0, x: 0, y: 0 };
        u.count += seen.count;
        if (seen.count > u.best) Object.assign(u, { best: seen.count, x: seen.x, y: seen.y });
        units.set(key, u);
      }
      const middle = (min + max) / 2;
      const edge = { left: Math.max(free.left + textWidth, min - 34), right: Math.min(free.right - textWidth, max + 34) };
      const rows = compact.matches ? 9 : 16;
      const columns: Record<Label['column'], Label[]> = { left: [], right: [] };
      const taken = { left: 0, right: 0 };
      const used = new Set<string>();
      for (const u of [...units.values()].sort((a, b) => b.count - a.count)) {
        // What lies behind the names themselves cannot be pointed at, and the open organ needs no name of its own.
        if (used.has(u.id) || u.id === inside || u.count < u.least || u.x < edge.left + 16 || u.x > edge.right - 16) continue;
        const column = u.x < middle ? 'left' : 'right';
        const s = atlas.structures.get(u.id)!;
        const lines = breakLines(shorten(tx(s.name), lang) + (schemeOf(s) === 'schematic' ? ` (${t('scheme.short')})` : ''), textWidth);
        const tall = lines.length * LINE + GAP;
        // Some air is left so that every name can stay near its structure.
        if (columns[column].length >= rows || taken[column] + tall > (free.bottom - free.top) * 0.8) continue;
        taken[column] += tall;
        used.add(u.id);
        columns[column].push({ id: u.id, side: u.side, column, lines, half: tall / 2, x: 0, y: u.y, ax: u.x, ay: u.y });
      }
      for (const column of ['left', 'right'] as const) {
        const list = columns[column].sort((a, b) => a.ay - b.ay);
        // Push apart from the top, then back up from the bottom edge.
        list.forEach((l, i) => {
          l.x = edge[column];
          l.y = Math.max(l.y, l.half + (i ? list[i - 1].y + list[i - 1].half : free.top));
        });
        for (let i = list.length - 1; i >= 0; i--) list[i].y = Math.min(list[i].y, (i === list.length - 1 ? free.bottom : list[i + 1].y - list[i + 1].half) - list[i].half);
      }
      setLabels([...columns.left, ...columns.right]);
      setSteady(true);
    };
    const moved = () => {
      setSteady(false);
      clearTimeout(timer.current);
      timer.current = window.setTimeout(layout, SETTLE);
    };
    stage.frames.add(moved);
    // Names are measured before they are drawn, so the typeface has to be there first.
    document.fonts.load(font()).then(moved);
    return () => {
      stage.frames.delete(moved);
      clearTimeout(timer.current);
    };
  }, [atlas, lang]);

  return (
    <div class={`labels${steady ? ' steady' : ''}`} aria-hidden="true">
      <svg>
        {labels.map((l) => {
          const knee = l.x + (l.column === 'left' ? 16 : -16);
          const line = `M${l.x + (l.column === 'left' ? 5 : -5)} ${l.y}H${knee}L${l.ax} ${l.ay}`;
          return (
            <g key={`${l.id}/${l.side}`}>
              <path class="halo" d={line} />
              <path d={line} />
              <circle cx={l.ax} cy={l.ay} r="2.1" />
            </g>
          );
        })}
      </svg>
      {labels.map((l) => (
        <button
          key={`${l.id}/${l.side}`}
          type="button"
          tabIndex={-1}
          class={`label label-${l.column}`}
          style={{ left: `${l.x}px`, top: `${l.y}px` }}
          onClick={() => select(l.id, { side: l.side === 'M' ? null : l.side, onBody: true })}
        >
          {l.lines.map((line) => <span key={line}>{line}</span>)}
        </button>
      ))}
    </div>
  );
}
