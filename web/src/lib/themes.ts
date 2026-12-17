import type { Corpus, Kupu } from './data';

/** A theme as written in <corpus>.themes.json. */
export interface ThemeSpec {
  id: string;
  /** Te reo Māori name. */
  name: string;
  /** English name. */
  english: string;
  /** Member words, as spelled in the corpus CSV (phrases with "_"). */
  words: string[];
}

export interface Theme extends ThemeSpec {
  /** Member words found in the corpus, most frequent first. */
  members: Kupu[];
  /** Convex hull of the members in world coordinates, counter-clockwise. */
  hull: [number, number][];
  centroid: [number, number];
  bounds: { x0: number; y0: number; x1: number; y1: number };
}

/** Andrew's monotone chain convex hull. */
export function convexHull(points: [number, number][]): [number, number][] {
  const pts = [...points].sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  if (pts.length < 3) return pts;
  const cross = (o: number[], a: number[], b: number[]) =>
    (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const lower: [number, number][] = [];
  for (const p of pts) {
    while (lower.length >= 2 && cross(lower[lower.length - 2], lower[lower.length - 1], p) <= 0) lower.pop();
    lower.push(p);
  }
  const upper: [number, number][] = [];
  for (let i = pts.length - 1; i >= 0; i--) {
    const p = pts[i];
    while (upper.length >= 2 && cross(upper[upper.length - 2], upper[upper.length - 1], p) <= 0) upper.pop();
    upper.push(p);
  }
  return lower.slice(0, -1).concat(upper.slice(0, -1));
}

/** Resolve theme specs against a corpus; themes with no members are dropped. */
export function buildThemes(specs: ThemeSpec[], items: Kupu[]): Theme[] {
  const byWord = new Map(items.map((k) => [k.word, k]));
  const themes: Theme[] = [];
  for (const spec of specs) {
    const members = spec.words
      .map((w) => byWord.get(w))
      .filter((k): k is Kupu => k !== undefined)
      .sort((a, b) => a.rank - b.rank);
    if (members.length === 0) continue;
    const pts = members.map((k) => [k.x, k.y] as [number, number]);
    let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity, cx = 0, cy = 0;
    for (const [x, y] of pts) {
      x0 = Math.min(x0, x);
      y0 = Math.min(y0, y);
      x1 = Math.max(x1, x);
      y1 = Math.max(y1, y);
      cx += x;
      cy += y;
    }
    themes.push({
      ...spec,
      members,
      hull: convexHull(pts),
      centroid: [cx / pts.length, cy / pts.length],
      bounds: { x0, y0, x1, y1 },
    });
  }
  return themes;
}

const cache = new Map<string, Promise<ThemeSpec[]>>();

/** Load <corpus file>.themes.json; corpora without one have no themes. */
export function loadThemeSpecs(corpus: Corpus): Promise<ThemeSpec[]> {
  let p = cache.get(corpus.id);
  if (!p) {
    const file = corpus.file.replace(/\.csv$/, '.themes.json');
    p = fetch(import.meta.env.BASE_URL + file)
      .then((res) => (res.ok ? (res.json() as Promise<ThemeSpec[]>) : []))
      .catch(() => [] as ThemeSpec[]);
    cache.set(corpus.id, p);
  }
  return p;
}
