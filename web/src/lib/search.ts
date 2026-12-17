import { fold, type Kupu } from './data';

/**
 * Find words matching `query`, ignoring case and macrons ("nga" finds "ngā").
 * Ordering: exact match (macrons respected first), then prefix matches, then
 * matches at the start of a later word in a phrase, then other substring
 * matches. Within each group, more frequent words come first.
 */
export function search(items: Kupu[], query: string, limit = 8): Kupu[] {
  const q = fold(query);
  if (!q) return [];
  const exactRaw = query.trim().toLowerCase().replace(/\s+/g, '_');

  const scored: { k: Kupu; s: number }[] = [];
  for (const k of items) {
    let s: number;
    if (k.key === q) s = k.word === exactRaw ? 0 : 1;
    else if (k.key.startsWith(q)) s = 2;
    else {
      const at = k.key.indexOf(q);
      if (at < 0) continue;
      s = k.key[at - 1] === ' ' ? 3 : 4;
    }
    scored.push({ k, s });
  }
  scored.sort((a, b) => a.s - b.s || a.k.rank - b.k.rank);
  return scored.slice(0, limit).map((x) => x.k);
}
