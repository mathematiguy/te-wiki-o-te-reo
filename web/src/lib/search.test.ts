import { describe, expect, it } from 'vitest';
import { parseCsv } from './data';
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
