import { fold, type Kupu } from './data';

/** English is searched from this many letters, so short queries find Māori words only. */
const ENGLISH_FROM = 3;

/** Whether `q` starts a word somewhere in `text` (both folded). */
function startsAWord(text: string, q: string): boolean {
  for (let at = text.indexOf(q); at >= 0; at = text.indexOf(q, at + 1)) {
    if (at === 0 || !/[\p{L}\p{N}]/u.test(text[at - 1])) return true;
  }
  return false;
}

/**
 * Find words matching `query`, ignoring case and macrons ("nga" finds "ngā").
 * Ordering: exact match (macrons respected first), then prefix matches, then
 * matches at the start of a later word in a phrase, then other substring
 * matches, then words whose English translation has a word starting with the
 * query ("love" finds aroha). Within each group, more frequent words come first.
 */
export function search(items: Kupu[], query: string, limit = 8): Kupu[] {
  const q = fold(query);
  if (!q) return [];
  const exactRaw = query.trim().toLowerCase().normalize('NFC').replace(/\s+/g, '_');
  const english = q.length >= ENGLISH_FROM;

  const scored: { k: Kupu; s: number }[] = [];
  for (const k of items) {
    let s: number;
    if (k.key === q) s = k.word === exactRaw ? 0 : 1;
    else if (k.key.startsWith(q)) s = 2;
    else {
      const at = k.key.indexOf(q);
      if (at >= 0) s = k.key[at - 1] === ' ' ? 3 : 4;
      else if (english && k.enKey && startsAWord(k.enKey, q)) s = 5;
      else continue;
    }
    scored.push({ k, s });
  }
  scored.sort((a, b) => a.s - b.s || a.k.rank - b.k.rank);
  return scored.slice(0, limit).map((x) => x.k);
}
