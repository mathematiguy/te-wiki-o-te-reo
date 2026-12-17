import { salienceAt, type Kupu } from './data';

export interface LabelCandidate {
  item: Kupu;
  /** Screen position of the point, and its radius in px. */
  x: number;
  y: number;
  r: number;
}

export interface LabelBox {
  item: Kupu;
  /** Text anchor (left edge, vertical middle). */
  x: number;
  y: number;
  x0: number;
  y0: number;
  x1: number;
  y1: number;
  emphasis: boolean;
  /** Which side of its point the label is on. */
  side: 1 | -1;
  /** The label's text: the word, or its English when English comes first. */
  text: string;
  /** A second, smaller line under the label, if any. */
  sub?: string;
}

export interface PlaceOptions {
  width: number;
  height: number;
  /** Maximum number of non-forced labels. */
  budget: number;
  fontSize: number;
  /** Measures label text at the given font size. */
  measure: (text: string, emphasis: boolean) => number;
  /** Always labelled, in order, before anything else (selection, hover). */
  forced?: LabelCandidate[];
  /** Screen areas already taken (e.g. theme names); labels avoid them. */
  blocked?: Rect[];
  /**
   * Clear space kept around each label, in px: no other label may come closer than this
   * (forced labels are placed regardless).
   */
  clearance?: { x: number; y: number };
  /**
   * Labels shown last time, and the side they were on. They are placed first, on the same side,
   * so labels stay put while the map moves instead of popping in and out.
   */
  sticky?: Map<Kupu, 1 | -1>;
  /** The label's text (default: the word's label). */
  text?: (item: Kupu) => string;
  /** A second line for a label; labels with one are taller. */
  sub?: (item: Kupu) => string | undefined;
  subFontSize?: number;
  measureSub?: (text: string) => number;
}

/** Space between a label and its second line. */
export const SUB_GAP = 1;

export interface Rect {
  x0: number;
  y0: number;
  x1: number;
  y1: number;
}

/**
 * Candidates in the order they should be labelled: by salience at `zoom` (highest first) when
 * the words have it, otherwise as given (most frequent first). Words without a score keep
 * their place after those with one.
 */
export function bySalience<T extends { item: Kupu }>(candidates: T[], zoom: number): T[] {
  if (!candidates.some((c) => c.item.sal)) return candidates;
  const key = new Map(candidates.map((c) => [c, salienceAt(c.item, zoom) ?? -Infinity]));
  return [...candidates].sort((a, b) => key.get(b)! - key.get(a)!);
}

const PAD = 2;
const GAP = 3;
const CELL = 64;

/**
 * Greedy collision-free label placement. Candidates are taken in the order
 * given (callers pass them most-frequent first), and each label goes to the
 * right of its point, or to the left if that is blocked. A label with a second
 * line keeps its first line level with the point and the second below it. Labels in
 * `sticky` (those shown last frame) are placed before the rest, on the side they were on. Labels that collide
 * with one already placed, or fall off screen, are skipped.
 */
export function placeLabels(candidates: Iterable<LabelCandidate>, opts: PlaceOptions): LabelBox[] {
  const { width, height, budget, fontSize, measure, forced = [], blocked = [] } = opts;
  const { clearance = { x: 0, y: 0 }, sticky } = opts;
  const { text: textOf = (k: Kupu) => k.label, sub: subOf, subFontSize = fontSize * 0.8, measureSub = (t: string) => measure(t, false) } = opts;
  const cols = Math.max(1, Math.ceil(width / CELL));
  const rows = Math.max(1, Math.ceil(height / CELL));
  const grid: LabelBox[][] = Array.from({ length: cols * rows }, () => []);
  const placed: LabelBox[] = [];
  const seen = new Set<Kupu>();

  const cellRange = (b: Rect) => [
    Math.max(0, Math.floor(b.x0 / CELL)),
    Math.min(cols - 1, Math.floor(b.x1 / CELL)),
    Math.max(0, Math.floor(b.y0 / CELL)),
    Math.min(rows - 1, Math.floor(b.y1 / CELL)),
  ];

  const collides = (box: Rect) => {
    const { x, y } = clearance;
    const b = { x0: box.x0 - x, y0: box.y0 - y, x1: box.x1 + x, y1: box.y1 + y };
    const [cx0, cx1, cy0, cy1] = cellRange(b);
    for (let cy = cy0; cy <= cy1; cy++) {
      for (let cx = cx0; cx <= cx1; cx++) {
        for (const o of grid[cy * cols + cx]) {
          if (b.x0 < o.x1 && b.x1 > o.x0 && b.y0 < o.y1 && b.y1 > o.y0) return true;
        }
      }
    }
    return false;
  };

  const insert = (b: LabelBox) => {
    const [cx0, cx1, cy0, cy1] = cellRange(b);
    for (let cy = cy0; cy <= cy1; cy++) {
      for (let cx = cx0; cx <= cx1; cx++) grid[cy * cols + cx].push(b);
    }
    placed.push(b);
    seen.add(b.item);
  };

  const box = (c: LabelCandidate, side: 1 | -1, emphasis: boolean): LabelBox => {
    const size = emphasis ? fontSize * 1.25 : fontSize;
    const text = textOf(c.item);
    const sub = subOf?.(c.item);
    const w = Math.max(measure(text, emphasis), sub ? measureSub(sub) : 0);
    const x = side === 1 ? c.x + c.r + GAP : c.x - c.r - GAP - w;
    const h = size / 2;
    const below = sub ? SUB_GAP + subFontSize : 0;
    return {
      item: c.item,
      x,
      y: c.y,
      x0: x - PAD,
      y0: c.y - h - PAD,
      x1: x + w + PAD,
      y1: c.y + h + below + PAD,
      emphasis,
      side,
      text,
      ...(sub ? { sub } : {}),
    };
  };

  const onScreen = (b: LabelBox) => b.x0 >= 0 && b.y0 >= 0 && b.x1 <= width && b.y1 <= height;

  for (const r of blocked) {
    const [cx0, cx1, cy0, cy1] = cellRange(r);
    const b = r as LabelBox; // only its rectangle is used for collisions
    for (let cy = cy0; cy <= cy1; cy++) {
      for (let cx = cx0; cx <= cx1; cx++) grid[cy * cols + cx].push(b);
    }
  }

  for (const c of forced) {
    if (seen.has(c.item)) continue;
    const right = box(c, 1, true);
    insert(right.x1 <= width ? right : box(c, -1, true));
  }

  let count = 0;
  const tryPlace = (c: LabelCandidate, sides: readonly (1 | -1)[]) => {
    for (const side of sides) {
      const b = box(c, side, false);
      if (onScreen(b) && !collides(b)) {
        insert(b);
        count++;
        return;
      }
    }
  };
  const list = sticky?.size ? [...candidates] : candidates;
  if (sticky?.size) {
    // Labels already showing keep their place (and side) if they still fit.
    for (const c of list) {
      if (count >= budget) break;
      const side = sticky.get(c.item);
      if (side && !seen.has(c.item)) tryPlace(c, [side]);
    }
  }
  for (const c of list) {
    if (count >= budget) break;
    if (!seen.has(c.item)) tryPlace(c, [1, -1]);
  }
  return placed;
}
