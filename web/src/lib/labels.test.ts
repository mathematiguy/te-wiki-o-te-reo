import { describe, expect, it } from 'vitest';
import { applySalience, parseCsv } from './data';
import { bySalience, placeLabels, type LabelCandidate } from './labels';

const [a, b, c] = parseCsv(`word,x_coord,y_coord,word_count,rank
alpha,0,0,3,1
beta,1,1,2,2
gamma,2,2,1,3
`);

const opts = {
  width: 400,
  height: 300,
  budget: 10,
  fontSize: 10,
  measure: (t: string) => t.length * 6,
};

describe('placeLabels', () => {
  it('tries the left side when the right is taken, then skips the label', () => {
    const cands: LabelCandidate[] = [
      { item: a, x: 100, y: 100, r: 2 },
      { item: b, x: 100, y: 102, r: 2 },
      { item: c, x: 100, y: 101, r: 2 },
    ];
    const placed = placeLabels(cands, opts);
    expect(placed.map((l) => l.item.word)).toEqual(['alpha', 'beta']);
    expect(placed[0].x0).toBeGreaterThan(100);
    expect(placed[1].x1).toBeLessThan(100);
  });

  it('flips a label to the left of its point near the right edge', () => {
    const [l] = placeLabels([{ item: a, x: 395, y: 100, r: 2 }], opts);
    expect(l.x1).toBeLessThanOrEqual(395);
  });

  it('always places forced labels first and respects the budget', () => {
    const cands: LabelCandidate[] = [
      { item: b, x: 100, y: 100, r: 2 },
      { item: a, x: 300, y: 200, r: 2 },
      { item: c, x: 200, y: 50, r: 2 },
    ];
    // beta is forced, so its normal candidate is not placed twice.
    const placed = placeLabels(cands, { ...opts, budget: 1, forced: [{ item: b, x: 100, y: 100, r: 2 }] });
    expect(placed.map((l) => [l.item.word, l.emphasis])).toEqual([
      ['beta', true],
      ['alpha', false],
    ]);
  });

  it('avoids blocked areas', () => {
    const blocked = [{ x0: 0, y0: 90, x1: 400, y1: 110 }];
    expect(placeLabels([{ item: a, x: 100, y: 100, r: 2 }], { ...opts, blocked })).toEqual([]);
  });
});

describe('placeLabels with a second line', () => {
  it('makes room below the label for its English, and widens to fit it', () => {
    const [plain] = placeLabels([{ item: a, x: 100, y: 100, r: 2 }], opts);
    const [two] = placeLabels([{ item: a, x: 100, y: 100, r: 2 }], {
      ...opts,
      sub: () => 'a much longer gloss',
      subFontSize: 8,
      measureSub: (t: string) => t.length * 5,
    });
    expect(two.sub).toBe('a much longer gloss');
    expect(two.y0).toBe(plain.y0);
    expect(two.y1).toBe(plain.y1 + 1 + 8);
    expect(two.x1 - two.x0).toBeGreaterThan(plain.x1 - plain.x0);
    expect(plain.sub).toBeUndefined();
    expect(plain.text).toBe('alpha');
  });

  it('can label with other text, measuring that instead', () => {
    const [plain] = placeLabels([{ item: a, x: 100, y: 100, r: 2 }], opts);
    const [en] = placeLabels([{ item: a, x: 100, y: 100, r: 2 }], { ...opts, text: () => 'first letter', sub: (k) => k.label });
    expect([en.text, en.sub]).toEqual(['first letter', 'alpha']);
    expect(en.x1 - en.x0).toBeGreaterThan(plain.x1 - plain.x0);
  });

  it('lets the taller box block a label just below', () => {
    const cands: LabelCandidate[] = [
      { item: a, x: 100, y: 100, r: 2 },
      { item: b, x: 100, y: 113, r: 2 },
    ];
    expect(placeLabels(cands, opts)).toHaveLength(2);
    const withSub = placeLabels(cands, { ...opts, sub: (k) => (k === a ? 'gloss' : undefined) });
    expect(withSub.map((l) => l.item.word)).toEqual(['alpha', 'beta']);
    expect(withSub[1].x1).toBeLessThan(100); // pushed to the left side
  });
});

describe('placeLabels clearance', () => {
  it('keeps the given space between labels', () => {
    const cands: LabelCandidate[] = [
      { item: a, x: 100, y: 100, r: 2 },
      { item: b, x: 300, y: 116, r: 2 },
      { item: c, x: 100, y: 116, r: 2 },
    ];
    // Without clearance gamma fits just below alpha; with 8px it does not.
    expect(placeLabels(cands, opts).map((l) => l.item.word)).toEqual(['alpha', 'beta', 'gamma']);
    const spaced = placeLabels(cands, { ...opts, clearance: { x: 8, y: 8 } });
    expect(spaced.map((l) => l.item.word)).toEqual(['alpha', 'beta']);
  });
});

describe('placeLabels sticky', () => {
  it('keeps labels that were showing, on the same side, ahead of more frequent words', () => {
    const cands: LabelCandidate[] = [
      { item: a, x: 100, y: 100, r: 2 },
      { item: b, x: 100, y: 102, r: 2 },
    ];
    // Normally alpha (first) takes the right, beta the left.
    expect(placeLabels(cands, opts).map((l) => [l.item.word, l.side])).toEqual([
      ['alpha', 1],
      ['beta', -1],
    ]);
    // If beta was showing on the right, it keeps that spot and alpha goes left.
    const kept = placeLabels(cands, { ...opts, sticky: new Map([[b, 1 as const]]) });
    expect(kept.map((l) => [l.item.word, l.side])).toEqual([
      ['beta', 1],
      ['alpha', -1],
    ]);
  });

  it('drops a sticky label that no longer fits, and still respects the budget', () => {
    const [l] = placeLabels([{ item: a, x: 395, y: 100, r: 2 }], { ...opts, sticky: new Map([[a, 1 as const]]) });
    expect(l.side).toBe(-1);
    const cands: LabelCandidate[] = [
      { item: a, x: 100, y: 100, r: 2 },
      { item: b, x: 300, y: 200, r: 2 },
    ];
    expect(placeLabels(cands, { ...opts, budget: 1, sticky: new Map([[b, 1 as const]]) }).map((x) => x.item.word)).toEqual(['beta']);
  });
});

describe('bySalience', () => {
  it('orders by salience at the zoom, words without a score last, and leaves unscored lists alone', () => {
    const [p, q, r] = parseCsv(`word,x_coord,y_coord,word_count,rank
p,0,0,3,1
q,1,1,2,2
r,2,2,1,3
`);
    const cands = [p, q, r].map((item) => ({ item, x: 0, y: 0, r: 1 }));
    expect(bySalience(cands, 4)).toBe(cands);
    applySalience([p, q], { zooms: [2, 8], words: { p: [3, 1], q: [1, 3] } });
    expect(bySalience(cands, 2).map((c) => c.item.word)).toEqual(['p', 'q', 'r']);
    expect(bySalience(cands, 8).map((c) => c.item.word)).toEqual(['q', 'p', 'r']);
  });
});
