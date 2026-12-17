/**
 * The first-visit guided tour. Edit the steps here: text, order, and which
 * part of the map each one visits. Words and theme ids must
 * exist in the default corpus (Te Ara t-SNE) and its themes file; tour.test.ts
 * checks this.
 */
export interface TourStep {
  title: string;
  body: string;
  /** Where the tour card sits: over the map's lower edge, under the search bar, or centred. */
  placement: 'bottom' | 'top' | 'center';
  /** UI element to outline (matches a data-tour attribute). */
  target?: 'search' | 'controls' | 'card' | 'themes';
  /** Open this theme (id from the themes file): outline it and fit it on screen. */
  theme?: string;
  /** Fly to this word at this zoom and highlight its neighbourhood. */
  focus?: { word: string; zoom: number; neighbours?: number };
  /** Select this word, opening its word card. */
  select?: string;
  /** Zoom out to show the whole map. */
  overview?: boolean;
}

export const TOUR_STEPS: TourStep[] = [
  {
    title: 'Nau mai, haere mai!',
    body:
      'Pūmotomoto is a map of 3,560 kupu from Te Ara, the Encyclopedia of New Zealand. ' +
      'Each dot is a word. Words that are used in similar ways sit close together, ' +
      'so neighbourhoods on the map tend to share a theme. Bigger, darker dots are more common words. ' +
      'Te Ara’s text is used under licence from Manatū Taonga; the ⓘ button has the details.',
    placement: 'center',
    overview: true,
  },
  {
    title: 'Moving around',
    body:
      'Drag to pan, and pinch or scroll to zoom. More words get labelled as you zoom in. ' +
      'Tap any dot or label to learn more about that word.',
    placement: 'bottom',
    overview: true,
  },
  {
    title: 'The most common words',
    body:
      'The busiest part of the map holds the small words that glue sentences together: ' +
      'te, i, o, ki, ngā, ka. They appear in so many contexts that they cluster with each other.',
    placement: 'bottom',
    theme: 'kupu-hono',
  },
  {
    title: 'Te mahi kai',
    body:
      'Zoom into a neighbourhood and a theme appears. Here is food and food gathering: ' +
      'tuna, īnanga, kōura, pipi, pāua, kina and more.',
    placement: 'bottom',
    theme: 'kai',
  },
  {
    title: 'Ngā manu',
    body: 'Not far off are the birds of the ngahere: kererū, tūī, kākā, weka and kiwi.',
    placement: 'bottom',
    theme: 'manu',
  },
  {
    title: 'Ngā waka',
    body:
      'The names of the ancestral waka gather together too: Tainui, Mātaatua, Tākitimu, Aotea, Horouta, Kurahaupō.',
    placement: 'bottom',
    theme: 'waka',
  },
  {
    title: 'Ngā marama',
    body: 'And the months of the year form a tight little cluster of their own.',
    placement: 'bottom',
    theme: 'marama',
  },
  {
    title: 'Explore the themes',
    body:
      'Neighbourhoods like these are marked on the map with dotted outlines and their names. ' +
      'Tap a name on the map, or open Themes to browse them all: from sport and schools to ' +
      'Te Tiriti o Waitangi, iwi, and the wharenui.',
    placement: 'top',
    target: 'themes',
    overview: true,
  },
  {
    title: 'Search for a word',
    body:
      'Looking for something in particular? Type it here. You can leave out macrons: ' +
      '“nga” finds “ngā”. On a keyboard, press / to jump to the search box.',
    placement: 'top',
    target: 'search',
  },
  {
    title: 'Word details',
    body:
      'Selecting a word shows how often it appears, a link to Te Aka Māori Dictionary, ' +
      'and its nearest neighbours on the map. Tap a neighbour to hop over to it.',
    placement: 'top',
    target: 'card',
    select: 'aroha',
  },
  {
    title: 'Over to you',
    body:
      'Use these buttons to zoom, or to zoom back out to the whole map. ' +
      'ⓘ tells you more about the map and its sources, and ? replays this tour. Happy exploring!',
    placement: 'bottom',
    target: 'controls',
    overview: true,
  },
];

const STORAGE_KEY = 'kupu-map:tour-seen:v1';

export function tourSeen(): boolean {
  try {
    return localStorage.getItem(STORAGE_KEY) !== null;
  } catch {
    return false;
  }
}

export function markTourSeen() {
  try {
    localStorage.setItem(STORAGE_KEY, new Date().toISOString());
  } catch {
    // Private mode or storage disabled: the tour will just show again.
  }
}
