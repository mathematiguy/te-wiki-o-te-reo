<script lang="ts">
  import { onMount } from 'svelte';
  import { select, type Selection } from 'd3-selection';
  import { zoom as d3zoom, zoomIdentity, type ZoomTransform } from 'd3-zoom';
  import 'd3-transition';
  import { quadtree, type Quadtree } from 'd3-quadtree';
  import type { Kupu } from './data';
  import { colourBins, colourFor, type ColourBin } from './colour';
  import { placeLabels, type LabelBox, type LabelCandidate } from './labels';

  let {
    items,
    selected,
    onselect,
  }: {
    items: Kupu[];
    selected: Kupu | null;
    onselect: (k: Kupu | null) => void;
  } = $props();

  const FONT_FAMILY = 'system-ui, -apple-system, "Segoe UI", Roboto, sans-serif';
  const FONT_SIZE = 13;
  const MAX_DPR = 2;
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
  let frame = 0;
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

    // Highlight rings for hover and selection.
    for (const k of [hovered, selected]) {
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
    }

    // Labels: most frequent first, skipping any that would overlap.
    const forced: LabelCandidate[] = [];
    for (const k of [selected, hovered]) {
      if (!k) continue;
      const [x, y] = toScreen(k);
      forced.push({ item: k, x, y, r: radius(k.count) + 3 });
    }
    function* candidates(): Generator<LabelCandidate> {
      for (const k of items) {
        const x = ox + s * k.x;
        const y = oy + s * k.y;
        if (x < 0 || y < 0 || x > width || y > height) continue;
        yield { item: k, x, y, r: radius(k.count) };
      }
    }
    labelBoxes = placeLabels(candidates(), {
      width,
      height,
      budget: Math.min(400, Math.round((width * height) / 2500)),
      fontSize: FONT_SIZE,
      measure,
      forced,
    });

    ctx.textBaseline = 'middle';
    ctx.lineJoin = 'round';
    ctx.strokeStyle = 'rgba(0,0,0,0.9)';
    for (const emphasis of [false, true]) {
      ctx.font = font(emphasis);
      ctx.lineWidth = emphasis ? 4 : 3;
      ctx.fillStyle = '#fff';
      for (const b of labelBoxes) {
        if (b.emphasis !== emphasis) continue;
        ctx.strokeText(b.item.label, b.x, b.y);
        ctx.fillText(b.item.label, b.x, b.y);
      }
    }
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

  export function flyTo(k: Kupu, minZoom = 8) {
    if (!canvasSel || width === 0) return;
    const scale = Math.max(transform.k, minZoom);
    const [fx, fy] = focusPoint();
    const t = zoomIdentity
      .translate(fx, fy)
      .scale(scale)
      .translate(-(base.k * k.x + base.x), -(base.k * k.y + base.y));
    canvasSel
      .transition()
      .duration(reducedMotion() ? 0 : 750)
      .call(zoomer.transform, t);
  }

  export function zoomBy(factor: number) {
    canvasSel.transition().duration(reducedMotion() ? 0 : 250).call(zoomer.scaleBy, factor);
  }

  export function resetView() {
    canvasSel.transition().duration(reducedMotion() ? 0 : 500).call(zoomer.transform, zoomIdentity);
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

  // Redraw when the selection changes.
  $effect(() => {
    void selected;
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
    const k = pick(...localPoint(e));
    if (k !== hovered) {
      hovered = k;
      canvas.style.cursor = k ? 'pointer' : '';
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
    onselect(pick(...localPoint(e)));
  }
</script>

<div class="map" bind:this={container}>
  <canvas
    bind:this={canvas}
    {onpointerdown}
    {onpointermove}
    {onpointerleave}
    {onclick}
    aria-label="Map of kupu. Drag to pan, scroll or pinch to zoom, tap a word to select it."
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
