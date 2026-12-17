import { describe, expect, it } from 'vitest';
import { dictionaryUrl, fold, nearestInLayout, parseCsv, applyTranslations, englishShort, applySalience, salienceAt } from './data';

const CSV = `word,x_coord,y_coord,word_count,rank
te,0,0,100,1
ngā,10,5,50,2
kōrero_tuku_iho,4,1,20,3
`;

describe('parseCsv', () => {
  it('parses rows and derives label and search key', () => {
    const rows = parseCsv(CSV);
    expect(rows.map((r) => r.word)).toEqual(['te', 'ngā', 'kōrero_tuku_iho']);
    expect(rows[2].label).toBe('kōrero tuku iho');
    expect(rows[1].key).toBe('nga');
  });

  it('centres coordinates and scales uniformly by the longer side', () => {
    const [te, nga] = parseCsv(CSV);
    expect(te.x).toBeCloseTo(-0.5);
    expect(nga.x).toBeCloseTo(0.5);
    // y span is 5 of the 10-wide box, so it stays at half scale.
    expect(nga.y - te.y).toBeCloseTo(0.5);
  });

  it('falls back to row order when there is no rank column', () => {
    const rows = parseCsv('word,x_coord,y_coord,word_count\na,0,0,5\nb,1,1,3\n');
    expect(rows.map((r) => r.rank)).toEqual([1, 2]);
  });

  it('rejects files missing required columns', () => {
    expect(() => parseCsv('word,x\na,1\n')).toThrow();
  });
});

describe('fold', () => {
  it('strips macrons and treats underscores as spaces', () => {
    expect(fold('Kōrero_Tuku_Iho')).toBe('korero tuku iho');
  });
});

describe('dictionaryUrl', () => {
  it('replaces every underscore in phrases', () => {
    expect(dictionaryUrl('kōrero_tuku_iho')).toBe(
      'https://maoridictionary.co.nz/search?keywords=k%C5%8Drero%20tuku%20iho',
    );
  });
});

describe('nearestInLayout', () => {
  it('returns the closest words, nearest first, excluding the target', () => {
    const rows = parseCsv(CSV);
    expect(nearestInLayout(rows, rows[0], 2).map((r) => r.word)).toEqual(['kōrero_tuku_iho', 'ngā']);
  });
});

describe('applyTranslations', () => {
  const rows = () =>
    parseCsv(`word,x_coord,y_coord,word_count,rank
i,0,0,9,1
kooti,1,1,5,2
matika,2,2,1,3
`);

  it('attaches glosses, names and the draft flag, and folds English for search', () => {
    const [i, kooti, matika] = rows();
    applyTranslations([i, kooti, matika], {
      status: 'draft',
      words: {
        i: { en: 'at, in; (past tense)', short: 'at, in' },
        kooti: { name: 'Te Kooti', about: 'Ringatū founder' },
        matika: { check: true },
      },
    });
    expect(i.tr).toEqual({ en: 'at, in; (past tense)', short: 'at, in', draft: true });
    expect(i.enKey).toBe('at, in; (past tense)');
    expect(englishShort(i)).toBe('at, in');
    expect(englishShort(kooti)).toBeUndefined();
    expect(kooti.enKey).toBeUndefined();
    expect(matika.tr?.check).toBe(true);
  });

  it('marks a reviewed file as not draft, and leaves unknown words alone', () => {
    const [i, kooti] = rows();
    applyTranslations([i, kooti], { status: 'reviewed', words: { i: { en: 'at' } } });
    expect(i.tr).toEqual({ en: 'at', draft: false });
    expect(englishShort(i)).toBe('at');
    expect(kooti.tr).toBeUndefined();
  });
});

describe('salience', () => {
  const rows = () =>
    parseCsv(`word,x_coord,y_coord,word_count,rank
te,0,0,9,1
manu,1,1,5,2
`);

  it('interpolates between zoom levels on a log scale, flat beyond them', () => {
    const [te, manu] = rows();
    applySalience([te, manu], { zooms: [2, 8], words: { te: [1, 3] } });
    expect(salienceAt(te, 1)).toBe(1);
    expect(salienceAt(te, 2)).toBe(1);
    expect(salienceAt(te, 4)).toBeCloseTo(2);
    expect(salienceAt(te, 8)).toBe(3);
    expect(salienceAt(te, 100)).toBe(3);
    expect(salienceAt(manu, 4)).toBeUndefined();
  });

  it('ignores scores that do not match the zoom levels', () => {
    const [te] = rows();
    applySalience([te], { zooms: [2, 8], words: { te: [1] } });
    expect(te.sal).toBeUndefined();
  });
});
