import type { Lang, Reference, SourceCitation } from './types';

const fill = (pattern: string, values: Record<string, unknown>) => pattern.replace(/\{(\w+)\}/g, (_, k: string) => String(values[k] ?? ''));

/** Text and address of a citation, pointing at the passage itself whenever the source allows it. */
export function cite(ref: Reference, source: SourceCitation, lang: Lang) {
  const document = ref.documents?.[source.loc];
  const values = { ...source, ...document, start: source.loc.split('-')[0] };
  return {
    title: ref.title,
    passage: [document?.title, ref.locator && fill(ref.locator[lang], { ...values, loc: source.loc.replace('-', '–') })].filter(Boolean).join(', '),
    href: ref.link ? fill(ref.link, values) : ref.url,
  };
}
