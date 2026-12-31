import type { Bilingual, Lang } from '../data/types';
import { app } from '../state/app';
import { useStore } from '../state/store';
import en from './en.json';
import pt from './pt.json';

export type MessageKey = keyof typeof pt;
const messages: Record<Lang, Record<MessageKey, string>> = { pt, en };
export const HTML_LANG: Record<Lang, string> = { pt: 'pt-BR', en: 'en' };

export type Params = Record<string, string | number>;
export const translate = (lang: Lang, key: MessageKey, params?: Params) =>
  params ? messages[lang][key].replace(/\{(\w+)\}/g, (_, name: string) => String(params[name])) : messages[lang][key];

export function useI18n() {
  const lang = useStore(app, (s) => s.lang);
  return {
    lang,
    t: (key: MessageKey, params?: Params) => translate(lang, key, params),
    /** Text stored in both languages in the content files. */
    tx: (text: Bilingual) => text[lang],
    number: (n: number) => n.toLocaleString(HTML_LANG[lang]),
  };
}
