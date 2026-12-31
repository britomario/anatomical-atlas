import { useEffect, useMemo, useRef } from 'preact/hooks';
import { organOf } from '../data/interior';
import { useI18n } from '../i18n';
import { app } from '../state/app';
import { useStore } from '../state/store';
import { Icon } from './icons';
import { LangSwitch, ThemeSwitch } from './Switches';

const KEYS = [['/', 'search'], [null, 'arrows'], [null, 'shift'], ['+  −', 'zoom'], ['Page Up, Page Down', 'page'], ['Home', 'home'], ['Esc', 'esc']] as const;

export function About() {
  const { t, tx, number } = useI18n();
  const atlas = useStore(app, (s) => s.atlas)!;
  const details = useStore(app, (s) => s.details);
  const page = useRef<HTMLElement>(null);
  const close = () => app.set({ about: false });
  useEffect(() => {
    const before = document.activeElement as HTMLElement | null;
    page.current?.focus();
    return () => before?.focus();
  }, []);
  const tally = useMemo(() => {
    const entries = [...atlas.structures.values()];
    const all = entries.filter((s) => s.kind === 'structure');
    const reviewed = all.filter((s) => s.review === 'reviewed').length;
    const group = all.filter((s) => s.textFrom).length;
    const sets = entries.filter((s) => s.kind === 'group' && s.review === 'reviewed').length;
    return { all: all.length, reviewed, group, pending: all.length - reviewed - group, sets, parts: atlas.parts.filter((p) => !organOf(p.layer) || !p.structure.own.length).length };
  }, [atlas]);
  return (
    <main class="about" ref={page} tabIndex={-1} aria-labelledby="about-title">
      <div class="about-inner">
        <div class="about-bar">
          <button type="button" class="text-link" onClick={close}><Icon name="back" />{t('nav.back')}</button>
          <LangSwitch />
          <ThemeSwitch />
        </div>
        <h1 id="about-title">{t('about.title')}</h1>
        <p class="lead">{t('about.lead')}</p>

        <h2>{t('about.numbers')}</h2>
        <dl class="numbers">
          <div><dt>{t('about.n.structures')}</dt><dd>{number(tally.all)}</dd></div>
          <div><dt>{t('about.n.reviewed')}</dt><dd>{number(tally.reviewed)}</dd></div>
          <div><dt>{t('about.n.group')}</dt><dd>{number(tally.group)}</dd></div>
          <div><dt>{t('about.n.pending')}</dt><dd>{number(tally.pending)}</dd></div>
        </dl>
        <p>{t('about.numbers.more', { sets: number(tally.sets), parts: number(tally.parts) })}</p>

        <h2>{t('about.method')}</h2>
        <p>{t('about.method.names')}</p>
        <p>{t('about.method.text')}</p>
        <p>{t('about.method.review')}</p>
        <p>{t('about.method.relations')}</p>
        <p>{t('about.method.layers')}</p>

        <h2>{t('about.refs')}</h2>
        <ul class="references">
          {details?.references.map((r) => (
            <li key={r.id}>
              <h3><a href={r.url} target="_blank" rel="noreferrer">{r.title}<Icon name="external" size={13} /></a></h3>
              <p>{tx(r.detail)}</p>
              <p class="note">{tx(r.use)} {r.license}</p>
            </li>
          ))}
        </ul>

        <h2>{t('about.corrections')}</h2>
        <ul class="plain">{details?.corrections.map((c) => <li key={c.id}>{tx(c.text)}</li>)}</ul>

        <h2>{t('about.limits')}</h2>
        <ul class="plain">
          <li>{t('about.limit.single')}</li>
          <li>{t('about.limit.male')}</li>
          <li>{t('about.limit.missing')}</li>
          <li>{t('about.limit.divergence')}</li>
          <li>{t('about.limit.symmetry')}</li>
          <li>{t('about.limit.interior')}</li>
          <li>{t('about.limit.interior.brain')}</li>
          <li>{t('about.limit.interior.leg')}</li>
          <li>{t('about.limit.interior.thigh')}</li>
          <li>{t('about.limit.interior.femur')}</li>
        </ul>

        <h2>{t('about.keys')}</h2>
        <dl class="facts keys">
          {KEYS.map(([keys, label]) => (
            <div key={label}>
              <dt>{keys ?? t(`about.keys.${label}`)}</dt>
              <dd>{t(`about.key.${label}`)}</dd>
            </div>
          ))}
        </dl>

        <h2>{t('about.licenses')}</h2>
        <p>{t('about.license.code')}</p>
        <p>{t('about.license.model')}</p>
        <p>{t('about.license.nc')}</p>
        <p>{t('about.license.name')}</p>
        <ul class="plain">
          <li><a href="https://github.com/britomario/anatomical-atlas" target="_blank" rel="noreferrer">{t('about.license.repo')}</a></li>
          <li><a href="./third-party-notices.txt" target="_blank" rel="noreferrer">{t('about.license.third')}</a></li>
          <li><a href="./fonts/OFL.txt" target="_blank" rel="noreferrer">{t('about.license.font')}</a></li>
        </ul>
      </div>
    </main>
  );
}
