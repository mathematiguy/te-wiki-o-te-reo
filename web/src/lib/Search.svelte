<script lang="ts">
  import { T, fill } from './text.svelte';
  import { englishShort, type Kupu } from './data';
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

  function clear() {
    value = '';
    open = false;
    input.focus();
  }

  export function focus() {
    input.focus();
    input.select();
  }
</script>

<div class="search" class:open={open && value.trim()} role="search">
  <svg class="glass" viewBox="0 0 24 24" aria-hidden="true">
    <circle cx="10.5" cy="10.5" r="6.5" />
    <path d="M15.5 15.5 21 21" />
  </svg>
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
  {#if value}
    <button class="clear" onpointerdown={(e) => e.preventDefault()} onclick={clear} aria-label={T.search.clear}
      >×</button
    >
  {:else}
    <kbd class="hint" aria-hidden="true">/</kbd>
  {/if}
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
          {#if englishShort(k) ?? k.tr?.about}
            <span class="en" lang="en">{englishShort(k) ?? k.tr?.about}</span>
          {/if}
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
  .glass {
    position: absolute;
    left: 14px;
    top: 50%;
    width: 18px;
    height: 18px;
    transform: translateY(-50%);
    fill: none;
    stroke: #ffd278;
    stroke-width: 2.2;
    stroke-linecap: round;
    pointer-events: none;
  }
  input {
    width: 100%;
    box-sizing: border-box;
    height: 48px;
    padding: 0 44px 0 42px;
    font: inherit;
    font-size: 16px; /* ≥16px stops iOS zooming on focus */
    color: #fff;
    background: rgba(20, 20, 20, 0.82);
    backdrop-filter: blur(10px);
    -webkit-backdrop-filter: blur(10px);
    border: 1px solid rgba(255, 255, 255, 0.14);
    border-radius: 24px;
    box-shadow: 0 6px 24px rgba(0, 0, 0, 0.55);
    outline: none;
    transition:
      border-color 0.15s,
      box-shadow 0.15s;
    appearance: none;
  }
  input::-webkit-search-cancel-button {
    display: none;
  }
  input:focus {
    border-color: rgba(255, 210, 120, 0.7);
    box-shadow:
      0 6px 24px rgba(0, 0, 0, 0.55),
      0 0 0 3px rgba(255, 210, 120, 0.18);
  }
  .open input {
    border-radius: 24px 24px 12px 12px;
  }
  input::placeholder {
    color: #8d8d8d;
  }
  .clear,
  .hint {
    position: absolute;
    right: 10px;
    top: 50%;
    transform: translateY(-50%);
  }
  .clear {
    width: 30px;
    height: 30px;
    font-size: 20px;
    line-height: 1;
    color: #aaa;
    background: rgba(255, 255, 255, 0.08);
    border: none;
    border-radius: 50%;
    cursor: pointer;
  }
  .clear:hover {
    color: #fff;
    background: rgba(255, 255, 255, 0.16);
  }
  .hint {
    right: 14px;
    padding: 2px 7px;
    font: inherit;
    font-size: 12px;
    color: #888;
    border: 1px solid #444;
    border-radius: 5px;
    pointer-events: none;
  }
  input:focus ~ .hint {
    display: none;
  }
  /* No keyboard shortcut to show on touch screens. */
  @media (hover: none) {
    .hint {
      display: none;
    }
  }
  ul {
    position: absolute;
    top: calc(100% + 6px);
    left: 0;
    right: 0;
    margin: 0;
    padding: 6px;
    list-style: none;
    background: rgba(20, 20, 20, 0.96);
    backdrop-filter: blur(10px);
    -webkit-backdrop-filter: blur(10px);
    border: 1px solid rgba(255, 255, 255, 0.14);
    border-radius: 14px;
    box-shadow: 0 12px 32px rgba(0, 0, 0, 0.6);
    max-height: 60dvh;
    overflow-y: auto;
  }
  li {
    display: flex;
    justify-content: space-between;
    gap: 12px;
    padding: 10px 12px;
    border-radius: 8px;
    cursor: pointer;
  }
  li.active {
    background: rgba(255, 210, 120, 0.12);
  }
  .word {
    flex: none;
  }
  .en {
    flex: 1;
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    font-size: 13px;
    font-style: italic;
    color: #9aa7b4;
    align-self: center;
  }
  .count {
    flex: none;
    margin-left: auto;
    color: #888;
    font-size: 14px;
    font-variant-numeric: tabular-nums;
  }
  .empty {
    color: #888;
    cursor: default;
  }
</style>
