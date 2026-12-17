import { interpolateReds } from 'd3-scale-chromatic';
import type { Kupu } from './data';

export interface ColourBin {
  colour: string;
  items: Kupu[];
}

/**
 * Group words into colour bins (same mapping as the D3 mock-up: rank on the
 * Reds scale) so each bin can be drawn as a single canvas path. Bins are
 * ordered rare → frequent, so frequent words are drawn on top.
 */
export function colourBins(items: Kupu[], nBins = 48): ColourBin[] {
  const n = items.length || 1;
  const bins: ColourBin[] = Array.from({ length: nBins }, (_, i) => ({
    colour: interpolateReds((i + 0.5) / nBins),
    items: [],
  }));
  for (const k of items) {
    const t = 1 - k.rank / n;
    bins[Math.min(nBins - 1, Math.max(0, Math.floor(t * nBins)))].items.push(k);
  }
  return bins.filter((b) => b.items.length > 0);
}

export function colourFor(k: Kupu, n: number): string {
  return interpolateReds(1 - k.rank / n);
}
