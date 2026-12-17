<script lang="ts">
  import { T, fill } from './text.svelte';
  import type { Kupu } from './data';
  import type { Theme } from './themes';

  let {
    theme,
    onpick,
    onclose,
  }: {
    theme: Theme;
    onpick: (k: Kupu) => void;
    onclose: () => void;
  } = $props();

  const PREVIEW = 18;
  let expanded = $state(false);
  const shown = $derived(expanded ? theme.members : theme.members.slice(0, PREVIEW));

  // Collapse again when a different theme is opened.
  $effect(() => {
    void theme;
    expanded = false;
  });
</script>

<section class="card" aria-label={T.theme_card.screen_reader}>
  <header>
    <div>
      <p class="kind">{T.theme_card.kind}</p>
      <h2>{theme.name}</h2>
      <p class="english">{theme.english}</p>
    </div>
    <button class="close" onclick={onclose} aria-label={T.theme_card.close}>×</button>
  </header>
  <p class="count">{fill(T.theme_card.count, { count: theme.members.length })}</p>
  <ul>
    {#each shown as k (k.word)}
      <li><button onclick={() => onpick(k)}>{k.label}</button></li>
    {/each}
    {#if theme.members.length > PREVIEW}
      <li>
        <button class="more" onclick={() => (expanded = !expanded)}>
          {expanded ? T.theme_card.fewer : fill(T.theme_card.more, { more: theme.members.length - PREVIEW })}
        </button>
      </li>
    {/if}
  </ul>
</section>

<style>
  .card {
    position: absolute;
    left: 12px;
    bottom: calc(12px + env(safe-area-inset-bottom));
    width: 360px;
    max-width: calc(100% - 24px);
    max-height: 50dvh;
    overflow-y: auto;
    box-sizing: border-box;
    padding: 14px 16px 16px;
    background: rgba(17, 17, 17, 0.94);
    border: 1px solid #6b5a36;
    border-radius: 12px;
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.6);
  }
  header {
    display: flex;
    align-items: start;
    justify-content: space-between;
    gap: 8px;
  }
  .kind {
    margin: 0 0 2px;
    font-size: 12px;
    color: #d9b46a;
    text-transform: uppercase;
    letter-spacing: 0.04em;
  }
  h2 {
    margin: 0;
    font-size: 22px;
    font-weight: 600;
  }
  .english {
    margin: 2px 0 0;
    color: #bbb;
  }
  .count {
    margin: 10px 0 8px;
    font-size: 13px;
    color: #888;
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
  li .more {
    color: #d9b46a;
    background: none;
    border-style: dashed;
  }
  @media (max-width: 639px) {
    .card {
      left: 8px;
      right: 8px;
      width: auto;
      max-width: none;
      max-height: 42dvh;
      bottom: calc(8px + env(safe-area-inset-bottom));
    }
  }
</style>
