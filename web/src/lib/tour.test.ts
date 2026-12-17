import { describe, expect, it } from 'vitest';
import { DEFAULT_CORPUS, parseCsv } from './data';
import { TOUR_STEPS } from './tour';
import defaultCsv from '../../public/data/te-ara-tsne.csv?raw';
import defaultThemes from '../../public/data/te-ara-tsne.themes.json';

describe('tour', () => {
  it('is written for the default corpus', () => {
    expect(DEFAULT_CORPUS.file).toBe('data/te-ara-tsne.csv');
  });

  it('only refers to words in the default corpus', () => {
    const words = new Set(parseCsv(defaultCsv).map((k) => k.word));
    const used = TOUR_STEPS.flatMap((s) => [s.focus?.word, s.select]).filter((w): w is string => !!w);
    expect(used.filter((w) => !words.has(w))).toEqual([]);
  });

  it('only refers to themes in the default themes file', () => {
    const ids = new Set(defaultThemes.map((t) => t.id));
    const used = TOUR_STEPS.map((s) => s.theme).filter((t): t is string => !!t);
    expect(used.length).toBeGreaterThan(0);
    expect(used.filter((t) => !ids.has(t))).toEqual([]);
  });
});
