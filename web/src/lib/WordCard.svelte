<script lang="ts">
  import { T, fill } from './text.svelte';
  import { dictionaryUrl, englishShort, nearestInLayout, type Kupu } from './data';

  let {
    kupu,
    items,
    english = false,
    onpick,
    onclose,
  }: {
    kupu: Kupu;
    items: Kupu[];
    /** Show the English (it is shown unless the te reo Māori button is on). */
    english?: boolean;
    onpick: (k: Kupu) => void;
    onclose: () => void;
  } = $props();

  const nearby = $derived(nearestInLayout(items, kupu, 8));
  const tr = $derived(english ? kupu.tr : undefined);
  /** A proper noun's written form, when it says more than the label (kooti -> Te Kooti). */
  const properName = $derived(tr?.name && tr.name.toLowerCase() !== kupu.label.toLowerCase() ? tr.name : null);
</script>

<section class="card" aria-label={T.word_card.screen_reader} data-tour="card">
  <header>
    <h2>{kupu.label}</h2>
    <button class="close" onclick={onclose} aria-label={T.word_card.close}>×</button>
  </header>
  {#if tr}
    <div class="english" lang="en">
      {#if tr.name}
        <p class="gloss">
          {#if properName}<strong>{properName}</strong>{#if tr.about}{' – '}{/if}{/if}{tr.about ?? ''}
        </p>
        <p class="note">{T.word_card.proper_noun}</p>
      {:else if tr.en}
        <p class="gloss">{tr.en}</p>
      {:else}
        <p class="note">{T.word_card.no_translation}</p>
      {/if}
      {#if tr.check && (tr.en || tr.about)}
        <p class="note">{T.word_card.unsure}</p>
      {/if}
      {#if tr.draft}
        <p class="note">{T.word_card.draft}</p>
      {/if}
    </div>
  {/if}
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
        {@const en = english ? englishShort(k) : undefined}
        <li>
          <button onclick={() => onpick(k)}
            >{k.label}{#if en}<span class="en" lang="en">{en}</span>{/if}</button
          >
        </li>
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
  .english {
    margin: 6px 0 8px;
  }
  .gloss {
    margin: 0;
    font-size: 16px;
    color: #dde6ee;
  }
  .gloss strong {
    font-weight: 600;
  }
  .note {
    margin: 2px 0 0;
    font-size: 12px;
    color: #8a96a2;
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
  li button .en {
    display: block;
    font-size: 11px;
    font-style: italic;
    color: #9aa7b4;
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
