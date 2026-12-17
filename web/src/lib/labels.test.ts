import { describe, expect, it } from 'vitest';
import { parseCsv } from './data';
import { placeLabels, type LabelCandidate } from './labels';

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
