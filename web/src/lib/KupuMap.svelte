<script lang="ts">
  import { onMount } from 'svelte';
  import { select, type Selection } from 'd3-selection';
  import { zoom as d3zoom, zoomIdentity, type ZoomTransform } from 'd3-zoom';
  import 'd3-transition';
  import { quadtree, type Quadtree } from 'd3-quadtree';
  import { englishShort, type Kupu } from './data';
  import { colourBins, colourFor, type ColourBin } from './colour';
  import { SUB_GAP, bySalience, placeLabels, type LabelBox, type LabelCandidate, type Rect } from './labels';
  import type { Theme } from './themes';
  import { T } from './text.svelte';

  let {
    items,
    selected,
    highlight = [],
    themes = [],
    activeTheme = null,
    pace = 1,
    english = false,
    onselect,
    onthemeselect = () => {},
  }: {
    items: Kupu[];
    selected: Kupu | null;
    /** Words to ring and label ahead of others (e.g. a tour stop's cluster). */
    highlight?: Kupu[];
    themes?: Theme[];
    /** The selected theme, drawn first and brightest. */
    activeTheme?: Theme | null;
    /** Multiplies how long the map's movements take (the tour uses 1.6, to slow them down). */
    pace?: number;
    /** English first: words labelled in English with the Māori under them, and English under theme names. */
    english?: boolean;
    onselect: (k: Kupu | null) => void;
    onthemeselect?: (t: Theme) => void;
  } = $props();

  interface ThemeBox extends Rect {
    theme: Theme;
    x: number;
    y: number;
  }

  const FONT_FAMILY = 'system-ui, -apple-system, "Segoe UI", Roboto, sans-serif';
  const FONT_SIZE = 15;
  /** With English on, a word's English is its label and the Māori goes under it, smaller. */
  const SUB_FONT_SIZE = 12;
  const SUB_COLOUR = '#c9d2db';
  const MAX_DPR = 2;
  /**
   * With the themes layer on, the zoomed-out map is labelled only by theme
   * names. Word labels fade in between these zoom levels (1 = whole map).
   */
  const WORD_LABELS_FROM = 2;
  const WORD_LABELS_FULL = 3.5;
  /**
   * Word labels on screen at once: one per this many square px, at most LABEL_MAX, and fewer at
   * middle zoom, where the theme outlines are also showing (LABEL_BUDGET_FULL_AT: full budget).
   */
  const LABEL_AREA = 6000;
  const LABEL_MAX = 220;
  const LABEL_BUDGET_FULL_AT = 8;
  /** Clear space kept around each word label, in px. */
  const LABEL_CLEARANCE = { x: 8, y: 4 };
  /** Phones (narrower than SMALL_SCREEN px) get sparser labels and more space around theme names. */
  const SMALL_SCREEN = 640;
  const SMALL_LABEL_AREA = 11000;
  const SMALL_LABEL_CLEARANCE = { x: 12, y: 7 };
  const SMALL_THEME_CLEARANCE = { x: 10, y: 10 };
  const small = () => width < SMALL_SCREEN;
  const PADDING = 24;

  let container: HTMLDivElement;
  let canvas: HTMLCanvasElement;
  let ctx: CanvasRenderingContext2D;
  let canvasSel: Selection<HTMLCanvasElement, unknown, null, undefined>;

  // Plain (non-reactive) render state: the canvas is redrawn on demand.
  let width = 0;
  let height = 0;
  let dpr = 1;
  let transform: ZoomTransform = zoomIdentity;
  /** World (normalised layout) → base screen coordinates, before zoom. */
  let base = { k: 1, x: 0, y: 0 };
  let bounds = { x0: -0.5, x1: 0.5, y0: -0.5, y1: 0.5 };
  let tree: Quadtree<Kupu> = quadtree<Kupu>();
  let bins: ColourBin[] = [];
  let hovered: Kupu | null = null;
  let labelBoxes: LabelBox[] = [];
  let themeBoxes: ThemeBox[] = [];
  let frame = 0;
  /**
   * Steady labels: the labels shown last frame and their side (placed first next frame, so they
   * don't pop in and out as the map moves), and when each appeared (new ones fade in).
   */
  let sticky = new Map<Kupu, 1 | -1>();
  let shownAt = new Map<Kupu, number>();
  /** The same for theme names: shown last frame (placed first next frame), and when each appeared. */
  let themesShown = new Set<Theme>();
  let themeShownAt = new Map<Theme, number>();
  const FADE_MS = 150;
  let lastPointerType = 'mouse';
  const widthCache = new Map<string, number>();

  const reducedMotion = () => window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  const zoomer = d3zoom<HTMLCanvasElement, unknown>()
    .scaleExtent([0.5, 200])
    .on('zoom', (event) => {
      transform = event.transform;
      schedule();
    });

  function schedule() {
    if (!frame) frame = requestAnimationFrame(draw);
  }

  function toScreen(k: Kupu): [number, number] {
    return [
      transform.x + transform.k * (base.k * k.x + base.x),
      transform.y + transform.k * (base.k * k.y + base.y),
    ];
  }

  function toWorld(px: number, py: number): [number, number] {
    const [bx, by] = transform.invert([px, py]);
    return [(bx - base.x) / base.k, (by - base.y) / base.k];
  }

  /** Point radius in px: grows gently with zoom and with screen size. */
  function radius(count: number): number {
    const sizeFactor = Math.min(1.4, Math.max(0.6, base.k / 600));
    return Math.max(0.75, 0.25 * Math.log1p(count) * Math.sqrt(transform.k) * sizeFactor);
  }

  function computeBounds() {
    let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
    for (const k of items) {
      if (k.x < x0) x0 = k.x;
      if (k.x > x1) x1 = k.x;
      if (k.y < y0) y0 = k.y;
      if (k.y > y1) y1 = k.y;
    }
    bounds = items.length ? { x0, x1, y0, y1 } : { x0: -0.5, x1: 0.5, y0: -0.5, y1: 0.5 };
  }

  /** Fit the whole layout in the viewport, preserving aspect ratio. */
  function computeBase() {
    const ww = bounds.x1 - bounds.x0 || 1;
    const wh = bounds.y1 - bounds.y0 || 1;
    const k = Math.max(1, Math.min((width - 2 * PADDING) / ww, (height - 2 * PADDING) / wh));
    base = {
      k,
      x: width / 2 - k * (bounds.x0 + bounds.x1) / 2,
      y: height / 2 - k * (bounds.y0 + bounds.y1) / 2,
    };
    // Keep at least part of the layout on screen whatever the pan.
    zoomer.translateExtent([
      [base.k * bounds.x0 + base.x - width / 2, base.k * bounds.y0 + base.y - height / 2],
      [base.k * bounds.x1 + base.x + width / 2, base.k * bounds.y1 + base.y + height / 2],
    ]);
  }

  function measure(text: string, emphasis: boolean): number {
    const key = (emphasis ? 'b:' : 'n:') + text;
    let w = widthCache.get(key);
    if (w === undefined) {
      ctx.font = font(emphasis);
      w = ctx.measureText(text).width;
      widthCache.set(key, w);
    }
    return w;
  }

  function measureSub(text: string): number {
    const key = 's:' + text;
    let w = widthCache.get(key);
    if (w === undefined) {
      ctx.font = SUB_FONT;
      w = ctx.measureText(text).width;
      widthCache.set(key, w);
    }
    return w;
  }

  const SUB_FONT = `italic ${SUB_FONT_SIZE}px ${FONT_FAMILY}`;
  const THEME_FONT = `600 13px ${FONT_FAMILY}`;
  const THEME_SUB_FONT = `italic 11px ${FONT_FAMILY}`;
  /** With English on, a theme pill has two lines: the English name, and the Māori below. */
  const PILL_HALF_H_TWO = 18;
  const THEME_PAD = 12;
  /** Theme names are drawn as pills so they read as regions, not words. */
  const PILL_PAD_X = 9;
  const PILL_HALF_H = 11;
  const THEME_GOLD = '#ffd278';

  /**
   * Draw theme outlines (a rounded, padded convex hull) and work out where
   * their names go. Names are placed above each outline, active theme first,
   * then larger themes, skipping any that would overlap.
   */
  function drawThemes(s: number, ox: number, oy: number): ThemeBox[] {
    const visible = themes;
    if (visible.length === 0) return [];
    // The open theme's name first, then names already showing (so they stay put as the map
    // moves), then the rest; larger themes first within each.
    const tier = (t: Theme) => (t === activeTheme ? 0 : themesShown.has(t) ? 1 : 2);
    const order = [...visible].sort((a, b) => tier(a) - tier(b) || b.members.length - a.members.length);
    const boxes: ThemeBox[] = [];
    for (const t of order) {
      const active = t === activeTheme;
      const cx = ox + s * t.centroid[0];
      const cy = oy + s * t.centroid[1];
      const pts = t.hull.map(([x, y]) => {
        const sx = ox + s * x;
        const sy = oy + s * y;
        const dx = sx - cx;
        const dy = sy - cy;
        const d = Math.hypot(dx, dy) || 1;
        return [sx + (dx / d) * THEME_PAD, sy + (dy / d) * THEME_PAD] as [number, number];
      });
      let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
      for (const [x, y] of pts) {
        minX = Math.min(minX, x);
        minY = Math.min(minY, y);
        maxX = Math.max(maxX, x);
        maxY = Math.max(maxY, y);
      }
      if (pts.length < 3) {
        const r = Math.max(THEME_PAD, ...pts.map(([x, y]) => Math.hypot(x - cx, y - cy)));
        minX = cx - r;
        maxX = cx + r;
        minY = cy - r;
        maxY = cy + r;
      }
      if (maxX < 0 || maxY < 0 || minX > width || minY > height) continue;

      ctx.beginPath();
      if (pts.length < 3) {
        ctx.arc(cx, cy, (maxX - minX) / 2, 0, Math.PI * 2);
      } else {
        // Smooth closed curve through the midpoints of the hull's edges.
        const mid = (a: number[], b: number[]) => [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
        const start = mid(pts[pts.length - 1], pts[0]);
        ctx.moveTo(start[0], start[1]);
        for (let i = 0; i < pts.length; i++) {
          const next = mid(pts[i], pts[(i + 1) % pts.length]);
          ctx.quadraticCurveTo(pts[i][0], pts[i][1], next[0], next[1]);
        }
        ctx.closePath();
      }
      ctx.fillStyle = active ? 'rgba(255, 210, 120, 0.10)' : 'rgba(255, 210, 120, 0.035)';
      ctx.fill();
      ctx.setLineDash(active ? [] : [4, 4]);
      ctx.lineWidth = active ? 1.5 : 1;
      ctx.strokeStyle = active ? 'rgba(255, 210, 120, 0.9)' : 'rgba(255, 210, 120, 0.3)';
      ctx.stroke();
      ctx.setLineDash([]);

      // Name, centred above the outline (or just inside the top edge if off screen).
      const two = english && !!t.english;
      const halfH = two ? PILL_HALF_H_TWO : PILL_HALF_H;
      const w = two
        ? Math.max(measureTheme(t.english), measureTheme(t.name, THEME_SUB_FONT))
        : measureTheme(t.name);
      const half = w / 2 + PILL_PAD_X;
      const x = Math.min(Math.max(cx, half + 4), width - half - 4);
      const y = Math.max(minY - halfH - 2, halfH + 4);
      const box: ThemeBox = {
        theme: t,
        x,
        y,
        x0: x - half - 2,
        y0: y - halfH - 2,
        x1: x + half + 2,
        y1: y + halfH + 2,
      };
      const c = small() ? SMALL_THEME_CLEARANCE : { x: 0, y: 0 };
      const clear = (o: Rect) =>
        box.x0 - c.x < o.x1 && box.x1 + c.x > o.x0 && box.y0 - c.y < o.y1 && box.y1 + c.y > o.y0;
      if (!boxes.some(clear)) boxes.push(box);
    }
    return boxes;
  }

  function measureTheme(text: string, font = THEME_FONT): number {
    const key = font + ':' + text;
    let w = widthCache.get(key);
    if (w === undefined) {
      ctx.font = font;
      w = ctx.measureText(text).width;
      widthCache.set(key, w);
    }
    return w;
  }

  function font(emphasis: boolean) {
    return emphasis ? `600 ${FONT_SIZE * 1.25}px ${FONT_FAMILY}` : `${FONT_SIZE}px ${FONT_FAMILY}`;
  }

  function draw() {
    frame = 0;
    if (!ctx || width === 0) return;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.fillStyle = '#000';
    ctx.fillRect(0, 0, width, height);

    const s = base.k * transform.k;
    const ox = transform.x + transform.k * base.x;
    const oy = transform.y + transform.k * base.y;
    const rMax = radius(items[0]?.count ?? 1);

    themeBoxes = drawThemes(s, ox, oy);
    const now = performance.now();
    const fade = !reducedMotion();
    themesShown = new Set(themeBoxes.map((b) => b.theme));
    themeShownAt = new Map(themeBoxes.map((b) => [b.theme, themeShownAt.get(b.theme) ?? now]));

    // Points, one path per colour bin.
    for (const bin of bins) {
      ctx.beginPath();
      for (const k of bin.items) {
        const sx = ox + s * k.x;
        const sy = oy + s * k.y;
        if (sx < -rMax || sy < -rMax || sx > width + rMax || sy > height + rMax) continue;
        const r = radius(k.count);
        ctx.moveTo(sx + r, sy);
        ctx.arc(sx, sy, r, 0, Math.PI * 2);
      }
      ctx.fillStyle = bin.colour;
      ctx.fill();
    }

    // Rings for highlighted words.
    ctx.beginPath();
    for (const k of highlight) {
      const [sx, sy] = toScreen(k);
      const r = radius(k.count) + 2.5;
      ctx.moveTo(sx + r, sy);
      ctx.arc(sx, sy, r, 0, Math.PI * 2);
    }
    ctx.lineWidth = 1.5;
    ctx.strokeStyle = 'rgba(255, 210, 120, 0.9)';
    ctx.stroke();

    // Labels: most frequent first, skipping any that would overlap.
    const forced: LabelCandidate[] = [];
    for (const k of [selected, hovered]) {
      if (!k) continue;
      const [x, y] = toScreen(k);
      forced.push({ item: k, x, y, r: radius(k.count) + 3 });
    }
    const wordAlpha =
      themes.length
        ? Math.min(1, Math.max(0, (transform.k - WORD_LABELS_FROM) / (WORD_LABELS_FULL - WORD_LABELS_FROM)))
        : 1;
    const alwaysLabelled = new Set<Kupu>(highlight);
    // The hovered and selected words are drawn last, in front of the theme names.
    const focus = new Set<Kupu>([selected, hovered].filter((k): k is Kupu => k !== null));
    function* candidates(): Generator<LabelCandidate> {
      for (const k of highlight) {
        const [x, y] = toScreen(k);
        yield { item: k, x, y, r: radius(k.count) + 2.5 };
      }
      if (wordAlpha === 0) return;
      const onScreen: LabelCandidate[] = [];
      for (const k of items) {
        const x = ox + s * k.x;
        const y = oy + s * k.y;
        if (x < 0 || y < 0 || x > width || y > height) continue;
        onScreen.push({ item: k, x, y, r: radius(k.count) });
      }
      // The words that best represent what is on screen first (salience, by the zoom the screen
      // shows: its shorter side spans 1/zoom of the map), else the most frequent.
      yield* bySalience(onScreen, s / Math.min(width, height));
    }
    labelBoxes = placeLabels(candidates(), {
      width,
      height,
      budget: Math.round(
        Math.min(LABEL_MAX, (width * height) / (small() ? SMALL_LABEL_AREA : LABEL_AREA)) *
          (themes.length ? Math.min(1, Math.max(0.4, transform.k / LABEL_BUDGET_FULL_AT)) : 1),
      ),
      clearance: small() ? SMALL_LABEL_CLEARANCE : LABEL_CLEARANCE,
      fontSize: FONT_SIZE,
      measure,
      forced,
      sticky,
      blocked: themeBoxes,
      text: english ? (k) => englishShort(k) ?? k.label : undefined,
      sub: english ? (k) => (englishShort(k) ? k.label : undefined) : undefined,
      subFontSize: SUB_FONT_SIZE,
      measureSub,
    });

    const nextSticky = new Map<Kupu, 1 | -1>();
    const nextShownAt = new Map<Kupu, number>();
    let fading = false;
    for (const b of labelBoxes) {
      if (!b.emphasis) nextSticky.set(b.item, b.side);
      nextShownAt.set(b.item, shownAt.get(b.item) ?? now);
    }
    sticky = nextSticky;
    shownAt = nextShownAt;

    ctx.textBaseline = 'middle';
    ctx.lineJoin = 'round';
    for (const b of labelBoxes) {
      if (focus.has(b.item)) continue;
      let alpha = b.emphasis || alwaysLabelled.has(b.item) ? 1 : wordAlpha;
      const age = now - shownAt.get(b.item)!;
      if (fade && !b.emphasis && age < FADE_MS) {
        alpha *= age / FADE_MS;
        fading = true;
      }
      ctx.globalAlpha = alpha;
      drawLabel(b);
    }
    ctx.globalAlpha = 1;

    // Theme names on top of everything, as gold pills (solid for the open theme).
    ctx.font = THEME_FONT;
    ctx.textAlign = 'center';
    for (const b of themeBoxes) {
      const active = b.theme === activeTheme;
      const age = now - themeShownAt.get(b.theme)!;
      if (fade && !active && age < FADE_MS) {
        ctx.globalAlpha = age / FADE_MS;
        fading = true;
      }
      ctx.beginPath();
      ctx.roundRect(b.x0 + 2, b.y0 + 2, b.x1 - b.x0 - 4, b.y1 - b.y0 - 4, PILL_HALF_H);
      ctx.fillStyle = active ? THEME_GOLD : 'rgba(28, 22, 10, 0.92)';
      ctx.fill();
      ctx.lineWidth = 1;
      ctx.strokeStyle = active ? THEME_GOLD : 'rgba(255, 210, 120, 0.65)';
      ctx.stroke();
      ctx.fillStyle = active ? '#1a1206' : THEME_GOLD;
      if (english && b.theme.english) {
        ctx.fillText(b.theme.english, b.x, b.y - 6.5);
        ctx.font = THEME_SUB_FONT;
        ctx.fillStyle = active ? '#3d2c0c' : 'rgba(255, 226, 170, 0.8)';
        ctx.fillText(b.theme.name, b.x, b.y + 8);
        ctx.font = THEME_FONT;
      } else {
        ctx.fillText(b.theme.name, b.x, b.y + 0.5);
      }
      ctx.globalAlpha = 1;
    }
    ctx.textAlign = 'start';
    if (fading) schedule(); // keep drawing until new labels and theme names have faded in

    // The hovered and selected words in front of everything: dot, ring and label (hovered on top).
    for (const k of [selected, hovered]) {
      if (!k) continue;
      const [sx, sy] = toScreen(k);
      const r = radius(k.count);
      ctx.beginPath();
      ctx.arc(sx, sy, r, 0, Math.PI * 2);
      ctx.fillStyle = colourFor(k, items.length);
      ctx.fill();
      ctx.beginPath();
      ctx.arc(sx, sy, r + 3, 0, Math.PI * 2);
      ctx.lineWidth = k === selected ? 2 : 1.5;
      ctx.strokeStyle = k === selected ? '#fff' : 'rgba(255,255,255,0.7)';
      ctx.stroke();
      const b = labelBoxes.find((l) => l.item === k);
      if (b) drawLabel(b);
    }
  }

  /** A word's label, with its English below when it has a second line. */
  function drawLabel(b: LabelBox) {
    ctx.strokeStyle = 'rgba(0,0,0,0.9)';
    ctx.font = font(b.emphasis);
    ctx.lineWidth = b.emphasis ? 4 : 3;
    ctx.fillStyle = '#fff';
    ctx.strokeText(b.text, b.x, b.y);
    ctx.fillText(b.text, b.x, b.y);
    if (!b.sub) return;
    const size = b.emphasis ? FONT_SIZE * 1.25 : FONT_SIZE;
    const y = b.y + size / 2 + SUB_GAP + SUB_FONT_SIZE / 2;
    ctx.font = SUB_FONT;
    ctx.lineWidth = 3;
    ctx.fillStyle = SUB_COLOUR;
    ctx.strokeText(b.sub, b.x, y);
    ctx.fillText(b.sub, b.x, y);
  }

  function pickTheme(px: number, py: number): Theme | null {
    for (const b of themeBoxes) {
      if (px >= b.x0 - 4 && px <= b.x1 + 4 && py >= b.y0 - 4 && py <= b.y1 + 4) return b.theme;
    }
    return null;
  }

  /** The word under a screen point: a label first, then the nearest point. */
  function pick(px: number, py: number): Kupu | null {
    for (let i = labelBoxes.length - 1; i >= 0; i--) {
      const b = labelBoxes[i];
      if (px >= b.x0 && px <= b.x1 && py >= b.y0 && py <= b.y1) return b.item;
    }
    const tolerance = lastPointerType === 'mouse' ? 10 : 22;
    const [wx, wy] = toWorld(px, py);
    return tree.find(wx, wy, tolerance / (base.k * transform.k)) ?? null;
  }

  function localPoint(event: MouseEvent | PointerEvent): [number, number] {
    const rect = canvas.getBoundingClientRect();
    return [event.clientX - rect.left, event.clientY - rect.top];
  }

  function resize() {
    const rect = container.getBoundingClientRect();
    if (rect.width === 0 || rect.height === 0) return;
    // Remember which world point is centred so the view stays put.
    const centre = width ? toWorld(width / 2, height / 2) : null;
    width = rect.width;
    height = rect.height;
    dpr = Math.min(window.devicePixelRatio || 1, MAX_DPR);
    canvas.width = Math.round(width * dpr);
    canvas.height = Math.round(height * dpr);
    computeBase();
    if (centre) {
      const k = transform.k;
      const t = zoomIdentity
        .translate(width / 2 - k * (base.k * centre[0] + base.x), height / 2 - k * (base.k * centre[1] + base.y))
        .scale(k);
      canvasSel.call(zoomer.transform, t);
    }
    schedule();
  }

  /** Where a focused word should end up: higher on narrow screens to clear the word card. */
  function focusPoint(): [number, number] {
    return [width / 2, width < 640 ? height * 0.38 : height / 2];
  }

  /** A movement's length in milliseconds: none if the visitor asked for less motion. */
  function ms(base: number): number {
    return reducedMotion() ? 0 : base * pace;
  }

  /**
   * Animate so `k` sits at the focus point. By default zooms in to at least
   * `minZoom`; pass `zoom` to use an exact zoom level instead.
   */
  export function flyTo(k: Kupu, opts: { zoom?: number; minZoom?: number } = {}) {
    if (!canvasSel || width === 0) return;
    const scale = opts.zoom ?? Math.max(transform.k, opts.minZoom ?? 8);
    const [fx, fy] = focusPoint();
    const t = zoomIdentity
      .translate(fx, fy)
      .scale(scale)
      .translate(-(base.k * k.x + base.x), -(base.k * k.y + base.y));
    canvasSel
      .transition()
      .duration(ms(750))
      .call(zoomer.transform, t);
  }

  /** Animate to fit a world-space box (e.g. a theme) around the focus point. */
  export function flyToBounds(b: { x0: number; y0: number; x1: number; y1: number }) {
    if (!canvasSel || width === 0) return;
    const narrow = width < 640;
    // On phones the bottom of the screen is taken by a card.
    const availW = width * 0.8;
    const availH = (narrow ? height * 0.45 : height * 0.7);
    const bw = Math.max(b.x1 - b.x0, 1e-6) * base.k;
    const bh = Math.max(b.y1 - b.y0, 1e-6) * base.k;
    const scale = Math.min(40, Math.max(1, Math.min(availW / bw, availH / bh)));
    const [fx, fy] = focusPoint();
    const cx = base.k * (b.x0 + b.x1) / 2 + base.x;
    const cy = base.k * (b.y0 + b.y1) / 2 + base.y;
    const t = zoomIdentity.translate(fx, fy).scale(scale).translate(-cx, -cy);
    canvasSel
      .transition()
      .duration(ms(750))
      .call(zoomer.transform, t);
  }

  export function zoomBy(factor: number) {
    canvasSel.transition().duration(ms(250)).call(zoomer.scaleBy, factor);
  }

  export function resetView() {
    canvasSel.transition().duration(ms(500)).call(zoomer.transform, zoomIdentity);
  }

  // Rebuild spatial index and fit the view whenever the word list changes.
  $effect(() => {
    const list = items;
    tree = quadtree<Kupu>()
      .x((k) => k.x)
      .y((k) => k.y)
      .addAll(list);
    bins = colourBins(list);
    hovered = null;
    computeBounds();
    if (canvasSel && width) {
      computeBase();
      canvasSel.interrupt().call(zoomer.transform, zoomIdentity);
    }
    schedule();
  });

  // New highlights (a tour stop, a theme) or a new layout or language: choose labels afresh.
  $effect(() => {
    void items;
    void highlight;
    void english;
    sticky = new Map();
  });

  // Redraw when the selection, highlights or themes change.
  $effect(() => {
    void selected;
    void highlight;
    void themes;
    void activeTheme;
    void english;
    schedule();
  });

  onMount(() => {
    ctx = canvas.getContext('2d', { alpha: false })!;
    canvasSel = select(canvas);
    canvasSel.call(zoomer);

    const ro = new ResizeObserver(resize);
    ro.observe(container);
    resize();

    // devicePixelRatio changes (moving between monitors, browser zoom).
    let dprQuery: MediaQueryList | null = null;
    const watchDpr = () => {
      dprQuery?.removeEventListener('change', onDpr);
      dprQuery = window.matchMedia(`(resolution: ${window.devicePixelRatio}dppx)`);
      dprQuery.addEventListener('change', onDpr);
    };
    const onDpr = () => {
      watchDpr();
      resize();
    };
    watchDpr();

    return () => {
      ro.disconnect();
      dprQuery?.removeEventListener('change', onDpr);
      canvasSel.on('.zoom', null);
      cancelAnimationFrame(frame);
    };
  });

  function onpointerdown(e: PointerEvent) {
    lastPointerType = e.pointerType;
  }

  function onpointermove(e: PointerEvent) {
    lastPointerType = e.pointerType;
    if (e.pointerType !== 'mouse' || e.buttons !== 0) return;
    const p = localPoint(e);
    const overTheme = pickTheme(...p) !== null;
    const k = overTheme ? null : pick(...p);
    canvas.style.cursor = k || overTheme ? 'pointer' : '';
    if (k !== hovered) {
      hovered = k;
      schedule();
    }
  }

  function onpointerleave() {
    if (hovered) {
      hovered = null;
      canvas.style.cursor = '';
      schedule();
    }
  }

  function onclick(e: MouseEvent) {
    const p = localPoint(e);
    const t = pickTheme(...p);
    if (t) onthemeselect(t);
    else onselect(pick(...p));
  }
</script>

<div class="map" bind:this={container}>
  <canvas
    bind:this={canvas}
    {onpointerdown}
    {onpointermove}
    {onpointerleave}
    {onclick}
    aria-label={T.page.map_description}
  ></canvas>
</div>

<style>
  .map {
    position: absolute;
    inset: 0;
    overflow: hidden;
  }
  canvas {
    display: block;
    width: 100%;
    height: 100%;
    touch-action: none;
    -webkit-tap-highlight-color: transparent;
  }
</style>
