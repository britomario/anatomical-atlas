import { useI18n, type MessageKey } from '../i18n';
import { compact } from '../scene/insets';
import { stage } from '../scene/navigate';
import { app, hiddenByUser, resetView, setHidden } from '../state/app';
import { useStore } from '../state/store';
import { Icon } from './icons';

const VIEWS: { key: MessageKey; yaw: number }[] = [
  { key: 'view.front', yaw: 0 },
  { key: 'view.back', yaw: Math.PI },
  { key: 'view.right', yaw: -Math.PI / 2 },
  { key: 'view.left', yaw: Math.PI / 2 },
];

export function Toolbar() {
  const { t } = useI18n();
  const explode = useStore(app, (s) => s.explode);
  const labels = useStore(app, (s) => s.labels);
  const inside = useStore(app, (s) => s.inside);
  const apart = t((inside ? `inside.explode.${inside}` : 'view.explode') as MessageKey);
  // A muscle hidden with its heads counts once.
  const hidden = useStore(app, (s) => new Set(hiddenByUser(s).map((id) => s.atlas!.unitOf(s.atlas!.structures.get(id)!).id)).size);
  return (
    <div class="toolbar" data-dock="bottom">
      <div class="tool-group views" role="group" aria-label={t('view.group')}>
        {VIEWS.map((v) => (
          <button key={v.key} type="button" onClick={() => stage.scene?.face(v.yaw)}>{t(v.key)}</button>
        ))}
      </div>
      <label class="tool-group explode" title={apart}>
        <Icon name="explode" />
        <span class="sr">{apart}</span>
        <input
          type="range"
          min="0"
          max="1"
          step="0.01"
          value={explode}
          style={{ '--v': explode }}
          onInput={(e) => {
            app.set({ explode: Number(e.currentTarget.value) });
            const { inside, selection } = app.get();
            if (inside && (!selection || selection === inside)) stage.scene?.spread();
            else if (!selection) stage.scene?.home(260);
          }}
        />
      </label>
      <div class="tool-group">
        <button type="button" class="square" aria-pressed={labels} aria-label={t('view.labels')} title={t('view.labels')} onClick={() => {
          app.set({ labels: !labels });
          const { selection } = app.get();
          if (inside && !selection) stage.scene?.spread();
          else if (selection) stage.scene?.frame(selection);
          else if (compact.matches) stage.scene?.home(400);
        }}>
          <Icon name="labels" />
        </button>
        <button type="button" class="square" aria-label={t('view.zoomOut')} title={t('view.zoomOut')} onClick={() => stage.scene?.viewer.zoomBy(1.4)}>
          <Icon name="zoomOut" />
        </button>
        <button type="button" class="square" aria-label={t('view.zoomIn')} title={t('view.zoomIn')} onClick={() => stage.scene?.viewer.zoomBy(1 / 1.4)}>
          <Icon name="zoomIn" />
        </button>
        <button
          type="button"
          class="square"
          aria-label={t('view.reset')}
          title={t('view.reset')}
          onClick={() => {
            resetView();
            stage.scene?.home();
          }}
        >
          <Icon name="reset" />
        </button>
      </div>
      {hidden > 0 && (
        <button type="button" class="tool-group restore" onClick={() => setHidden(hiddenByUser(app.get()), false)}>
          <Icon name="eye" />
          {hidden === 1 ? t('action.restoreOne') : t('action.restore', { n: hidden })}
        </button>
      )}
    </div>
  );
}
