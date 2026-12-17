import { describe, expect, it } from 'vitest';
import { parseCsv } from './data';
import { buildThemes, convexHull, type ThemeSpec } from './themes';
import defaultCsv from '../../public/data/te-ara-tsne.csv?raw';
import defaultThemes from '../../public/data/te-ara-tsne.themes.json';

describe('convexHull', () => {
  it('drops interior points', () => {
    const hull = convexHull([
      [0, 0],
      [2, 0],
      [2, 2],
      [0, 2],
      [1, 1],
    ]);
    expect(hull).toHaveLength(4);
    expect(hull).not.toContainEqual([1, 1]);
  });

  it('copes with fewer than three points', () => {
    expect(convexHull([[1, 1]])).toEqual([[1, 1]]);
  });
});

describe('buildThemes', () => {
  const items = parseCsv(defaultCsv);

  it('resolves members most-frequent first and skips unknown words', () => {
    const specs: ThemeSpec[] = [
      { id: 'a', name: 'A', english: 'A', words: ['weka', 'kererū', 'not-a-word'] },
      { id: 'empty', name: 'E', english: 'E', words: ['not-a-word'] },
    ];
    const [a, ...rest] = buildThemes(specs, items);
    expect(a.members.map((k) => k.word)).toEqual(['kererū', 'weka']);
    expect(rest).toEqual([]);
  });

  it('the shipped themes use real words, unique ids, and stay compact', () => {
    const specs = defaultThemes as ThemeSpec[];
    const words = new Set(items.map((k) => k.word));
    expect(specs.flatMap((t) => t.words).filter((w) => !words.has(w))).toEqual([]);
    expect(new Set(specs.map((t) => t.id)).size).toBe(specs.length);
    for (const t of buildThemes(specs, items)) {
      // Layout spans 1 world unit; a theme should be a local neighbourhood.
      const size = Math.max(t.bounds.x1 - t.bounds.x0, t.bounds.y1 - t.bounds.y0);
      expect(size, t.id).toBeLessThan(0.16);
    }
  });

  it('no shipped theme outline swallows another theme', () => {
    const themes = buildThemes(defaultThemes as ThemeSpec[], items);
    const inside = (hull: [number, number][], [px, py]: [number, number]) =>
      hull.length >= 3 &&
      hull.every(([x0, y0], i) => {
        const [x1, y1] = hull[(i + 1) % hull.length];
        return (x1 - x0) * (py - y0) - (y1 - y0) * (px - x0) >= 0;
      });
    const clashes: string[] = [];
    for (const a of themes) {
      for (const b of themes) {
        if (a === b) continue;
        const n = b.members.filter((k) => inside(a.hull, [k.x, k.y])).length;
        if (n >= 3) clashes.push(`${a.id} contains ${n} words of ${b.id}`);
      }
    }
    expect(clashes).toEqual([]);
  });

  it('no word belongs to two themes', () => {
    const all = (defaultThemes as ThemeSpec[]).flatMap((t) => t.words);
    expect(all.length).toBe(new Set(all).size);
  });
});
