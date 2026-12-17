<script lang="ts">
  import { onMount, tick } from 'svelte';
  import KupuMap from './lib/KupuMap.svelte';
  import Search from './lib/Search.svelte';
  import WordCard from './lib/WordCard.svelte';
  import { CORPORA, DEFAULT_CORPUS, findCorpus, loadCorpus, type Kupu } from './lib/data';

  let corpusId = $state(DEFAULT_CORPUS.id);
  let items = $state.raw<Kupu[]>([]);
  let selected = $state.raw<Kupu | null>(null);
  let query = $state('');
  let loading = $state(true);
  let error = $state<string | null>(null);

  let map: KupuMap;
  let searchBox: Search;
  let loadToken = 0;

  const corpus = $derived(findCorpus(corpusId) ?? DEFAULT_CORPUS);

  /** URL hash holds the view so it can be shared: #c=niupepa&w=aroha */
  function readHash(): { corpus: string | null; word: string | null } {
    const p = new URLSearchParams(location.hash.slice(1));
    return { corpus: p.get('c'), word: p.get('w') };
  }

  function writeHash() {
    const p = new URLSearchParams({ c: corpusId });
    if (selected) p.set('w', selected.word);
    const hash = '#' + p.toString();
    if (hash !== location.hash) history.replaceState(null, '', hash);
  }

  async function show(id: string, word: string | null) {
    const token = ++loadToken;
    const c = findCorpus(id) ?? DEFAULT_CORPUS;
    corpusId = c.id;
    loading = true;
    error = null;
    try {
      const list = await loadCorpus(c);
      if (token !== loadToken) return;
      if (list !== items) {
        items = list;
        await tick(); // let the map rebuild for the new layout
      }
      const k = word ? list.find((x) => x.word === word) ?? null : null;
      select(k);
    } catch (e) {
      if (token === loadToken) error = e instanceof Error ? e.message : String(e);
    } finally {
      if (token === loadToken) loading = false;
    }
  }

  function select(k: Kupu | null) {
    selected = k;
    query = k ? k.label : '';
    if (k) map?.flyTo(k);
    writeHash();
  }

  function onCorpusChange(e: Event) {
    show((e.currentTarget as HTMLSelectElement).value, selected?.word ?? null);
  }

  function onGlobalKey(e: KeyboardEvent) {
    const target = e.target as HTMLElement;
    const typing = target.closest('input, select, textarea');
    if (e.key === '/' && !typing) {
      e.preventDefault();
      searchBox.focus();
    } else if (e.key === 'Escape' && !typing && selected) {
      select(null);
    }
  }

  onMount(() => {
    const h = readHash();
    show(h.corpus ?? DEFAULT_CORPUS.id, h.word);
    const onHash = () => {
      const h = readHash();
      if (h.corpus !== corpusId || h.word !== (selected?.word ?? null)) show(h.corpus ?? corpusId, h.word);
    };
    window.addEventListener('hashchange', onHash);
    return () => window.removeEventListener('hashchange', onHash);
  });
</script>

<svelte:window onkeydown={onGlobalKey} />

<main>
  <KupuMap bind:this={map} {items} {selected} onselect={select} />

  <div class="bar">
    <Search bind:this={searchBox} bind:value={query} {items} onpick={select} />
    <select value={corpusId} onchange={onCorpusChange} aria-label="Corpus and layout" title={corpus.description}>
      {#each CORPORA as c (c.id)}
        <option value={c.id}>{c.name}</option>
      {/each}
    </select>
  </div>

  <div class="controls" class:raised={selected !== null}>
    <button onclick={() => map.zoomBy(1.6)} aria-label="Zoom in">+</button>
    <button onclick={() => map.zoomBy(1 / 1.6)} aria-label="Zoom out">−</button>
    <button onclick={() => map.resetView()} aria-label="Show whole map" title="Show whole map">⤢</button>
  </div>

  {#if selected}
    <WordCard kupu={selected} {items} onpick={select} onclose={() => select(null)} />
  {/if}

  {#if loading}
    <p class="status">E uta ana… Loading</p>
  {:else if error}
    <p class="status error">{error}</p>
  {/if}
</main>

<style>
  main {
    position: fixed;
    inset: 0;
    overflow: hidden;
  }
  .bar {
    position: absolute;
    top: calc(12px + env(safe-area-inset-top));
    left: 12px;
    right: 12px;
    display: flex;
    gap: 8px;
    max-width: 520px;
  }
  select {
    flex: none;
    max-width: 40%;
    padding: 0 10px;
    font: inherit;
    font-size: 16px;
    color: #fff;
    background: #111;
    border: 1px solid #444;
    border-radius: 8px;
  }
  .controls {
    position: absolute;
    right: 12px;
    bottom: calc(12px + env(safe-area-inset-bottom));
    display: flex;
    flex-direction: column;
    gap: 6px;
  }
  .controls button {
    width: 44px;
    height: 44px;
    font-size: 22px;
    line-height: 1;
    color: #ddd;
    background: rgba(17, 17, 17, 0.94);
    border: 1px solid #444;
    border-radius: 8px;
    cursor: pointer;
  }
  .controls button:hover {
    color: #fff;
    background: #2a2a2a;
  }
  .status {
    position: absolute;
    top: 50%;
    left: 0;
    right: 0;
    margin: 0;
    text-align: center;
    color: #aaa;
  }
  .error {
    color: #f08a78;
  }
  @media (max-width: 639px) {
    .bar {
      left: 8px;
      right: 8px;
      top: calc(8px + env(safe-area-inset-top));
    }
    /* Hide zoom buttons behind the word card on phones; pinch works there. */
    .controls.raised {
      display: none;
    }
  }
</style>
