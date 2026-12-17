<script lang="ts">
  import { T, fill } from './text.svelte';
  import { tick, untrack } from 'svelte';
  import type { TourStep } from './tour';

  let {
    steps,
    onstep,
    onclose,
  }: {
    steps: TourStep[];
    /** Called whenever a step is shown, to move the map / select words. */
    onstep: (step: TourStep) => void;
    /** Called when the tour is finished or skipped. */
    onclose: () => void;
  } = $props();

  let index = $state(0);
  let ring = $state<{ top: number; left: number; width: number; height: number } | null>(null);
  let nextButton: HTMLButtonElement | undefined = $state();

  const step = $derived(steps[index]);
  const last = $derived(index === steps.length - 1);

  async function measure() {
    const target = step.target;
    if (!target) {
      ring = null;
      return;
    }
    await tick();
    // Wait a frame so elements opened by this step (the word card) exist.
    await new Promise((r) => requestAnimationFrame(r));
    const el = document.querySelector(`[data-tour="${target}"]`);
    if (!el || step.target !== target) {
      ring = null;
      return;
    }
    const r = el.getBoundingClientRect();
    const pad = 6;
    ring = { top: r.top - pad, left: r.left - pad, width: r.width + 2 * pad, height: r.height + 2 * pad };
  }

  $effect(() => {
    const current = step;
    // Only re-run when the step changes, not when onstep touches app state.
    untrack(() => {
      onstep(current);
      measure();
      nextButton?.focus();
    });
  });

  function go(delta: number) {
    const i = index + delta;
    if (i < 0) return;
    if (i >= steps.length) onclose();
    else index = i;
  }

  function onkeydown(e: KeyboardEvent) {
    if (e.key === 'Escape') {
      e.preventDefault();
      e.stopImmediatePropagation();
      onclose();
    } else if (e.key === 'ArrowRight') {
      go(1);
    } else if (e.key === 'ArrowLeft') {
      go(-1);
    }
  }
</script>

<svelte:window {onkeydown} onresize={measure} />

{#if ring}
  <div
    class="ring"
    style:top="{ring.top}px"
    style:left="{ring.left}px"
    style:width="{ring.width}px"
    style:height="{ring.height}px"
  ></div>
{/if}

<div
  class="tour {step.placement}"
  class:beside-controls={step.target === 'controls'}
  role="dialog"
  aria-modal="false"
  aria-labelledby="tour-title"
  aria-describedby="tour-body"
>
  <p class="progress">{index + 1} / {steps.length}</p>
  <h2 id="tour-title">{step.title}</h2>
  <!-- A blank line in a step's body (text.yaml) starts a new paragraph. -->
  <div id="tour-body">
    {#each fill(step.body).split(/\n+/) as para, i (i)}
      <p>{para}</p>
    {/each}
  </div>
  <div class="actions">
    <button class="skip" onclick={onclose}>{last ? T.tour.buttons.close : T.tour.buttons.skip}</button>
    <span class="spacer"></span>
    {#if index > 0}
      <button class="back" onclick={() => go(-1)}>{T.tour.buttons.back}</button>
    {/if}
    <button class="next" bind:this={nextButton} onclick={() => go(1)}>
      {last ? T.tour.buttons.last_next : index === 0 ? T.tour.buttons.first_next : T.tour.buttons.next}
    </button>
  </div>
</div>

<style>
  .ring {
    position: fixed;
    z-index: 20;
    border: 2px solid #ffd278;
    border-radius: 12px;
    pointer-events: none;
    box-shadow: 0 0 0 4px rgba(255, 210, 120, 0.25);
    animation: pulse 1.6s ease-in-out infinite;
    transition:
      top 0.2s,
      left 0.2s,
      width 0.2s,
      height 0.2s;
  }
  @keyframes pulse {
    50% {
      box-shadow: 0 0 0 9px rgba(255, 210, 120, 0.08);
    }
  }

  .tour {
    position: fixed;
    z-index: 30;
    left: 50%;
    transform: translateX(-50%);
    width: min(420px, calc(100% - 24px));
    box-sizing: border-box;
    padding: 16px 18px 14px;
    background: #141414;
    border: 1px solid #555;
    border-radius: 12px;
    box-shadow: 0 12px 32px rgba(0, 0, 0, 0.7);
  }
  .tour.bottom {
    bottom: calc(16px + env(safe-area-inset-bottom));
  }
  .tour.top {
    top: calc(72px + env(safe-area-inset-top));
  }
  .tour.center {
    top: 50%;
    transform: translate(-50%, -50%);
  }

  .progress {
    margin: 0 0 4px;
    font-size: 12px;
    color: #888;
    font-variant-numeric: tabular-nums;
  }
  h2 {
    margin: 0 0 6px;
    font-size: 20px;
    font-weight: 600;
  }
  #tour-body {
    margin: 0 0 14px;
    font-size: 15px;
    line-height: 1.45;
    color: #ccc;
  }
  #tour-body p {
    margin: 0;
  }
  #tour-body p + p {
    margin-top: 8px;
  }
  .actions {
    display: flex;
    align-items: center;
    gap: 8px;
  }
  .spacer {
    flex: 1;
  }
  button {
    min-height: 40px;
    padding: 0 14px;
    font: inherit;
    font-size: 15px;
    border-radius: 8px;
    cursor: pointer;
  }
  /* Skip is a full button, as easy to see as Back: leaving the tour should never be hidden. */
  .skip,
  .back {
    color: #eee;
    background: #222;
    border: 1px solid #666;
  }
  .skip:hover,
  .back:hover {
    color: #fff;
    background: #333;
    border-color: #888;
  }
  .next {
    color: #fff;
    background: #c0392b;
    border: 1px solid #e05a47;
    font-weight: 600;
  }
  .next:hover {
    background: #d4473a;
  }

  @media (max-width: 639px) {
    /* The labelled buttons fill the bottom right on phones, so this step's card goes up top. */
    .tour.bottom.beside-controls {
      top: calc(72px + env(safe-area-inset-top));
      bottom: auto;
    }
  }
  @media (prefers-reduced-motion: reduce) {
    .ring {
      animation: none;
      transition: none;
    }
  }
</style>
