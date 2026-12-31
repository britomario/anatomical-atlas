import { useI18n, type MessageKey } from '../i18n';
import { app, applyPreset, LAYER_GROUPS, layerMode, PRESETS, setLayer, setSex, type LayerMode } from '../state/app';
import { useStore } from '../state/store';
import { Icon } from './icons';
import { LAYER_COLOR } from './palette';

const MODES: { id: LayerMode; key: MessageKey }[] = [
  { id: 'on', key: 'layers.modeOn' },
  { id: 'ghost', key: 'layers.modeGhost' },
  { id: 'off', key: 'layers.modeOff' },
];

export function Layers() {
  const { t, tx } = useI18n();
  const state = useStore(app, (s) => s);
  const { layers, loading, sex } = state;
  const preset = PRESETS.find((p) => Object.entries(p.layers).every(([l, m]) => layers[l as keyof typeof layers] === m))?.id;
  return (
    <div class="layers">
      <section class="presets" aria-label={t('layers.presets')}>
        {PRESETS.map((p) => (
          <button key={p.id} type="button" class="chip" aria-pressed={preset === p.id} onClick={() => applyPreset(p.id)}>
            {t(`preset.${p.id}` as MessageKey)}
          </button>
        ))}
      </section>
      {state.focus === 'isolate' && (
        <p class="pending">
          {t('layers.isolated', { name: tx(state.atlas!.nameOf(state.selection!)) })}{' '}
          <button type="button" class="text-link" onClick={() => app.set({ focus: 'normal' })}>{t('layers.showRest')}</button>
        </p>
      )}
      {LAYER_GROUPS.map((group) => (
        <section key={group.id} class="layer-group">
          <h3>{t(`group.${group.id}` as MessageKey)}</h3>
          {group.layers.map((layer) => {
            const name = t(`layer.${layer}` as MessageKey);
            const mode = layerMode(state, layer);
            const progress = loading[layer];
            return (
              <fieldset key={layer} class={`layer layer-${mode}`} style={{ '--swatch': LAYER_COLOR[layer] }}>
                <legend>{name}</legend>
                <span class="layer-name" aria-hidden="true">
                  <span class="swatch" />
                  {name}
                  {progress !== undefined && mode !== 'off' && <span class="progress" style={{ '--p': progress }} />}
                </span>
                <span class="modes">
                  {MODES.map((m) => (
                    <label key={m.id} title={t(m.key)}>
                      <input type="radio" name={`layer-${layer}`} checked={mode === m.id} onChange={() => setLayer(layer, m.id)} />
                      <span class={`mode mode-${m.id}`}>
                        {m.id === 'off' ? <Icon name="eyeOff" size={15} /> : <Icon name="eye" size={15} />}
                      </span>
                      <span class="sr">{t(m.key)}</span>
                    </label>
                  ))}
                </span>
              </fieldset>
            );
          })}
          {group.id === 'organs' && (
            <>
              <fieldset class="layer sex" aria-describedby="sex-note">
                <legend>{t('layers.sex')}</legend>
                <span class="layer-name" aria-hidden="true">{t('layers.sex')}</span>
                <span class="segmented">
                  {(['male', 'female'] as const).map((v) => (
                    <label key={v}>
                      <input type="radio" name="sex" checked={sex === v} onChange={() => setSex(v)} />
                      <span>{t(`layers.${v}`)}</span>
                    </label>
                  ))}
                </span>
              </fieldset>
              <p id="sex-note" class="note">{t('layers.sexNote')}</p>
            </>
          )}
        </section>
      ))}
      <p class="note">{t('layers.note')}</p>
    </div>
  );
}
