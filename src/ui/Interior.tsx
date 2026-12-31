import { useEffect, useRef } from 'preact/hooks';
import { INTERIORS, schemeOf } from '../data/interior';
import { useI18n } from '../i18n';
import { explore, go, preview, stage } from '../scene/navigate';
import { app, leave, select, toggleOverlay } from '../state/app';
import { useStore } from '../state/store';
import { Crumbs, type Crumb } from './Crumbs';
import { Icon } from './icons';

/** Path down to the open organ. The step of the organ itself is the way out. */
export function useInteriorCrumbs(): Crumb[] {
  const { t, tx } = useI18n();
  const atlas = useStore(app, (s) => s.atlas)!;
  const inside = useStore(app, (s) => s.inside);
  if (!inside) return [];
  const { region: id, whole } = INTERIORS[inside];
  const region = atlas.regions.get(id)!;
  return [
    ...(region.parent ? [region.parent, region] : [region]).map((r) => ({ label: tx(r.name), target: `region:${r.id}` })),
    { label: tx(atlas.nameOf(whole)), target: whole, act: leave },
    { label: t('inside.step'), target: 'inside', act: () => select(null) },
  ];
}

/** The way into an organ, from its panel, from that of one of its parts and from the Anatomy Lab. */
export const Door = ({ organ, target = organ, name, note }: { organ: string; target?: string; name: string; note: string }) => (
  <button type="button" class="door" onClick={() => explore(organ, target)}>
    <Icon name="enter" size={20} />
    <span><strong>{name}</strong><small>{note}</small></span>
  </button>
);

export const LeaveButton = () => {
  const { t } = useI18n();
  return <button type="button" class="leave" onClick={leave}><Icon name="leave" />{t('inside.leave')}</button>;
};

/** Colour of a group in the section. */
const Tint = ({ color }: { color?: string }) => (color ? <span class="tint" style={{ '--tint': color }} aria-hidden="true" /> : null);

/** Side panel while an organ is explored from within: what can be laid over it and everything it holds. */
export function Interior() {
  const { t, tx } = useI18n();
  const atlas = useStore(app, (s) => s.atlas)!;
  const selection = useStore(app, (s) => s.selection);
  const overlays = useStore(app, (s) => s.overlays);
  const inside = useStore(app, (s) => s.inside)!;
  const interior = INTERIORS[inside];
  const crumbs = useInteriorCrumbs();
  const title = useRef<HTMLHeadingElement>(null);
  // The button that led here is gone: the keyboard goes on from the title.
  useEffect(() => title.current?.focus({ preventScroll: true }), [inside]);
  return (
    <div class="interior scroll">
      <Crumbs items={crumbs} />
      <div class="interior-head">
        <h2 ref={title} tabIndex={-1}>{t(`inside.title.${inside}` as 'inside.title.heart')}</h2>
        <LeaveButton />
      </div>
      {interior.axis === 1 && <p class="note">{t(`inside.view.${inside}` as 'inside.view.leg')}</p>}
      <h3 id="overlays">{t(`inside.overlays.${inside}` as 'inside.overlays.heart')}</h3>
      <div class="presets" role="group" aria-labelledby="overlays">
        {interior.overlays.map((id) => (
          <button key={id} type="button" class="chip" aria-pressed={overlays.has(id)} onClick={() => {
            toggleOverlay(id);
            if (!app.get().selection) stage.scene?.spread();
          }}><Tint color={interior.tint?.[id]} />{t(`overlay.${id}`)}</button>
        ))}
      </div>
      {interior.chapters.map((chapter) => (
        <section key={chapter.id}>
          <h3><Tint color={chapter.overlay && interior.tint?.[chapter.overlay]} />{t(`inside.${chapter.id}` as 'inside.chambers')}</h3>
          <ul onMouseLeave={() => preview(null)}>
            {chapter.members.map((id) => {
              const s = atlas.structures.get(id)!;
              const scheme = schemeOf(s);
              return (
                <li key={id}>
                  <button type="button" aria-current={selection === id ? 'true' : undefined} onClick={() => go(id)} onMouseEnter={() => preview(id)} onFocus={() => preview(id)} onBlur={() => preview(null)}>
                    {tx(s.name)}
                    {scheme && <span class="scheme-mark" title={t(`scheme.${scheme}`)}><span class="sr">{t(`scheme.${scheme}`)}</span></span>}
                  </button>
                </li>
              );
            })}
          </ul>
        </section>
      ))}
      <p class="note"><span class="scheme-mark" aria-hidden="true" />{t(`inside.scheme.${inside}` as 'inside.scheme.heart')}</p>
    </div>
  );
}

const clamp = (v: number) => Math.min(1, Math.max(0, v));

/** Position of the plane that opens the organ, in the place where the strata of the body are. */
export function CutControl() {
  const { t } = useI18n();
  const cut = useStore(app, (s) => s.cut);
  const labels = useStore(app, (s) => s.labels);
  const inside = useStore(app, (s) => s.inside)!;
  const say = (key: 'label' | 'hint' | 'value' | 'front' | 'back', n = 0) => t(`cut.${key}.${inside}` as 'cut.value.heart', { n });
  const track = useRef<HTMLDivElement>(null);
  const setFrom = (e: PointerEvent) => {
    const r = track.current!.getBoundingClientRect();
    app.set({ cut: clamp(r.height > r.width ? (e.clientY - r.top) / r.height : (e.clientX - r.left) / r.width) });
  };
  return (
    <div class="strata cut" data-organ={inside} data-dock={labels ? 'left' : 'none'} data-dock-compact="bottom" title={say('hint')}>
      <div
        ref={track}
        class="strata-track"
        role="slider"
        tabIndex={0}
        aria-label={say('label')}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={Math.round(cut * 100)}
        aria-valuetext={cut ? say('value', Math.round(cut * 100)) : t('cut.whole')}
        onPointerDown={(e) => {
          e.currentTarget.setPointerCapture(e.pointerId);
          setFrom(e);
        }}
        onPointerMove={(e) => e.currentTarget.hasPointerCapture(e.pointerId) && setFrom(e)}
        onKeyDown={(e) => {
          if (e.key === 'ArrowDown' || e.key === 'ArrowRight') app.set({ cut: clamp(cut + 0.02) });
          else if (e.key === 'ArrowUp' || e.key === 'ArrowLeft') app.set({ cut: clamp(cut - 0.02) });
          else if (e.key === 'PageDown') app.set({ cut: clamp(cut + 0.1) });
          else if (e.key === 'PageUp') app.set({ cut: clamp(cut - 0.1) });
          else if (e.key === 'Home') app.set({ cut: 0 });
          else if (e.key === 'End') app.set({ cut: 1 });
          else return;
          e.preventDefault();
        }}
      >
        <span class="cut-scale" />
        <span class="strata-removed" style={{ '--peel': cut }} />
        <span class="strata-handle" style={{ '--peel': cut }} />
      </div>
      <div class="cut-names">
        <span>{say('label')}</span>
        <button type="button" tabIndex={-1} onClick={() => app.set({ cut: 0 })}>{say('front')}</button>
        <button type="button" tabIndex={-1} onClick={() => app.set({ cut: 1 })}>{say('back')}</button>
      </div>
    </div>
  );
}
