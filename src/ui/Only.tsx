import type { Sex } from '../data/types';
import { useI18n } from '../i18n';

/** Marks, in every list, what the chosen genital organs leave out of the body and of the counts. */
export function Only({ sex }: { sex: Sex }) {
  const { t } = useI18n();
  // The space keeps it apart from the name when the row is read aloud.
  return <>{' '}<span class="only" title={t('only.help')}>{t(`only.${sex}`)}</span></>;
}
