import { error } from '@sveltejs/kit';
import type { PageLoad } from './$types';
import { resolveReaderNavigation } from '$lib/scripture/reader-navigation';

export const load: PageLoad = ({ params }) => {
  if (!/^[1-9]\\d*$/.test(params.chapterOrder)) {
    error(404, 'Chapter not found.');
  }

  const reader = resolveReaderNavigation(params.bookCode, Number(params.chapterOrder));
  if (!reader) error(404, 'Chapter not found.');

  return { reader };
};
