export interface Kupu {
  /** Word as it appears in the corpus; phrases are joined with "_". */
  word: string;
  /** Display form: underscores replaced with spaces. */
  label: string;
  /** Macron- and case-folded form used for search. */
  key: string;
  /** Layout position, normalised so the longer side of the layout spans 1. */
  x: number;
  y: number;
  count: number;
  /** 1 = most frequent. */
  rank: number;
  /** English, if the corpus has translations (translations/te-ara-tsne.yaml). */
  tr?: Translation;
  /** Folded English gloss, for searching in English. */
  enKey?: string;
  /** How well the word represents the map around it, by zoom (see salienceAt). */
  sal?: Salience;
}

/** A word's salience scores at the file's zoom levels (shared by every word). */
export interface Salience {
  zooms: number[];
  scores: number[];
}

/** A salience JSON, built by the salience DVC stage (reports/salience/te-ara-tsne.tex). */
export interface SalienceFile {
  zooms: number[];
  words: Record<string, number[]>;
}

/** One word's entry in a translations JSON (built by the build_translations DVC stage). */
export interface Translation {
  /** English gloss; senses separated by ";". Absent for proper nouns and untranslated words. */
  en?: string;
  /** The first sense, when the gloss has more than one: the map's label. */
  short?: string;
  /** A proper noun, not translated: how to write it, and what it is. */
  name?: string;
  about?: string;
  /** The translator was unsure of this one. */
  check?: boolean;
  /** The whole file is an unreviewed draft. */
  draft?: boolean;
}

export interface TranslationsFile {
  status: 'draft' | 'reviewed';
  words: Record<string, Omit<Translation, 'draft'>>;
}

export interface Corpus {
  id: string;
  name: string;
  description: string;
  file: string;
  /** English for the layout's words. */
  translations?: string;
  /** Which words best represent each part of the layout, for choosing labels. */
  salience?: string;
}

export const CORPORA: Corpus[] = [
  // Only the default is shown; others stay reachable with #c=<id> in the URL.
  {
    id: 'niupepa',
    name: 'Niupepa',
    description: 'Historic Māori-language newspapers, t-SNE layout',
    file: 'data/niupepa.csv',
  },
  {
    id: 'te-ara-tsne',
    name: 'Te Ara · t-SNE',
    description: 'Te Ara, the Encyclopedia of New Zealand, t-SNE layout',
    file: 'data/te-ara-tsne.csv',
    translations: 'data/te-ara-tsne.translations.json',
    salience: 'data/te-ara-tsne.salience.json',
  },
  {
    id: 'te-ara-umap',
    name: 'Te Ara · UMAP',
    description: 'Te Ara, the Encyclopedia of New Zealand, UMAP layout',
    file: 'data/te-ara-umap.csv',
    translations: 'data/te-ara-tsne.translations.json', // the same words as the t-SNE layout
  },
];

export const DEFAULT_CORPUS = CORPORA.find((c) => c.id === 'te-ara-tsne')!;

export function findCorpus(id: string | null | undefined): Corpus | undefined {
  return CORPORA.find((c) => c.id === id);
}

/** Lowercase, strip macrons/diacritics, and treat "_" like a space. */
export function fold(s: string): string {
  return s
    .normalize('NFD')
    .replace(/[̀-ͯ]/g, '')
    .toLowerCase()
    .replace(/[_\s]+/g, ' ')
    .trim();
}

export function displayLabel(word: string): string {
  return word.replaceAll('_', ' ');
}

export function dictionaryUrl(word: string): string {
  return 'https://maoridictionary.co.nz/search?keywords=' + encodeURIComponent(displayLabel(word));
}

/**
 * Parse a layout CSV with columns word, x_coord, y_coord, word_count and
 * optionally rank. Coordinates are centred on 0 and scaled uniformly so the
 * layout's aspect ratio is preserved. Result is sorted by rank.
 */
export function parseCsv(text: string): Kupu[] {
  const lines = text.trim().split(/\r?\n/);
  const header = lines[0].split(',').map((h) => h.trim());
  const col = (name: string) => header.indexOf(name);
  const iWord = col('word');
  const iX = col('x_coord');
  const iY = col('y_coord');
  const iCount = col('word_count');
  const iRank = col('rank');
  if (iWord < 0 || iX < 0 || iY < 0 || iCount < 0) {
    throw new Error('CSV is missing one of: word, x_coord, y_coord, word_count');
  }

  const rows: Kupu[] = [];
  for (let i = 1; i < lines.length; i++) {
    const f = lines[i].split(',');
    const word = f[iWord];
    const x = Number(f[iX]);
    const y = Number(f[iY]);
    if (!word || !Number.isFinite(x) || !Number.isFinite(y)) continue;
    rows.push({
      word,
      label: displayLabel(word),
      key: fold(word),
      x,
      y,
      count: Number(f[iCount]) || 0,
      rank: iRank >= 0 ? Number(f[iRank]) : i,
    });
  }

  let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
  for (const r of rows) {
    if (r.x < x0) x0 = r.x;
    if (r.x > x1) x1 = r.x;
    if (r.y < y0) y0 = r.y;
    if (r.y > y1) y1 = r.y;
  }
  const span = Math.max(x1 - x0, y1 - y0) || 1;
  const cx = (x0 + x1) / 2;
  const cy = (y0 + y1) / 2;
  for (const r of rows) {
    r.x = (r.x - cx) / span;
    r.y = (r.y - cy) / span;
  }

  rows.sort((a, b) => a.rank - b.rank);
  return rows;
}

/** Attach each word's translation (and its folded English, for search). */
export function applyTranslations(items: Kupu[], file: TranslationsFile): void {
  const draft = file.status !== 'reviewed';
  for (const k of items) {
    const t = file.words[k.word];
    if (!t) continue;
    k.tr = { ...t, draft };
    if (t.en) k.enKey = fold(t.en);
  }
}

/** The English shown beside a word on the map, in lists and in search: its first sense. */
export function englishShort(k: Kupu): string | undefined {
  return k.tr?.short ?? k.tr?.en;
}

/** Attach each word's salience scores. */
export function applySalience(items: Kupu[], file: SalienceFile): void {
  for (const k of items) {
    const scores = file.words[k.word];
    if (scores && scores.length === file.zooms.length) k.sal = { zooms: file.zooms, scores };
  }
}

/**
 * A word's salience at a zoom level (1 = the map's longer side fills the view), interpolated
 * between the file's levels on a log scale and held flat beyond them; undefined without scores.
 */
export function salienceAt(k: Kupu, zoom: number): number | undefined {
  const s = k.sal;
  if (!s) return undefined;
  const { zooms, scores } = s;
  if (zoom <= zooms[0]) return scores[0];
  const last = zooms.length - 1;
  if (zoom >= zooms[last]) return scores[last];
  let i = 1;
  while (zooms[i] < zoom) i++;
  const t = Math.log(zoom / zooms[i - 1]) / Math.log(zooms[i] / zooms[i - 1]);
  return scores[i - 1] + t * (scores[i] - scores[i - 1]);
}

/** Translations and salience are extras: if one fails to load, the map works without it. */
async function loadOptional<T>(file: string | undefined): Promise<T | null> {
  if (!file) return null;
  try {
    const res = await fetch(import.meta.env.BASE_URL + file);
    if (!res.ok) throw new Error(`${file} (${res.status})`);
    return (await res.json()) as T;
  } catch (e) {
    console.warn('Could not load', file, e);
    return null;
  }
}

const cache = new Map<string, Promise<Kupu[]>>();

export function loadCorpus(corpus: Corpus): Promise<Kupu[]> {
  let p = cache.get(corpus.id);
  if (!p) {
    const translations = loadOptional<TranslationsFile>(corpus.translations);
    const salience = loadOptional<SalienceFile>(corpus.salience);
    p = fetch(import.meta.env.BASE_URL + corpus.file)
      .then((res) => {
        if (!res.ok) throw new Error(`Could not load ${corpus.file} (${res.status})`);
        return res.text();
      })
      .then(parseCsv)
      .then(async (items) => {
        const [tr, sal] = await Promise.all([translations, salience]);
        if (tr) applyTranslations(items, tr);
        if (sal) applySalience(items, sal);
        return items;
      });
    p.catch(() => cache.delete(corpus.id));
    cache.set(corpus.id, p);
  }
  return p;
}

/** The n words closest to `target` in the 2D layout. */
export function nearestInLayout(items: Kupu[], target: Kupu, n: number): Kupu[] {
  const best: { k: Kupu; d: number }[] = [];
  for (const k of items) {
    if (k === target) continue;
    const dx = k.x - target.x;
    const dy = k.y - target.y;
    const d = dx * dx + dy * dy;
    if (best.length < n || d < best[best.length - 1].d) {
      let i = best.length;
      while (i > 0 && best[i - 1].d > d) i--;
      best.splice(i, 0, { k, d });
      if (best.length > n) best.pop();
    }
  }
  return best.map((b) => b.k);
}
