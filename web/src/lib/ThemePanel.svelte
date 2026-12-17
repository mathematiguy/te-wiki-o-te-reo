<script lang="ts">
  import { T, fill } from './text.svelte';
  import { fold } from './data';
  import type { Theme } from './themes';

  let {
    themes,
    active,
    showThemes = $bindable(true),
    onpick,
    onclose,
  }: {
    themes: Theme[];
    active: Theme | null;
    showThemes?: boolean;
    onpick: (t: Theme) => void;
    onclose: () => void;
  } = $props();

  let filter = $state('');

  const sorted = $derived([...themes].sort((a, b) => a.english.localeCompare(b.english)));
  const shown = $derived.by(() => {
    const q = fold(filter);
    if (!q) return sorted;
    return sorted.filter(
      (t) =>
        fold(t.name).includes(q) || fold(t.english).includes(q) || t.members.some((k) => k.key.startsWith(q)),
    );
  });

  function onkeydown(e: KeyboardEvent) {
    if (e.key === 'Escape') {
      e.stopPropagation();
      onclose();
    }
  }
</script>

<!-- svelte-ignore a11y_no_noninteractive_element_interactions -->
<section class="panel" aria-label={T.buttons.themes} {onkeydown}>
  <header>
    <h2>{T.themes_list.heading} <span>{T.themes_list.heading_english}</span></h2>
    <button class="close" onclick={onclose} aria-label={T.themes_list.close}>×</button>
  </header>

  <label class="toggle">
    <input type="checkbox" bind:checked={showThemes} />
    {T.themes_list.show_on_map}
  </label>

  <input
    class="filter"
    type="search"
    bind:value={filter}
    placeholder={T.themes_list.filter_placeholder}
    aria-label={T.themes_list.filter_screen_reader}
    autocomplete="off"
    autocapitalize="off"
    spellcheck="false"
  />

  <ul>
    {#each shown as t (t.id)}
      <li>
        <button class:active={t === active} onclick={() => onpick(t)}>
          <span class="names">
            <span class="name">{t.name}</span>
            <span class="english">{t.english}</span>
          </span>
          <span class="count">{t.members.length}</span>
        </button>
      </li>
    {:else}
      <li class="empty">{T.themes_list.no_matches}</li>
    {/each}
  </ul>
</section>

<style>
  .panel {
    position: absolute;
    top: calc(100% + 6px);
    right: 0;
    width: min(380px, calc(100vw - 16px));
    max-height: min(70dvh, 560px);
    display: flex;
    flex-direction: column;
    box-sizing: border-box;
    padding: 12px 12px 8px;
    background: #141414;
    border: 1px solid #444;
    border-radius: 12px;
    box-shadow: 0 12px 32px rgba(0, 0, 0, 0.7);
  }
  header {
    display: flex;
    align-items: center;
    justify-content: space-between;
  }
  h2 {
    margin: 0;
    font-size: 17px;
    font-weight: 600;
  }
  h2 span {
    color: #999;
    font-weight: 400;
  }
  .close {
    width: 36px;
    height: 36px;
    margin-right: -6px;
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
  .toggle {
    display: flex;
    align-items: center;
    gap: 8px;
    margin: 6px 0 10px;
    font-size: 14px;
    color: #ccc;
    cursor: pointer;
  }
  .toggle input {
    width: 18px;
    height: 18px;
    accent-color: #e05a47;
  }
  .filter {
    box-sizing: border-box;
    width: 100%;
    margin-bottom: 8px;
    padding: 8px 12px;
    font: inherit;
    font-size: 16px;
    color: #fff;
    background: #0c0c0c;
    border: 1px solid #3a3a3a;
    border-radius: 8px;
    outline: none;
  }
  .filter:focus {
    border-color: #e05a47;
  }
  ul {
    flex: 1;
    min-height: 0;
    margin: 0;
    padding: 0;
    overflow-y: auto;
    overscroll-behavior: contain;
    list-style: none;
  }
  li button {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    width: 100%;
    padding: 8px 10px;
    font: inherit;
    text-align: left;
    color: inherit;
    background: none;
    border: none;
    border-radius: 6px;
    cursor: pointer;
  }
  li button:hover {
    background: #222;
  }
  li button.active {
    background: #2a2418;
    box-shadow: inset 3px 0 0 #ffd278;
  }
  .names {
    display: flex;
    flex-direction: column;
    min-width: 0;
  }
  .name {
    font-weight: 600;
  }
  .english {
    font-size: 13px;
    color: #999;
  }
  .count {
    flex: none;
    font-size: 13px;
    color: #888;
    font-variant-numeric: tabular-nums;
  }
  .empty {
    padding: 8px 10px;
    color: #888;
  }
</style>
