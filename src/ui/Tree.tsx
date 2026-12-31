import { useEffect, useMemo, useRef, useState } from 'preact/hooks';
import { goesWith, type TreeNode } from '../data/atlas';
import { useI18n, type MessageKey } from '../i18n';
import { go, preview, stage } from '../scene/navigate';
import { app, toggleExpanded } from '../state/app';
import { useStore } from '../state/store';
import { Icon } from './icons';
import { Only } from './Only';

interface Row { node: TreeNode; depth: number; position: number; siblings: number; region: string | null }

const regionOf = (node: TreeNode, inherited: string | null) => (node.target?.startsWith('region:') ? node.target.slice(7) : inherited);

function flatten(nodes: TreeNode[], open: ReadonlySet<string>, depth = 0, region: string | null = null, out: Row[] = []) {
  nodes.forEach((node, i) => {
    const own = regionOf(node, region);
    out.push({ node, depth, position: i + 1, siblings: nodes.length, region: own });
    if (node.children.length && open.has(node.key)) flatten(node.children, open, depth + 1, own, out);
  });
  return out;
}

/** Keys of the nodes leading to a target, starting with the region it was reached through. */
function pathTo(nodes: TreeNode[], target: string, region: string | null): string[] | null {
  const walk = (list: TreeNode[], here: string | null): string[] | null => {
    for (const n of list) {
      const own = regionOf(n, here);
      if (n.target === target && (!region || own === region)) return [n.key];
      const below = walk(n.children, own);
      if (below) return [n.key, ...below];
    }
    return null;
  };
  return walk(nodes, null);
}

export function Tree({ nodes, label }: { nodes: TreeNode[]; label: string }) {
  const { t, tx } = useI18n();
  const expanded = useStore(app, (s) => s.expanded);
  const selection = useStore(app, (s) => s.selection);
  const viaRegion = useStore(app, (s) => s.viaRegion);
  const sex = useStore(app, (s) => s.sex);
  const atlas = useStore(app, (s) => s.atlas)!;
  const rows = useMemo(() => flatten(nodes, expanded), [nodes, expanded]);
  const [active, setActive] = useState<string | null>(null);
  const list = useRef<HTMLDivElement>(null);
  const typed = useRef({ text: '', at: 0 });
  const nameOf = (n: TreeNode) => (n.name ? tx(n.name) : t(`category.${n.category!}` as MessageKey));

  // Reveal the current selection in the tree, wherever it was picked.
  const [current, setCurrent] = useState<string | null>(null);
  useEffect(() => {
    if (!selection) {
      setCurrent(null);
      return;
    }
    const structure = atlas.structures.get(selection);
    const home = viaRegion ?? (structure ? atlas.regionsOf(structure)[0] : null) ?? null;
    const path = pathTo(nodes, selection, home) ?? pathTo(nodes, selection, null);
    setCurrent(path?.at(-1) ?? null);
    if (!path) return;
    const next = new Set(app.get().expanded);
    for (const key of path.slice(0, -1)) next.add(key);
    if (next.size !== app.get().expanded.size) app.set({ expanded: next });
    setActive(path.at(-1)!);
  }, [selection, viaRegion, nodes]);
  const visible = current !== null && rows.some((r) => r.node.key === current);
  useEffect(() => {
    if (visible) list.current?.querySelector(`[data-key="${CSS.escape(current!)}"]`)?.scrollIntoView({ block: 'nearest' });
  }, [current, visible]);

  const focusRow = (key: string) => {
    setActive(key);
    list.current?.querySelector<HTMLElement>(`[data-key="${CSS.escape(key)}"]`)?.focus();
  };
  const choose = (row: Row) => {
    const { node } = row;
    setActive(node.key);
    if (!node.target) {
      toggleExpanded(node.key);
      return;
    }
    if (node.children.length) toggleExpanded(node.key, node.key !== current || !expanded.has(node.key));
    if (node.key !== current) {
      const inRegion = row.region && !node.target.includes(':') && atlas.regions.has(row.region) ? row.region : null;
      go(node.target, { viaRegion: inRegion });
    } else stage.scene?.frame(node.target);
  };

  const onKeyDown = (e: KeyboardEvent) => {
    const at = rows.findIndex((r) => r.node.key === active);
    const row = rows[at];
    if (!row) return;
    const open = expanded.has(row.node.key);
    let to: number | null = null;
    if (e.key === 'ArrowDown') to = Math.min(rows.length - 1, at + 1);
    else if (e.key === 'ArrowUp') to = Math.max(0, at - 1);
    else if (e.key === 'Home') to = 0;
    else if (e.key === 'End') to = rows.length - 1;
    else if (e.key === 'ArrowRight') {
      if (row.node.children.length && !open) toggleExpanded(row.node.key, true);
      else if (row.node.children.length) to = at + 1;
    } else if (e.key === 'ArrowLeft') {
      if (open && row.node.children.length) toggleExpanded(row.node.key, false);
      else for (let i = at - 1; i >= 0; i--) if (rows[i].depth < row.depth) {
        to = i;
        break;
      }
    } else if (e.key === 'Enter' || e.key === ' ') choose(row);
    else if (e.key.length === 1 && !e.metaKey && !e.ctrlKey && !e.altKey && e.key !== '/') {
      const now = performance.now();
      typed.current = { text: (now - typed.current.at < 700 ? typed.current.text : '') + e.key.toLowerCase(), at: now };
      const order = [...rows.keys()].map((i) => (at + (typed.current.text.length > 1 ? 0 : 1) + i) % rows.length);
      to = order.find((i) => nameOf(rows[i].node).toLowerCase().startsWith(typed.current.text)) ?? null;
    } else return;
    e.preventDefault();
    if (to !== null) focusRow(rows[to].node.key);
  };

  const focusable = rows.some((r) => r.node.key === active) ? active : rows[0]?.node.key;
  return (
    <div class="tree" role="tree" aria-label={label} ref={list} onKeyDown={onKeyDown} onMouseLeave={() => preview(null)}>
      {rows.map((row) => {
        const { node, depth } = row;
        const open = expanded.has(node.key);
        const structure = node.target ? atlas.structures.get(node.target) : undefined;
        const pending = structure?.review === 'in-review' && !structure.textFrom && structure.own.length > 0;
        const out = structure && !goesWith(structure, sex) ? structure.sex! : null;
        const kind = depth === 0 ? 'root' : node.target?.startsWith('region:') ? 'region' : node.category ? 'category' : 'item';
        return (
          <div
            key={node.key}
            data-key={node.key}
            class={`row row-${kind}`}
            role="treeitem"
            aria-label={[nameOf(node), pending && t('status.in-review'), out && t(`only.${out}`)].filter(Boolean).join(', ')}
            aria-level={depth + 1}
            aria-posinset={row.position}
            aria-setsize={row.siblings}
            aria-expanded={node.children.length ? open : undefined}
            aria-selected={node.key === current}
            tabIndex={node.key === focusable ? 0 : -1}
            style={{ '--depth': depth }}
            onClick={() => choose(row)}
            onFocus={() => {
              setActive(node.key);
              preview(node.target);
            }}
            onBlur={() => preview(null)}
            onMouseEnter={() => preview(node.target)}
          >
            <span
              class={`twist${node.children.length ? '' : ' leaf'}`}
              onClick={(e) => {
                if (!node.children.length) return;
                e.stopPropagation();
                setActive(node.key);
                toggleExpanded(node.key);
              }}
            >
              {node.children.length > 0 && <Icon name="chevron" size={12} />}
            </span>
            <span class="row-name">{nameOf(node)}</span>
            {pending && <span class="dot" title={t('status.in-review')} />}
            {out ? <Only sex={out} /> : node.children.length > 0 && <span class="count">{node.count[sex]}</span>}
          </div>
        );
      })}
    </div>
  );
}
