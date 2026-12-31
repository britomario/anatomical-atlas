import { useI18n } from '../i18n';
import { go, stage } from '../scene/navigate';
import { leave, select } from '../state/app';

export interface Crumb {
  label: string;
  target: string | null;
  /** What a step does when it is not a plain selection. */
  act?: () => void;
}

export function Crumbs({ items }: { items: Crumb[] }) {
  const { t } = useI18n();
  return (
    <nav class="crumbs" aria-label={t('crumb.label')}>
      <ol>
        <li>
          <button
            type="button"
            onClick={() => {
              leave();
              select(null);
              stage.scene?.home();
            }}
          >
            {t('crumb.body')}
          </button>
        </li>
        {items.map((c, i) => (
          <li key={c.target}>
            {i < items.length - 1 ? <button type="button" onClick={() => (c.act ? c.act() : go(c.target!))}>{c.label}</button> : <span aria-current="page">{c.label}</span>}
          </li>
        ))}
      </ol>
    </nav>
  );
}
