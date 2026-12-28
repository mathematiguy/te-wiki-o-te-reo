import { describe, expect, it } from 'vitest';
import { applyTranslations, parseCsv } from './data';
import { search } from './search';

const items = parseCsv(`word,x_coord,y_coord,word_count,rank
te,0,0,900,1
ngā,0,0,800,2
nga,0,0,10,7
ngākau,0,0,500,3
kōrero_tuku_iho,0,0,100,4
tikanga_tuku_iho,0,0,90,5
waitangi,0,0,80,6
`);

const words = (q: string) => search(items, q).map((k) => k.word);

describe('search', () => {
  it('ignores macrons and ranks exact matches first', () => {
    expect(words('nga')).toEqual(['nga', 'ngā', 'ngākau', 'tikanga_tuku_iho']);
    expect(words('ngā')).toEqual(['ngā', 'nga', 'ngākau', 'tikanga_tuku_iho']);
  });

  it('prefers the exact macron spelling even when the macron is a combining mark', () => {
    const list = parseCsv(`word,x_coord,y_coord,word_count,rank
ki,0,0,800,1
kī,0,0,10,2
`);
    expect(search(list, 'ki\u0304').map((k) => k.word)).toEqual(['kī', 'ki']);
  });

  it('matches phrases typed with spaces or underscores', () => {
    expect(words('korero tuku')).toEqual(['kōrero_tuku_iho']);
    expect(words('korero_tuku')).toEqual(['kōrero_tuku_iho']);
  });

  it('puts word-start matches inside phrases before other substrings', () => {
    expect(words('tuku')).toEqual(['kōrero_tuku_iho', 'tikanga_tuku_iho']);
    expect(words('tangi')).toEqual(['waitangi']);
  });

  it('returns nothing for a blank query and respects the limit', () => {
    expect(words('   ')).toEqual([]);
    expect(search(items, 'a', 2)).toHaveLength(2);
  });
});

describe('search in English', () => {
  const list = parseCsv(`word,x_coord,y_coord,word_count,rank
aroha,0,0,90,1
kai,0,0,80,2
loveli,0,0,5,3
kaimoana,0,0,4,4
`);
  applyTranslations(list, {
    status: 'draft',
    words: { aroha: { en: 'love, compassion' }, kai: { en: 'food; eat' }, kaimoana: { en: 'seafood' } },
  });
  const find = (q: string) => search(list, q).map((k) => k.word);

  it('finds a word by the start of a word in its English, after Māori matches', () => {
    expect(find('love')).toEqual(['loveli', 'aroha']);
    expect(find('compass')).toEqual(['aroha']);
    expect(find('food')).toEqual(['kai']);
  });

  it('does not match inside an English word, or for short queries', () => {
    expect(find('ood')).toEqual([]);
    expect(find('ea')).toEqual([]);
  });
});
