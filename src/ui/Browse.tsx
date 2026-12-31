import { useEffect, useMemo, useRef, useState } from 'preact/hooks';
import { countOf, fold, goesWith, SPLIT, type Hit } from '../data/atlas';
import { INTERIORS, ORGANS, partCount } from '../data/interior';
import { useI18n } from '../i18n';
import { go, preview } from '../scene/navigate';
import { app, setRecent, type BrowseTab } from '../state/app';
import { useStore } from '../state/store';
import { Icon } from './icons';
import { Door } from './Interior';
import { Layers } from './Layers';
import { Only } from './Only';
import { Tree } from './Tree';

const TABS: BrowseTab[] = ['lab', 'regions', 'systems', 'layers', 'recent'];
/** Rows drawn at once; a longer list calls for a filter. */
const SHOWN = 60;

/** Marks the searched words inside a name, ignoring accents. */
function Marked({ text, query }: { text: string; query: string }) {
  const folded = fold(text);
  if (folded.length !== text.length) return <>{text}</>;
  const marks = new Array<boolean>(text.length).fill(false);
  for (const word of fold(query).split(/\s+/).filter(Boolean)) {
    const at = folded.search(new RegExp(`(^|[^a-z0-9])${word.replace(/[^a-z0-9]/g, '\\$&')}`));
    const from = at < 0 ? folded.indexOf(word) : folded.indexOf(word, at);
    if (from >= 0) marks.fill(true, from, from + word.length);
  }
  const runs: { on: boolean; text: string }[] = [];
  [...text].forEach((ch, i) => {
    const last = runs.at(-1);
    if (last && last.on === marks[i]) last.text += ch;
    else runs.push({ on: marks[i], text: ch });
  });
  return <>{runs.map((r) => (r.on ? <mark>{r.text}</mark> : r.text))}</>;
}

function Results({ hits, query, active, choose }: { hits: Hit[]; query: string; active: number; choose(hit: Hit): void }) {
  const { t, tx } = useI18n();
  const atlas = useStore(app, (s) => s.atlas)!;
  const sex = useStore(app, (s) => s.sex);
  const list = useRef<HTMLUListElement>(null);
  useEffect(() => {
    list.current?.children[active]?.scrollIntoView({ block: 'nearest' });
  }, [active]);
  return (
    <ul class="results" role="listbox" id="search-results" aria-label={t('search.label')} ref={list} onMouseLeave={() => preview(null)}>
      {hits.map((hit, i) => {
        const { structure: s } = hit;
        const name = tx(s.name);
        const other = hit.matched !== name && hit.matched !== s.latin ? hit.matched : null;
        return (
          <li key={s.id} id={`hit-${i}`} role="option" aria-selected={i === active} onMouseEnter={() => preview(s.id)} onMouseDown={(e) => e.preventDefault()} onClick={() => choose(hit)}>
            <span class="hit-name"><Marked text={name} query={query} /></span>
            <span class="hit-more">
              {s.latin && <i lang="la"><Marked text={s.latin} query={query} /></i>}
              {other && <span><Marked text={other} query={query} /></span>}
            </span>
            <span class="hit-system">{tx(atlas.systemOf(s.system).name)}</span>
            {!goesWith(s, sex) && <Only sex={s.sex!} />}
          </li>
        );
      })}
    </ul>
  );
}

function Filters({ kind, region, set }: { kind: string; region: string; set(patch: { kind?: string; region?: string }): void }) {
  const { t, tx } = useI18n();
  const atlas = useStore(app, (s) => s.atlas)!;
  return (
    <div class="filters">
      <select aria-label={t('filter.kind')} value={kind} onChange={(e) => set({ kind: e.currentTarget.value })}>
        <option value="">{t('filter.anyKind')}</option>
        {atlas.systems.map((s) => {
          const parts = SPLIT[s.id];
          if (!parts) return <option key={s.id} value={`system:${s.id}`}>{tx(s.name)}</option>;
          return (
            <optgroup key={s.id} label={tx(s.name)}>
              <option value={`system:${s.id}`}>{t('filter.whole', { name: tx(s.name) })}</option>
              {parts.map((c) => <option key={c} value={c}>{t(`category.${c}`)}</option>)}
            </optgroup>
          );
        })}
      </select>
      <select aria-label={t('filter.region')} value={region} onChange={(e) => set({ region: e.currentTarget.value })}>
        <option value="">{t('filter.anyRegion')}</option>
        {atlas.regionTree.map((r) => (r.parts ? (
          <optgroup key={r.id} label={tx(r.name)}>
            <option value={r.id}>{t('filter.whole', { name: tx(r.name) })}</option>
            {r.parts.map((p) => <option key={p.id} value={p.id}>{tx(p.name)}</option>)}
          </optgroup>
        ) : <option key={r.id} value={r.id}>{tx(r.name)}</option>))}
      </select>
    </div>
  );
}

function Recent() {
  const { t, tx } = useI18n();
  const atlas = useStore(app, (s) => s.atlas)!;
  const recent = useStore(app, (s) => s.recent).filter((id) => atlas.structures.has(id));
  const selection = useStore(app, (s) => s.selection);
  const sex = useStore(app, (s) => s.sex);
  if (!recent.length) return <p class="empty">{t('recent.empty')}</p>;
  return (
    <>
      <ul class="results recent" onMouseLeave={() => preview(null)}>
        {recent.map((id) => {
          const s = atlas.structures.get(id)!;
          return (
            <li key={id}>
              <button type="button" aria-current={id === selection} onClick={() => go(id)} onMouseEnter={() => preview(id)} onFocus={() => preview(id)} onBlur={() => preview(null)}>
                <span class="hit-name">{tx(s.name)}</span>
                <span class="hit-system">{tx(atlas.systemOf(s.system).name)}</span>
                {!goesWith(s, sex) && <Only sex={s.sex!} />}
              </button>
            </li>
          );
        })}
      </ul>
      <button type="button" class="text-link recent-clear" onClick={() => setRecent([])}>{t('recent.clear')}</button>
    </>
  );
}

/** The organs that can be explored from within, each with its way in. */
function Lab() {
  const { t, tx } = useI18n();
  const atlas = useStore(app, (s) => s.atlas)!;
  return (
    <div class="lab">
      <p class="note">{t('lab.intro')}</p>
      <ul>
        {ORGANS.map((organ) => (
          <li key={organ}><Door organ={organ} name={tx(atlas.nameOf(INTERIORS[organ].whole))} note={t('lab.count', { n: partCount(organ) })} /></li>
        ))}
      </ul>
    </div>
  );
}

const ANY = { kind: '', region: '' };

export function Browse() {
  const { t, lang, number } = useI18n();
  const atlas = useStore(app, (s) => s.atlas)!;
  const sex = useStore(app, (s) => s.sex);
  const sets = { now: t(`layers.${sex}`), other: t(`layers.${sex === 'male' ? 'female' : 'male'}`) };
  const total = useMemo(() => {
    const all = [...atlas.structures.values()].filter((s) => s.kind === 'structure');
    const n = countOf(all)[sex];
    return { all: number(all.length), n: number(n), out: number(all.length - n) };
  }, [atlas, lang, sex]);
  const tab = useStore(app, (s) => s.tab);
  const [query, setQuery] = useState('');
  const [filter, setFilter] = useState(ANY);
  const [active, setActive] = useState(0);
  const input = useRef<HTMLInputElement>(null);
  const q = query.trim();
  const filtered = filter !== ANY;
  const found = useMemo(() => (q || filtered ? atlas.search(q, lang, atlas.within(filter.kind, filter.region)) : []), [atlas, q, lang, filter]);
  const hits = found.slice(0, SHOWN);
  const counted = (list: Hit[]) => countOf(list.map((hit) => hit.structure))[sex];
  const tally = () => {
    if (!found.length) return t(q ? 'search.none' : 'search.noneHere', { q });
    const n = counted(found);
    const out = found.length - n;
    if (!n) return t('search.onlyOutside', { n: out, ...sets });
    const count = found.length > SHOWN ? t('search.some', { n: counted(hits), all: number(n) }) : n === 1 ? t('search.one') : t('search.count', { n });
    return out ? t('search.outside', { count, n: out, ...sets }) : count;
  };
  const clear = () => {
    setQuery('');
    setFilter(ANY);
    setActive(0);
  };

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const typing = (e.target as HTMLElement).closest('input, textarea');
      if (e.key !== '/' || typing || e.metaKey || e.ctrlKey) return;
      e.preventDefault();
      app.set({ panel: true, sheet: 'browse', about: false });
      requestAnimationFrame(() => input.current?.focus());
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);

  const choose = (hit: Hit) => {
    preview(null);
    go(hit.structure.id);
    clear();
    // The list closes with the choice, so the focus goes on to what was chosen.
    requestAnimationFrame(() => document.querySelector<HTMLElement>('.detail h2')?.focus());
  };
  const onKeyDown = (e: KeyboardEvent) => {
    if (e.key === 'Escape') {
      if (query || filtered) e.stopPropagation();
      clear();
    } else if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault();
      const next = Math.max(0, Math.min(hits.length - 1, active + (e.key === 'ArrowDown' ? 1 : -1)));
      setActive(next);
      preview(hits[next]?.structure.id ?? null);
    } else if (e.key === 'Enter' && hits[active]) choose(hits[active]);
  };
  const onTabKey = (e: KeyboardEvent) => {
    const move = e.key === 'ArrowRight' ? 1 : e.key === 'ArrowLeft' ? -1 : 0;
    if (!move) return;
    const next = TABS[(TABS.indexOf(tab) + move + TABS.length) % TABS.length];
    app.set({ tab: next });
    document.getElementById(`tab-${next}`)?.focus();
  };
  return (
    <div class="browse">
      <div class="search">
        <Icon name="search" />
        <input
          ref={input}
          type="text"
          role="combobox"
          aria-label={t('search.label')}
          aria-expanded={hits.length > 0}
          aria-controls="search-results"
          aria-autocomplete="list"
          aria-activedescendant={hits[active] ? `hit-${active}` : undefined}
          placeholder={t('search.placeholder')}
          autocomplete="off"
          spellcheck={false}
          value={query}
          onInput={(e) => {
            setQuery(e.currentTarget.value);
            setActive(0);
          }}
          onKeyDown={onKeyDown}
        />
        {query || filtered ? (
          <button type="button" class="ghost" aria-label={t('search.clear')} title={t('search.clear')} onClick={clear}><Icon name="close" size={14} /></button>
        ) : (
          <kbd aria-hidden="true">/</kbd>
        )}
      </div>
      {q || filtered ? (
        <>
          <Filters {...filter} set={(patch) => {
            const next = { ...filter, ...patch };
            setFilter(next.kind || next.region ? next : ANY);
            setActive(0);
          }} />
          <div class="scroll">
            <p class="tally" role="status">{tally()}</p>
            {hits.length > 0 && <Results hits={hits} query={q} active={active} choose={choose} />}
          </div>
        </>
      ) : (
        <>
          <div class="tabs" role="tablist" onKeyDown={onTabKey}>
            {TABS.map((id) => (
              <button key={id} id={`tab-${id}`} type="button" role="tab" class={id === 'lab' ? 'tab-lab' : undefined} aria-selected={tab === id} aria-controls="browse-panel" tabIndex={tab === id ? 0 : -1} onClick={() => app.set({ tab: id })}>
                {id === 'lab' && <Icon name="lab" />}{t(`tab.${id}`)}
              </button>
            ))}
          </div>
          <div key={tab} class="scroll" role="tabpanel" id="browse-panel" aria-labelledby={`tab-${tab}`}>
            {tab === 'lab' && <Lab />}
            {tab === 'layers' && <Layers />}
            {tab === 'recent' && <Recent />}
            {tab === 'regions' && <Tree key="regions" nodes={atlas.regionTreeNodes()} label={t('tree.regions')} />}
            {tab === 'systems' && <Tree key="systems" nodes={atlas.systemTree()} label={t('tree.systems')} />}
            {(tab === 'regions' || tab === 'systems') && (
              <div class="tree-notes">
                <p class="note"><span class="dot" />{t('tree.pending')}</p>
                <p class="note">{t(`tree.${tab}Note`, total)}</p>
                <p class="note">{t('tree.sexNote', { out: total.out, ...sets })}</p>
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
}
