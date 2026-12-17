import { describe, expect, it } from 'vitest';
import { T, fill, md, plain } from './text.svelte';

// Every source file, to find the T.<name> each one uses.
const sources = import.meta.glob(['../**/*.svelte', '../**/*.ts', '!../**/*.test.ts'], {
  query: '?raw',
  import: 'default',
  eager: true,
}) as Record<string, string>;

function lookup(path: string[]): unknown {
  return path.reduce<unknown>((v, k) => (v && typeof v === 'object' ? (v as Record<string, unknown>)[k] : undefined), T);
}

/** Every string in the text file, with its path (tour.steps.0.body). */
function strings(v: unknown = T, path: string[] = []): [string, string][] {
  if (typeof v === 'string') return [[path.join('.'), v]];
  if (v && typeof v === 'object') return Object.entries(v).flatMap(([k, x]) => strings(x, [...path, k]));
  return [];
}

// The placeholders each text may use: the data counts everywhere, plus these.
const DATA = ['words', 'themes', 'themed_words'];
const OWN: Record<string, string[]> = {
  'word_card.stats': ['rank', 'total', 'count'],
  'theme_card.count': ['count'],
  'theme_card.more': ['more'],
};

describe('site text (src/content/text.yaml)', () => {
  it('has every text the code uses', () => {
    const missing: string[] = [];
    for (const [file, code] of Object.entries(sources)) {
      for (const m of code.matchAll(/\bT((?:\.[a-z_]+)+)/g)) {
        if (typeof lookup(m[1].slice(1).split('.')) !== 'string' && !/\.(steps|nerds)$/.test(m[1])) {
          missing.push(`${file}: T${m[1]}`);
        }
      }
    }
    expect(missing).toEqual([]);
  });

  it('only uses placeholders the site fills in', () => {
    const bad = strings()
      .flatMap(([path, s]) => [...s.matchAll(/\{(\w+)\}/g)].map((m) => [path, m[1]] as const))
      .filter(([path, name]) => !DATA.includes(name) && !(OWN[path] ?? []).includes(name));
    expect(bad).toEqual([]);
  });

  it('keeps the Manatū Taonga licence wording exactly', () => {
    expect(plain(T.about.licence)).toBe(
      'Licensed by Manatū Taonga Ministry for Culture and Heritage for re-use under the ' +
        'Creative Commons Attribution-NonCommercial 3.0 New Zealand Licence.',
    );
    expect(md(T.about.licence)).toContain('href="http://creativecommons.org/licenses/by-nc/3.0/nz/"');
  });

  it('gives every tour step a title, a body and a placement', () => {
    for (const s of T.tour.steps) {
      expect(s.title).toBeTruthy();
      expect(s.body).toBeTruthy();
      expect(['bottom', 'top', 'center']).toContain(s.placement);
    }
  });
});

describe('fill', () => {
  it('fills placeholders, formats numbers, leaves unknown ones', () => {
    expect(fill('Rank {rank} of {total} {x}', { rank: 3, total: 3560 })).toBe('Rank 3 of 3,560 {x}');
  });

  it('shows … for data counts not loaded yet', () => {
    expect(fill('{words} kupu')).toBe('… kupu');
  });
});

describe('md', () => {
  it('keeps a line break after a trailing backslash', () => {
    expect(md('Ko Waimā te awa, \\\nKo Ngāpuhi te iwi.\nTīhei')).toBe(
      '<p>Ko Waimā te awa,<br />Ko Ngāpuhi te iwi. Tīhei</p>',
    );
  });
  it('makes mailto links without opening a new tab', () => {
    expect(md('[me](mailto:a@b.nz)')).toBe('<p><a href="mailto:a@b.nz">me</a></p>');
  });
  it('makes paragraphs, links, emphasis and code', () => {
    expect(md('A *b* `c`\nd\n\n[e](https://x.nz) **f**')).toBe(
      '<p>A <em>b</em> <code>c</code> d</p>\n<p><a href="https://x.nz" target="_blank" rel="noopener">e</a> <strong>f</strong></p>',
    );
  });

  it('escapes HTML in the text', () => {
    expect(md('<script>x</script> & "y"')).toBe('<p>&lt;script&gt;x&lt;/script&gt; &amp; &quot;y&quot;</p>');
  });

  it('keeps underscores in words (kōrero_tuku_iho)', () => {
    expect(md('`kōrero_tuku_iho`')).toBe('<p><code>kōrero_tuku_iho</code></p>');
  });
});
