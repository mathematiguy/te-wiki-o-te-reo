/**
 * The website's text, from src/content/text.yaml (edit the words there, not here).
 *
 *   T.search.placeholder                    a piece of text
 *   fill(T.word_card.stats, { rank: 3 })    with its {placeholders} filled in
 *   md(fill(T.about.text))                  a Markdown text as HTML, for {@html}
 *
 * {words}, {themes} and {themed_words} are filled from the loaded data (App.svelte sets `counts`),
 * so numbers in the text stay right when the data changes. text.test.ts checks that every
 * T.<name> the code uses exists in the YAML, and which placeholders each text may use.
 */
import text from '../content/text.yaml';
import type { TourStep } from './tour';

interface Labelled {
  label: string;
  screen_reader: string;
}

export interface SiteText {
  page: {
    title: string;
    description: string;
    loading: string;
    wordmark: string;
    wordmark_screen_reader: string;
    map_description: string;
  };
  search: { placeholder: string; no_matches: string; screen_reader: string; clear: string };
  buttons: {
    themes: string;
    english: Labelled;
    about: Labelled;
    tour: Labelled;
    zoom_in: Labelled;
    zoom_out: Labelled;
  };
  themes_list: {
    heading: string;
    heading_english: string;
    filter_placeholder: string;
    filter_screen_reader: string;
    no_matches: string;
    close: string;
  };
  word_card: {
    stats: string;
    proper_noun: string;
    no_translation: string;
    unsure: string;
    draft: string;
    dictionary: string;
    nearby: string;
    close: string;
    screen_reader: string;
  };
  theme_card: { kind: string; count: string; more: string; fewer: string; close: string; screen_reader: string };
  tour: {
    buttons: { skip: string; close: string; back: string; next: string; first_next: string; last_next: string };
    steps: TourStep[];
  };
  about: {
    heading: string;
    close: string;
    tabs_screen_reader: string;
    tab: string;
    text: string;
    replay_tour: string;
    source_heading: string;
    source: string;
    licence: string;
    nerds_tab: string;
    nerds: { heading: string; text: string }[];
    me_tab: string;
    me: string;
  };
}

export const T = text as SiteText;

/** Counts from the loaded data, for {words}, {themes} and {themed_words}. */
export const counts = $state({ words: 0, themes: 0, themed_words: 0 });

const format = (v: number | string) => (typeof v === 'number' ? v.toLocaleString('en-NZ') : v);

/** Fill a text's {placeholders}: the data counts, plus any given here. Unknown ones are left as written. */
export function fill(template: string, values: Record<string, number | string> = {}): string {
  const all: Record<string, number | string> = { ...counts, ...values };
  return template.replace(/\{(\w+)\}/g, (whole, name: string) => {
    if (!(name in all)) return whole;
    const v = all[name];
    return v === 0 && name in counts && !(name in values) ? '…' : format(v);
  });
}

const escape = (s: string) =>
  s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

/**
 * A little Markdown, as HTML: paragraphs (blank lines), `code`, [links](https://...), **bold**, *italic*.
 * The text is escaped first, so only these become HTML.
 */
export function md(source: string): string {
  return source
    .trim()
    .split(/\n\s*\n/)
    .map((para) => {
      // A backslash at the end of a line keeps the line break; other line breaks become spaces.
      const BR = '\u0000';
      let h = escape(para.replace(/\s*\\[ \t]*\n\s*/g, BR).replace(/\s*\n\s*/g, ' ')).replaceAll(BR, '<br />');
      h = h.replace(/`([^`]+)`/g, '<code>$1</code>');
      h = h.replace(/\[([^\]]+)\]\((mailto:[^)\s]+)\)/g, '<a href="$2">$1</a>');
      h = h.replace(/\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)/g, (_, label: string, url: string) => {
        const rel = url.includes('creativecommons.org/licenses') ? 'noopener license' : 'noopener';
        return `<a href="${url}" target="_blank" rel="${rel}">${label}</a>`;
      });
      h = h.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
      h = h.replace(/\*([^*]+)\*/g, '<em>$1</em>');
      return `<p>${h}</p>`;
    })
    .join('\n');
}

/** Markdown reduced to plain text (for checks and for places that cannot show HTML). */
export function plain(source: string): string {
  return md(source)
    .replace(/<[^>]+>/g, '')
    .replace(/&quot;/g, '"')
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>')
    .replace(/&amp;/g, '&');
}
