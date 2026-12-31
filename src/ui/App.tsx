import type { ComponentChildren } from 'preact';
import { useEffect, useRef } from 'preact/hooks';
import { HTML_LANG, useI18n } from '../i18n';
import { app, leave, select } from '../state/app';
import { useStore } from '../state/store';
import { About } from './About';
import { Browse } from './Browse';
import { Detail } from './Detail';
import { Icon } from './icons';
import { CutControl, Interior, LeaveButton } from './Interior';
import { Stage } from './Stage';
import { Strata } from './Strata';
import { LangSwitch, ThemeSwitch } from './Switches';
import { Toolbar } from './Toolbar';

const Brand = () => {
  const { t } = useI18n();
  return (
    <h1 class="brand">
      <span class="brand-mark" aria-hidden="true"><i /><i /><i /><i /></span>
      {t('app.title')}
    </h1>
  );
};

const AboutLink = () => {
  const { t } = useI18n();
  return <button type="button" class="text-link about-link" onClick={() => app.set({ about: true, sheet: null })}>{t('nav.about')}</button>;
};

/** Bottom sheet on small screens: drag the handle to resize it, or down to put it away. */
function Sheet({ children, onClose }: { children: ComponentChildren; onClose(): void }) {
  const { t } = useI18n();
  const size = useStore(app, (s) => s.sheetSize);
  const drag = useRef<{ y: number; from: number; moved: boolean } | null>(null);
  const set = (v: number) => app.set({ sheetSize: Math.min(0.92, Math.max(0.12, v)) });
  return (
    <>
      <button
        type="button"
        class="sheet-handle"
        aria-label={t('nav.close')}
        onPointerDown={(e) => {
          e.currentTarget.setPointerCapture(e.pointerId);
          drag.current = { y: e.clientY, from: size, moved: false };
        }}
        onPointerMove={(e) => {
          const d = drag.current;
          if (!d) return;
          if (Math.abs(e.clientY - d.y) > 4) d.moved = true;
          if (d.moved) set(d.from + (d.y - e.clientY) / window.innerHeight);
        }}
        onPointerUp={() => {
          const d = drag.current;
          drag.current = null;
          if (!d?.moved) return;
          const now = app.get().sheetSize;
          if (now < 0.24) onClose();
          app.set({ sheetSize: now < 0.24 ? 0.5 : now > 0.7 ? 0.92 : 0.5 });
        }}
        onClick={(e) => e.detail === 0 && onClose()}
      >
        <span />
      </button>
      {children}
    </>
  );
}

export function App() {
  const { t, tx, lang } = useI18n();
  const atlas = useStore(app, (s) => s.atlas);
  const failure = useStore(app, (s) => s.failure);
  const selection = useStore(app, (s) => s.selection);
  const about = useStore(app, (s) => s.about);
  const inside = useStore(app, (s) => s.inside);
  const panel = useStore(app, (s) => s.panel);
  const sheet = useStore(app, (s) => s.sheet);
  const sheetSize = useStore(app, (s) => s.sheetSize);

  const name = atlas && selection ? tx(atlas.nameOf(selection)) : null;
  const place = inside ? t(`inside.title.${inside}` as 'inside.title.heart') : null;
  useEffect(() => {
    document.documentElement.lang = HTML_LANG[lang];
    document.title = [about ? t('about.title') : (name ?? place), t('app.title')].filter(Boolean).join(' · ');
  }, [lang, name, place, about]);
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== 'Escape') return;
      if (app.get().about) app.set({ about: false });
      else if (app.get().sheet === 'browse') app.set({ sheet: null });
      else if (app.get().inside && !app.get().selection) leave();
      else select(null);
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);

  if (failure === 'data') {
    return (
      <div class="failure" role="alert">
        <h2>{t('error.data.title')}</h2>
        <p>{t('error.data.body')}</p>
        <button type="button" class="primary" onClick={() => location.reload()}>{t('error.retry')}</button>
      </div>
    );
  }
  if (!atlas) return <div class="boot" role="status"><Brand /><p>{t('app.loading')}</p></div>;
  const structure = selection ? atlas.structures.get(selection) : undefined;
  const status = structure ? t(structure.review === 'reviewed' ? 'status.reviewed' : structure.textFrom ? 'status.group' : 'status.in-review') : '';
  return (
    <>
      <div class={`app${panel ? '' : ' panel-closed'}${selection ? ' has-detail' : ''}${sheet ? ` sheet-${sheet}` : ''}${inside ? ' within' : ''}`} style={{ '--sheet': sheetSize }} inert={about}>
        <a class="skip" href="#browse" onClick={(e) => {
          e.preventDefault();
          app.set({ panel: true, sheet: 'browse' });
          requestAnimationFrame(() => document.querySelector<HTMLElement>('.tree [tabindex="0"], .lab button, .interior section button')?.focus());
        }}>{t('app.skip')}</a>
        <Stage />
        <header class="topbar" data-dock="none" data-dock-compact="top">
          <Brand />
          <LangSwitch />
          <ThemeSwitch />
          <button type="button" class="square" aria-label={t('nav.about')} onClick={() => app.set({ about: true, sheet: null })}><Icon name="info" /></button>
        </header>
        {inside ? <CutControl /> : <Strata />}
        <Toolbar />
        {inside && (
          <div class="within-bar" data-dock="none" data-dock-compact="top">
            <strong>{place}</strong>
            <button type="button" class="leave" onClick={() => app.set({ panel: true, sheet: 'browse' })}>{t('inside.parts')}</button>
            <LeaveButton />
          </div>
        )}
        <button type="button" class="open-browse" onClick={() => app.set({ panel: true, sheet: 'browse' })}><Icon name="search" /><span>{t('nav.browse')}</span></button>
        <aside class="left" id="browse" data-dock="left" data-dock-compact={sheet === 'browse' ? 'bottom' : 'none'} aria-label={t('nav.browse')}>
          <Sheet onClose={() => app.set({ sheet: null })}>
            <div class="left-head">
              <Brand />
              <LangSwitch />
              <ThemeSwitch />
              <button type="button" class="ghost collapse" aria-label={t('nav.hidePanel')} title={t('nav.hidePanel')} onClick={() => app.set({ panel: false })}><Icon name="panel" /></button>
            </div>
            {inside ? <Interior /> : <Browse />}
            <footer><p class="note">{t('app.disclaimer')}</p><AboutLink /></footer>
          </Sheet>
        </aside>
        {selection && (
          <aside class="right" data-dock="right" data-dock-compact={sheet === 'detail' ? 'bottom' : 'none'} aria-label={name!}>
            <Sheet onClose={() => select(null)}>
              <button type="button" class="ghost close" aria-label={t('nav.close')} title={t('nav.close')} onClick={() => select(null)}><Icon name="close" /></button>
              <Detail target={selection} />
            </Sheet>
          </aside>
        )}
        <p class="sr" aria-live="polite">{name ? t('announce.selected', { name, status }) : place}</p>
      </div>
      {about && <About />}
    </>
  );
}
