<script lang="ts">
  import { T, fill } from './text.svelte';
  import { dictionaryUrl, nearestInLayout, type Kupu } from './data';

  let {
    kupu,
    items,
    onpick,
    onclose,
  }: {
    kupu: Kupu;
    items: Kupu[];
    onpick: (k: Kupu) => void;
    onclose: () => void;
  } = $props();

  const nearby = $derived(nearestInLayout(items, kupu, 8));
</script>

<section class="card" aria-label={T.word_card.screen_reader} data-tour="card">
  <header>
    <h2>{kupu.label}</h2>
    <button class="close" onclick={onclose} aria-label={T.word_card.close}>×</button>
  </header>
  <p class="stats">
    {fill(T.word_card.stats, { rank: kupu.rank, total: items.length, count: kupu.count })}
  </p>
  <a class="dict" href={dictionaryUrl(kupu.word)} target="_blank" rel="noopener">
    {T.word_card.dictionary}
  </a>
  {#if nearby.length}
    <h3>{T.word_card.nearby}</h3>
    <ul>
      {#each nearby as k (k.word)}
        <li><button onclick={() => onpick(k)}>{k.label}</button></li>
      {/each}
    </ul>
  {/if}
</section>

<style>
  .card {
    position: absolute;
    left: 12px;
    bottom: calc(12px + env(safe-area-inset-bottom));
    width: 340px;
    max-width: calc(100% - 24px);
    box-sizing: border-box;
    padding: 14px 16px 16px;
    background: rgba(17, 17, 17, 0.94);
    border: 1px solid #444;
    border-radius: 12px;
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.6);
  }
  header {
    display: flex;
    align-items: start;
    justify-content: space-between;
    gap: 8px;
  }
  h2 {
    margin: 0;
    font-size: 24px;
    font-weight: 600;
    overflow-wrap: anywhere;
  }
  .close {
    flex: none;
    width: 36px;
    height: 36px;
    margin: -6px -8px 0 0;
    font-size: 24px;
    line-height: 1;
    color: #aaa;
    background: none;
    border: none;
    border-radius: 6px;
    cursor: pointer;
  }
  .close:hover {
    color: #fff;
    background: #2a2a2a;
  }
  .stats {
    margin: 4px 0 10px;
    color: #aaa;
    font-size: 14px;
    font-variant-numeric: tabular-nums;
  }
  .dict {
    color: #f08a78;
    font-size: 15px;
  }
  h3 {
    margin: 14px 0 6px;
    font-size: 13px;
    font-weight: 500;
    color: #888;
    text-transform: uppercase;
    letter-spacing: 0.04em;
  }
  ul {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    margin: 0;
    padding: 0;
    list-style: none;
  }
  li button {
    padding: 6px 10px;
    font: inherit;
    font-size: 14px;
    color: #eee;
    background: #222;
    border: 1px solid #3a3a3a;
    border-radius: 999px;
    cursor: pointer;
  }
  li button:hover {
    background: #333;
  }
  @media (max-width: 639px) {
    .card {
      left: 8px;
      right: 8px;
      width: auto;
      max-width: none;
      bottom: calc(8px + env(safe-area-inset-bottom));
    }
  }
</style>
