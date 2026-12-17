<script lang="ts">
  import { T, fill } from './text.svelte';
  import type { Kupu } from './data';
  import { search } from './search';

  let {
    items,
    onpick,
    value = $bindable(''),
  }: {
    items: Kupu[];
    onpick: (k: Kupu) => void;
    value?: string;
  } = $props();

  let input: HTMLInputElement;
  let open = $state(false);
  let active = $state(0);

  const results = $derived(search(items, value, 8));

  function pick(k: Kupu) {
    value = k.label;
    open = false;
    input.blur(); // dismiss the on-screen keyboard on mobile
    onpick(k);
  }

  function onkeydown(e: KeyboardEvent) {
    if (e.key === 'ArrowDown') {
      e.preventDefault();
      open = true;
      active = Math.min(active + 1, results.length - 1);
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      active = Math.max(active - 1, 0);
    } else if (e.key === 'Enter') {
      const k = results[active] ?? results[0];
      if (k) {
        e.preventDefault();
        pick(k);
      }
    } else if (e.key === 'Escape') {
      if (open && value) open = false;
      else {
        value = '';
        input.blur();
      }
    }
  }

  function oninput() {
    open = true;
    active = 0;
  }

  export function focus() {
    input.focus();
    input.select();
  }
</script>

<div class="search" role="search">
  <input
    bind:this={input}
    bind:value
    {oninput}
    {onkeydown}
    onfocus={() => (open = true)}
    onblur={() => (open = false)}
    type="search"
    placeholder={T.search.placeholder}
    autocomplete="off"
    autocapitalize="off"
    spellcheck="false"
    enterkeyhint="search"
    role="combobox"
    aria-label={T.search.screen_reader}
    aria-expanded={open && value.length > 0}
    aria-controls="search-results"
    aria-activedescendant={open && results[active] ? `result-${active}` : undefined}
  />
  {#if open && value.trim()}
    <ul id="search-results" role="listbox">
      {#each results as k, i (k.word)}
        <!-- Keyboard selection is handled on the combobox input (arrows + Enter). -->
        <!-- svelte-ignore a11y_click_events_have_key_events -->
        <li
          id="result-{i}"
          role="option"
          aria-selected={i === active}
          class:active={i === active}
          onpointerdown={(e) => e.preventDefault()}
          onclick={() => pick(k)}
          onpointerenter={() => (active = i)}
        >
          <span class="word">{k.label}</span>
          <span class="count">{k.count.toLocaleString('en-NZ')}</span>
        </li>
      {:else}
        <li class="empty">{T.search.no_matches}</li>
      {/each}
    </ul>
  {/if}
</div>

<style>
  .search {
    position: relative;
    flex: 1;
    min-width: 0;
  }
  input {
    width: 100%;
    box-sizing: border-box;
    padding: 10px 14px;
    font: inherit;
    font-size: 16px; /* ≥16px stops iOS zooming on focus */
    color: #fff;
    background: #111;
    border: 1px solid #444;
    border-radius: 8px;
    outline: none;
  }
  input:focus {
    border-color: #e05a47;
    background: #1a1a1a;
  }
  input::placeholder {
    color: #888;
  }
  ul {
    position: absolute;
    top: calc(100% + 4px);
    left: 0;
    right: 0;
    margin: 0;
    padding: 4px;
    list-style: none;
    background: #111;
    border: 1px solid #444;
    border-radius: 8px;
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.6);
    max-height: 60dvh;
    overflow-y: auto;
  }
  li {
    display: flex;
    justify-content: space-between;
    gap: 12px;
    padding: 10px 10px;
    border-radius: 6px;
    cursor: pointer;
  }
  li.active {
    background: #2a2a2a;
  }
  .count {
    color: #888;
    font-variant-numeric: tabular-nums;
  }
  .empty {
    color: #888;
    cursor: default;
  }
</style>
