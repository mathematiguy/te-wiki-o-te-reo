/**
 * The first-visit guided tour. Its steps (text, order, and which part of the map each one
 * visits) are in src/content/text.yaml, under tour: steps:. Words and theme ids must exist in
 * the default corpus (Te Ara t-SNE) and its themes file; tour.test.ts checks this.
 */
import { T } from './text.svelte';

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

/** The steps, from src/content/text.yaml (tour: steps:). */
export const TOUR_STEPS: TourStep[] = T.tour.steps;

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
