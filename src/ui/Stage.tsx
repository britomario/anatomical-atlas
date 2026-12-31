import { useEffect, useRef, useState } from 'preact/hooks';
import { organOf, schemeOf } from '../data/interior';
import type { LayerId } from '../data/types';
import { useI18n, type MessageKey } from '../i18n';
import { compact, measureInsets } from '../scene/insets';
import { stage } from '../scene/navigate';
import { Scene, type HoverInfo } from '../scene/scene';
import { nextFrame } from '../viewer/viewer';
import { app, layerMode, select } from '../state/app';
import { useStore } from '../state/store';
import { Labels } from './Labels';

function Tooltip({ hover }: { hover: HoverInfo }) {
  const { t, tx } = useI18n();
  const atlas = useStore(app, (s) => s.atlas)!;
  const { side, structure, inside } = atlas.parts[hover.part];
  const scheme = schemeOf(structure, !!inside);
  const unit = atlas.structures.get(stage.scene!.pickUnit(hover.part))!;
  const flip = hover.x > window.innerWidth - measureInsets().right - 300;
  return (
    <div class={`tooltip${flip ? ' flip' : ''}`} style={{ transform: `translate(${Math.round(hover.x)}px, ${Math.round(hover.y)}px)` }}>
      <div>
        <strong>{tx(unit.name)}</strong>
        {side !== 'M' && <span class="tooltip-side">{t(`side.of${side}`)}</span>}
        {unit.latin && <i lang="la">{unit.latin}</i>}
        {scheme && <span class="tooltip-scheme"><span class="scheme-mark" />{t(`scheme.${scheme}`)}</span>}
      </div>
    </div>
  );
}

/** With the female organs the skin lacks what the model has only in its male form: the view says so. */
function BodyNote() {
  const { t } = useI18n();
  const shown = useStore(app, (s) => s.sex === 'female' && !s.inside && s.focus === 'normal' && layerMode(s, 'skin') !== 'off');
  return shown ? <p class="body-note">{t('view.femaleNote')}</p> : null;
}

function Loading() {
  const { t } = useI18n();
  const loading = useStore(app, (s) => s.loading);
  const ready = useStore(app, (s) => s.sceneReady);
  const layers = useStore(app, (s) => s.layers);
  const inside = useStore(app, (s) => s.inside);
  const wanted = Object.entries(loading).filter(([l]) => {
    const organ = organOf(l as LayerId);
    return organ || inside ? organ === inside : layers[l as LayerId] !== 'off';
  });
  if (!wanted.length) return null;
  const [layer] = wanted[0];
  const done = wanted.reduce((n, [, v]) => n + v, 0) / wanted.length;
  return (
    <div class={`loading${ready ? '' : ' first'}`} role="status">
      <span>{ready ? t('app.loadingLayer', { layer: t(`layer.${layer}` as MessageKey).toLowerCase() }) : t('app.loading')}</span>
      <span class="bar"><span style={{ '--p': done }} /></span>
    </div>
  );
}

export function Stage() {
  const { t } = useI18n();
  const atlas = useStore(app, (s) => s.atlas)!;
  const labels = useStore(app, (s) => s.labels);
  const failure = useStore(app, (s) => s.failure);
  const canvas = useRef<HTMLCanvasElement>(null);
  const [hover, setHover] = useState<HoverInfo | null>(null);
  const [generation, setGeneration] = useState(0);

  useEffect(() => {
    let scene: Scene;
    try {
      scene = new Scene(canvas.current!, atlas, {
        onHover(next) {
          setHover(next);
          scene.highlightPart(next?.part ?? null);
        },
        onPick(part) {
          // The panel opens under the pointer: the name comes back with the next movement.
          setHover(null);
          if (part === null) {
            select(null);
            return;
          }
          const p = atlas.parts[part];
          const { selection } = app.get();
          const region = selection?.startsWith('region:') ? selection.slice(7) : undefined;
          const near = region !== undefined && p.structure.regions?.includes(region) ? { viaRegion: region } : {};
          select(scene.pickUnit(part), { side: p.side === 'M' ? null : p.side, onBody: true, ...near });
        },
        onFrame: () => stage.frames.forEach((f) => f()),
        onContextLost: () => setGeneration((n) => n + 1),
      });
    } catch (error) {
      console.error(error);
      app.set({ failure: 'webgl' });
      return;
    }
    stage.scene = scene;
    scene.viewer.setInsets(measureInsets(), false);
    const { selection } = app.get();
    scene.home(0);
    if (selection) scene.frame(selection, 0);
    const fit = () => nextFrame(() => scene.viewer.setInsets(measureInsets()));
    const layoutKeys = ['selection', 'panel', 'sheet', 'about', 'sheetSize', 'labels', 'inside'] as const;
    const stop = app.subscribe((s, prev) => layoutKeys.some((k) => s[k] !== prev[k]) && fit());
    const onResize = () => {
      scene.viewer.setInsets(measureInsets(), false);
      if (!app.get().selection) scene.home(0);
    };
    window.addEventListener('resize', onResize);
    compact.addEventListener('change', onResize);
    return () => {
      stop();
      window.removeEventListener('resize', onResize);
      compact.removeEventListener('change', onResize);
      stage.scene = null;
      scene.dispose();
    };
  }, [atlas, generation]);

  const onKeyDown = (e: KeyboardEvent) => {
    const viewer = stage.scene?.viewer;
    if (!viewer || e.metaKey || e.ctrlKey) return;
    const across = Number(e.key === 'ArrowRight') - Number(e.key === 'ArrowLeft');
    const up = Number(e.key === 'ArrowUp') - Number(e.key === 'ArrowDown');
    const turn = Math.PI / 12;
    if (across || up) {
      if (e.shiftKey) viewer.camera.pan(-40 * across, 40 * up);
      else viewer.camera.nudge(turn * across, turn * up);
      viewer.invalidate();
    } else if (e.key === '+' || e.key === '=') viewer.zoomBy(1 / 1.25);
    else if (e.key === '-') viewer.zoomBy(1.25);
    else if (e.key === 'Home') stage.scene!.home();
    else return;
    e.preventDefault();
  };

  return (
    <div class="stage">
      {failure === 'webgl' ? (
        <div class="failure" role="alert">
          <h2>{t('error.webgl.title')}</h2>
          <p>{t('error.webgl.body')}</p>
        </div>
      ) : (
        <canvas key={generation} ref={canvas} tabIndex={0} role="application" aria-label={t('view.canvas')} onKeyDown={onKeyDown} />
      )}
      {labels && failure !== 'webgl' && <Labels />}
      {hover && <Tooltip hover={hover} />}
      <BodyNote />
      <Loading />
    </div>
  );
}
