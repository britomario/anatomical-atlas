import { HTML_LANG, useI18n } from '../i18n';
import { app, setLang, setTheme } from '../state/app';
import { useStore } from '../state/store';
import { Icon } from './icons';

export function LangSwitch() {
  const { t, lang } = useI18n();
  return (
    <div class="lang" role="group" aria-label={t('lang.switch')}>
      {(['pt', 'en'] as const).map((l) => (
        <button key={l} type="button" lang={HTML_LANG[l]} aria-pressed={lang === l} title={t(`lang.${l}`)} onClick={() => setLang(l)}>{l.toUpperCase()}</button>
      ))}
    </div>
  );
}

export function ThemeSwitch() {
  const { t } = useI18n();
  const theme = useStore(app, (s) => s.theme);
  const next = theme === 'dark' ? 'light' : 'dark';
  return <button type="button" class="ghost" aria-label={t(`theme.${next}`)} title={t(`theme.${next}`)} onClick={() => setTheme(next)}><Icon name={next === 'light' ? 'sun' : 'moon'} /></button>;
}
