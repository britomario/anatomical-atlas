import { useRef } from 'preact/hooks';
import { useI18n, type MessageKey } from '../i18n';
import { app, STRATA } from '../state/app';
import { useStore } from '../state/store';

/** The last band stays visible at the end of the scale: bones are never removed. */
const SPAN = 1.1;
const clamp = (v: number) => Math.min(1, Math.max(0, v));
const topOf = (peel: number) => [...STRATA].reverse().find((s) => peel >= s.at - 1e-6)!;

/** Core sample of the body: the handle goes down through the layers and strips everything above it. */
export function Strata() {
  const { t } = useI18n();
  const peel = useStore(app, (s) => s.peel);
  const labels = useStore(app, (s) => s.labels);
  const track = useRef<HTMLDivElement>(null);
  const current = topOf(peel);

  const setFrom = (e: PointerEvent) => {
    const r = track.current!.getBoundingClientRect();
    const v = clamp((r.height > r.width ? (e.clientY - r.top) / r.height : (e.clientX - r.left) / r.width) * SPAN);
    const near = STRATA.find((s) => Math.abs(s.at - v) < 0.012);
    app.set({ peel: near ? near.at : v });
  };
  const step = (direction: 1 | -1) => {
    const stops = STRATA.map((s) => s.at);
    const next = direction > 0 ? stops.find((s) => s > peel + 1e-6) : [...stops].reverse().find((s) => s < peel - 1e-6);
    if (next !== undefined) app.set({ peel: next });
  };
  return (
    <div class="strata" data-dock={labels ? 'left' : 'none'} data-dock-compact="bottom" title={t('strata.hint')}>
      <div
        ref={track}
        class="strata-track"
        role="slider"
        tabIndex={0}
        aria-label={t('strata.label')}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={Math.round(peel * 100)}
        aria-valuetext={t('strata.value', { name: t(`strata.${current.id}` as MessageKey) })}
        onPointerDown={(e) => {
          e.currentTarget.setPointerCapture(e.pointerId);
          setFrom(e);
        }}
        onPointerMove={(e) => e.currentTarget.hasPointerCapture(e.pointerId) && setFrom(e)}
        onKeyDown={(e) => {
          if (e.key === 'ArrowDown' || e.key === 'ArrowRight') app.set({ peel: clamp(peel + 0.02) });
          else if (e.key === 'ArrowUp' || e.key === 'ArrowLeft') app.set({ peel: clamp(peel - 0.02) });
          else if (e.key === 'PageDown') step(1);
          else if (e.key === 'PageUp') step(-1);
          else if (e.key === 'Home') app.set({ peel: 0 });
          else if (e.key === 'End') app.set({ peel: 1 });
          else return;
          e.preventDefault();
        }}
      >
        {STRATA.map((s, i) => {
          const end = STRATA[i + 1]?.at ?? SPAN;
          return <span key={s.id} class="band" style={{ '--from': s.at / SPAN, '--size': (end - s.at) / SPAN, '--color': s.color }} />;
        })}
        <span class="strata-removed" style={{ '--peel': peel / SPAN }} />
        <span class="strata-handle" style={{ '--peel': peel / SPAN }} />
      </div>
      <div class="strata-names">
        {STRATA.map((s, i) => {
          const end = STRATA[i + 1]?.at ?? SPAN;
          return (
            <button
              key={s.id}
              type="button"
              tabIndex={-1}
              class={s.id === current.id ? 'current' : peel > s.at ? 'gone' : ''}
              style={{ '--from': s.at / SPAN, '--size': (end - s.at) / SPAN }}
              onClick={() => app.set({ peel: s.at })}
            >
              {t(`strata.${s.id}` as MessageKey)}
            </button>
          );
        })}
      </div>
    </div>
  );
}
