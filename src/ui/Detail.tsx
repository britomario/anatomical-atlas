import type { ComponentChildren } from 'preact';
import { useEffect, useRef, useState } from 'preact/hooks';
import { CATEGORIES, goesWith, type Structure, type TreeNode } from '../data/atlas';
import { cite } from '../data/cite';
import { doorOf, INTERIORS, ORGANS, partCount, schemeOf } from '../data/interior';
import { RELATION_ORDER, relationsOf } from '../data/relations';
import type { Bilingual, SourceCitation, StructureDetail } from '../data/types';
import { useI18n, type MessageKey } from '../i18n';
import { go, preview, stage } from '../scene/navigate';
import { app, layerMode, setHidden, setLayer, setSex, toggleOpened } from '../state/app';
import { useStore } from '../state/store';
import { Crumbs, type Crumb } from './Crumbs';
import { Icon } from './icons';
import { Door, useInteriorCrumbs } from './Interior';
import { Only } from './Only';

function Chips({ ids, limit = 14 }: { ids: string[]; limit?: number }) {
  const { tx } = useI18n();
  const atlas = useStore(app, (s) => s.atlas)!;
  const sex = useStore(app, (s) => s.sex);
  const [all, setAll] = useState(false);
  const known = ids.flatMap((id) => atlas.structures.get(id) ?? []);
  const shown = all || known.length <= limit + 2 ? known : known.slice(0, limit);
  return (
    <span class="chips" onMouseLeave={() => preview(null)}>
      {shown.map((s) => (
        <button key={s.id} type="button" class="link-chip" onClick={() => go(s.id)} onMouseEnter={() => preview(s.id)} onFocus={() => preview(s.id)} onBlur={() => preview(null)}>
          {tx(s.name)}
          {!goesWith(s, sex) && <Only sex={s.sex!} />}
        </button>
      ))}
      {shown.length < known.length && (
        <button type="button" class="link-chip more" onClick={() => setAll(true)}>+{known.length - shown.length}</button>
      )}
    </span>
  );
}

const Section = ({ title, tone, children }: { title: string; tone?: string; children: ComponentChildren }) => (
  <section class={`block${tone ? ` block-${tone}` : ''}`}>
    <h3>{title}</h3>
    {children}
  </section>
);

function Sources({ sources }: { sources: SourceCitation[] }) {
  const { t, lang } = useI18n();
  const references = useStore(app, (s) => s.details?.references);
  if (!references || !sources.length) return null;
  return (
    <section class="block sources">
      <h3>{t('detail.sources')}</h3>
      <ul>
        {sources.map((s) => {
          const c = cite(references.find((r) => r.id === s.ref)!, s, lang);
          return (
            <li key={`${s.ref}/${s.loc}`}>
              <a href={c.href} target="_blank" rel="noreferrer">
                <span>{c.title}</span> {c.passage}
                <Icon name="external" size={12} />
              </a>
            </li>
          );
        })}
      </ul>
    </section>
  );
}

function Prose({ detail }: { detail: StructureDetail }) {
  const { t, tx } = useI18n();
  const { muscle } = detail;
  const plain = (title: MessageKey, text?: Bilingual, tone?: string) => text && <Section title={t(title)} tone={tone}><p>{tx(text)}</p></Section>;
  return (
    <>
      {plain('detail.description', detail.description)}
      {plain('detail.function', detail.function)}
      {muscle && (
        <Section title={t('detail.muscle')}>
          <dl class="facts">
            {(['origin', 'insertion', 'innervation', 'action'] as const).map((k) => muscle[k] && (
              <div key={k}>
                <dt>{t(`detail.${k}`)}</dt>
                <dd>{tx(muscle[k])}</dd>
              </div>
            ))}
          </dl>
        </Section>
      )}
      {plain('detail.variation', detail.variation, 'variation')}
      {plain('detail.clinical', detail.clinical, 'clinical')}
    </>
  );
}

/** Ancestors worth a step in the path: regions, then the documented wholes the structure belongs to. */
function useCrumbs(s: Structure): Crumb[] {
  const { tx } = useI18n();
  const atlas = useStore(app, (x) => x.atlas)!;
  const via = useStore(app, (x) => x.viaRegion);
  const own = atlas.regionsOf(s);
  const region = via ?? (s.regions || s.composite || own.length === 1 ? own[0] : null);
  const out: Crumb[] = [];
  if (region) {
    const r = atlas.regions.get(region)!;
    if (r.parent) out.push({ label: tx(r.parent.name), target: `region:${r.parent.id}` });
    out.push({ label: tx(r.name), target: `region:${r.id}` });
  } else out.push({ label: tx(atlas.systemOf(s.system).name), target: `system:${s.system}` });
  for (const a of atlas.lineage(s)) if (a === s || a.composite || a.own.length || !region) out.push({ label: tx(a.name), target: a.id });
  return out;
}

function StructureView({ s }: { s: Structure }) {
  const { t, tx, lang } = useI18n();
  const atlas = useStore(app, (x) => x.atlas)!;
  const file = useStore(app, (x) => x.details);
  const side = useStore(app, (x) => x.side);
  const focus = useStore(app, (x) => x.focus);
  const hidden = useStore(app, (x) => x.hidden);
  const opened = useStore(app, (x) => x.opened.has(s.id));
  const inside = useStore(app, (x) => x.inside);
  const sex = useStore(app, (x) => x.sex);
  const drawn = (inside ? atlas.innerOf(s.id) : s.parts).filter((p) => atlas.shows(p, sex));
  const layers = [...new Set(s.parts.map((p) => atlas.parts[p].layer))];
  const layerOff = useStore(app, (x) => !x.inside && !x.held && layers.every((l) => layerMode(x, l) === 'off'));
  const onBody = useCrumbs(s);
  const within = useInteriorCrumbs();
  const crumbs = !inside ? onBody : s.id === inside ? within : [...within, { label: tx(s.name), target: s.id }];
  const detail = file?.details[s.id];
  const source = s.textFrom ? atlas.structures.get(s.textFrom)! : null;
  const text = source ? file?.details[source.id] : detail;
  const state = s.review === 'reviewed' ? 'reviewed' : source ? 'group' : 'in-review';
  const sides = new Set(drawn.map((p) => atlas.parts[p].side));
  const paired = sides.has('L') && sides.has('R');
  const ids = [...new Set(drawn.map((p) => atlas.parts[p].structure.id))];
  const isHidden = ids.length > 0 && ids.every((id) => hidden.has(id));
  const relations = file ? relationsOf(file, s.id) : new Map<never, string[]>();
  const line = atlas.lineage(s);
  const documented = state === 'in-review' ? line.slice(0, -1).reverse().find((a) => a.review === 'reviewed') : null;
  const listed = new Set([...relations.values()].flat());
  // Neighbours are measured where the source model has the part: inside, a moved part would contradict the figure.
  const neighbours = inside && s.flags?.includes('moved-inside') ? [] : (detail?.neighbours ?? []).filter((id) => !listed.has(id));
  const other = lang === 'pt' ? s.name.en : s.name.pt;
  const standIn = detail?.anchor ? atlas.structures.get(detail.anchor)! : null;
  const flags = s.flags?.filter((f) => f !== 'no-geometry') ?? [];
  const scheme = schemeOf(s, !!inside);
  const door = inside ? null : doorOf(atlas, s);
  const synonyms = [...(s.synonyms?.[lang] ?? []), ...(s.synonyms?.la ?? []).map((x) => <i lang="la">{x}</i>)];
  const setFocus = (mode: 'xray' | 'isolate') => app.set({ focus: focus === mode ? 'normal' : mode });
  return (
    <>
      <Crumbs items={crumbs} />
      <h2 tabIndex={-1}>{tx(s.name)}</h2>
      {s.latin && <p class="latin" lang="la">{s.latin}</p>}
      <p class="other" lang={lang === 'pt' ? 'en' : 'pt-BR'}>{other}</p>
      <div class="meta">
        <span class={`status status-${state}`}><span class="status-mark" aria-hidden="true" />{t(`status.${state}`)}</span>
        <button type="button" class="tag" onClick={() => go(`system:${s.system}`)}>{tx(atlas.systemOf(s.system).name)}</button>
        {scheme && <span class="scheme"><span class="scheme-mark" aria-hidden="true" />{t(`scheme.${scheme}`)}</span>}
      </div>
      {state !== 'in-review' && (
        <p class="status-help">
          {t(`status.${state}Help`)}{' '}
          <button type="button" class="text-link" onClick={() => app.set({ about: true })}>{t('status.more')}</button>
        </p>
      )}
      {paired && !inside && (
        <div class="segmented side" role="group" aria-label={t('side.pick')}>
          {([null, 'R', 'L'] as const).map((v) => (
            <button key={v} type="button" aria-pressed={side === v} onClick={() => {
              app.set({ side: v });
              stage.scene?.frame(s.id);
            }}>
              {t(v ? `side.${v}` : 'side.both')}
            </button>
          ))}
        </div>
      )}
      {drawn.length > 0 && (
        <div class="actions">
          <button type="button" aria-pressed={focus === 'isolate'} onClick={() => setFocus('isolate')}><Icon name="isolate" />{t('action.isolate')}</button>
          <button type="button" aria-pressed={focus === 'xray'} onClick={() => setFocus('xray')}><Icon name="xray" />{t('action.xray')}</button>
          <button type="button" aria-pressed={isHidden} onClick={() => setHidden(ids, !isHidden)}><Icon name={isHidden ? 'eye' : 'eyeOff'} />{t(isHidden ? 'action.show' : 'action.hide')}</button>
          <button type="button" onClick={() => stage.scene?.frame(s.id)}><Icon name="target" />{t('action.frame')}</button>
        </div>
      )}
      {drawn.length > 0 && door && (
        <Door organ={door} target={s.id} name={t(s.id === door ? 'inside.enter' : (`inside.enterPart.${door}` as MessageKey))} note={t('inside.count', { n: partCount(door) })} />
      )}
      {drawn.length > 0 && s.opens && (
        <div class="ways">
          <button type="button" aria-pressed={opened} onClick={() => toggleOpened(s.id)}><Icon name="open" />{t(opened ? 'action.closeParts' : 'action.open')}</button>
        </div>
      )}
      {!drawn.length && s.parts.length > 0 && (
        <p class="pending">
          {t('detail.maleForm')}{' '}
          <button type="button" class="text-link" onClick={() => {
            setSex('male');
            go(s.id);
          }}>
            {t('detail.maleFormShow')}
          </button>
        </p>
      )}
      {drawn.length > 0 && layerOff && (
        <p class="pending">
          {t('detail.layerOff')}{' '}
          <button type="button" class="text-link" onClick={() => layers.forEach((l) => setLayer(l, 'on'))}>{t('detail.layerOn')}</button>
        </p>
      )}
      {standIn && (
        <p class="pending">
          {t('detail.noGeometry')}{' '}
          <button type="button" class="text-link" onClick={() => go(standIn.id)}>{tx(standIn.name)}</button>
        </p>
      )}
      {!file && <p class="pending">{t('detail.loading')}</p>}
      {source && (
        <p class="inherited">
          <button type="button" class="text-link" onClick={() => go(source.id)}>{t('detail.inherited', { name: tx(source.name) })}</button>
        </p>
      )}
      {file && state === 'in-review' && (
        <p class="pending">
          {t(s.ta2 ? 'detail.pending' : 'detail.pendingNoTa')}{' '}
          {documented && <button type="button" class="text-link" onClick={() => go(documented.id)}>{t('detail.partOf', { name: tx(documented.name) })}</button>}
        </p>
      )}
      {text && <Prose detail={text} />}
      {s.children.length > 0 && (
        <Section title={t('detail.parts')}><Chips ids={s.children.map((c) => c.id)} /></Section>
      )}
      {relations.size > 0 && (
        <Section title={t('detail.relations')}>
          <dl class="facts">
            {RELATION_ORDER.filter((k) => relations.has(k as never)).map((k) => (
              <div key={k}>
                <dt>{t(`rel.${k}` as MessageKey)}</dt>
                <dd><Chips ids={relations.get(k as never)!} limit={8} /></dd>
              </div>
            ))}
          </dl>
        </Section>
      )}
      {neighbours.length > 0 && (
        <Section title={t('detail.neighbours')}>
          <Chips ids={neighbours} />
          <p class="note">{t('detail.neighboursNote')}</p>
        </Section>
      )}
      {synonyms.length > 0 && (
        <Section title={t('detail.synonyms')}>
          <p class="synonyms">{synonyms.map((x, i) => <span key={i}>{x}</span>)}</p>
        </Section>
      )}
      {(flags.length > 0 || detail?.modelNote) && (
        <Section title={t('detail.modelNotes')}>
          {detail?.modelNote && <p class="note">{tx(detail.modelNote)}</p>}
          {flags.map((f) => <p key={f} class="note">{t(`flag.${f}`)}</p>)}
        </Section>
      )}
      {detail && <Sources sources={[...detail.sources, ...(source && text ? text.sources : [])].filter((a, i, all) => all.findIndex((b) => b.ref === a.ref && b.loc === a.loc) === i)} />}
    </>
  );
}

/** A region or a system: what it holds, ready to be opened. */
function AreaView({ target }: { target: string }) {
  const { t, tx, number } = useI18n();
  const atlas = useStore(app, (s) => s.atlas)!;
  const file = useStore(app, (s) => s.details);
  const sex = useStore(app, (s) => s.sex);
  const [kind, id] = target.split(':');
  const region = kind === 'region' ? atlas.regions.get(id)! : null;
  const system = kind === 'system' ? atlas.systemOf(id as never) : null;
  const latin = region?.latin ?? system?.latin;
  const crumbs: Crumb[] = [];
  if (region?.parent) crumbs.push({ label: tx(region.parent.name), target: `region:${region.parent.id}` });
  crumbs.push({ label: tx(atlas.nameOf(target)), target });
  const find = (nodes: TreeNode[]): TreeNode | undefined => nodes.map((n) => (n.target === target ? n : find(n.children))).find(Boolean);
  const node = find(region ? atlas.regionTreeNodes() : atlas.systemTree())!;
  const detail = file?.details[target];
  const direct = node.children.filter((n) => n.target && !n.category);
  const door = ORGANS.find((organ) => INTERIORS[organ].whole === target);
  const sum = direct.reduce((n, c) => n + c.count[sex], 0);
  const count = node.count[sex];
  return (
    <>
      <Crumbs items={crumbs} />
      <h2 tabIndex={-1}>{tx(atlas.nameOf(target))}</h2>
      {latin && <p class="latin" lang="la">{latin}</p>}
      <p class="other">{number(count)} {t('about.n.structures')}</p>
      {door && <Door organ={door} name={t('inside.enter')} note={t('inside.count', { n: partCount(door) })} />}
      {detail?.description && <Prose detail={detail} />}
      {direct.length > 0 && (
        <Section title={t(region ? 'detail.region' : 'detail.contents')}>
          <ul class="area-list">
            {direct.map((n) => {
              const s = atlas.structures.get(n.target!);
              return (
                <li key={n.key}>
                  <button type="button" onClick={() => go(n.target!)} onMouseEnter={() => preview(n.target)} onMouseLeave={() => preview(null)}>
                    <span>{tx(n.name!)}</span>
                    {s && !goesWith(s, sex) ? <Only sex={s.sex!} /> : n.children.length > 0 && <span class="count">{n.count[sex]}</span>}
                  </button>
                </li>
              );
            })}
          </ul>
          {region && sum > count && <p class="note">{t('detail.overlap', { sum: number(sum), n: number(count) })}</p>}
        </Section>
      )}
      {CATEGORIES.map((c) => node.children.find((n) => n.category === c)).filter((n) => n !== undefined).map((n) => (
        <Section key={n.key} title={`${t(`category.${n.category!}`)} · ${n.count[sex]}`}>
          <Chips ids={n.children.map((x) => x.target!)} limit={18} />
        </Section>
      ))}
      {detail && <Sources sources={detail.sources} />}
    </>
  );
}

export function Detail({ target }: { target: string }) {
  const { t, tx } = useI18n();
  const atlas = useStore(app, (s) => s.atlas)!;
  const back = useStore(app, (s) => s.back);
  const body = useRef<HTMLDivElement>(null);
  useEffect(() => {
    body.current?.scrollTo(0, 0);
  }, [target]);
  return (
    <div class="detail scroll" ref={body} key={target}>
      {back && back !== target && (
        <button type="button" class="text-link step-back" onClick={() => history.back()}><Icon name="back" size={14} />{t('nav.stepBack', { name: tx(atlas.nameOf(back)) })}</button>
      )}
      {target.includes(':') ? <AreaView target={target} /> : <StructureView s={atlas.structures.get(target)!} />}
      <p class="note disclaimer">{t('app.disclaimer')}</p>
    </div>
  );
}
