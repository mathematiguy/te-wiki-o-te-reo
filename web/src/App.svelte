<script lang="ts">
  import { onMount, tick } from 'svelte';
  import KupuMap from './lib/KupuMap.svelte';
  import Search from './lib/Search.svelte';
  import WordCard from './lib/WordCard.svelte';
  import ThemeCard from './lib/ThemeCard.svelte';
  import ThemePanel from './lib/ThemePanel.svelte';
  import Tour from './lib/Tour.svelte';
  import About from './lib/About.svelte';
  import { DEFAULT_CORPUS, findCorpus, loadCorpus, nearestInLayout, type Kupu } from './lib/data';
  import { buildThemes, loadThemeSpecs, type Theme } from './lib/themes';
  import { TOUR_STEPS, markTourSeen, tourSeen, type TourStep } from './lib/tour';
  import { T, counts } from './lib/text.svelte';

  const SHOW_THEMES_KEY = 'pumotomoto:show-themes';

  let corpusId = $state(DEFAULT_CORPUS.id);
  let items = $state.raw<Kupu[]>([]);
  let themes = $state.raw<Theme[]>([]);
  let selected = $state.raw<Kupu | null>(null);
  let activeTheme = $state.raw<Theme | null>(null);
  let showThemes = $state(readShowThemes());
  let themePanelOpen = $state(false);
  let query = $state('');
  let loading = $state(true);
  let error = $state<string | null>(null);
  let touring = $state(false);
  let tourHighlight = $state.raw<Kupu[]>([]);

  let map: KupuMap;
  let searchBox: Search;
  let about: About;
  let loadToken = 0;

  // Ring and prioritise labels for the tour stop, or else the open theme.
  const highlight = $derived(tourHighlight.length ? tourHighlight : (activeTheme?.members ?? []));

  function readShowThemes(): boolean {
    try {
      return localStorage.getItem(SHOW_THEMES_KEY) !== 'false';
    } catch {
      return true;
    }
  }

  // Counts for the {words}, {themes} and {themed_words} placeholders in the site's text.
  $effect(() => {
    counts.words = items.length;
    counts.themes = themes.length;
    counts.themed_words = themes.reduce((n, t) => n + t.members.length, 0);
  });

  $effect(() => {
    try {
      localStorage.setItem(SHOW_THEMES_KEY, String(showThemes));
    } catch {
      // storage unavailable: the setting just won't persist
    }
  });

  /** URL hash holds the view so it can be shared: #c=te-ara-tsne&w=aroha&t=manu */
  function readHash(): { corpus: string | null; word: string | null; theme: string | null } {
    const p = new URLSearchParams(location.hash.slice(1));
    return { corpus: p.get('c'), word: p.get('w'), theme: p.get('t') };
  }

  function writeHash() {
    const p = new URLSearchParams({ c: corpusId });
    if (activeTheme) p.set('t', activeTheme.id);
    if (selected) p.set('w', selected.word);
    const hash = '#' + p.toString();
    if (hash !== location.hash) history.replaceState(null, '', hash);
  }

  async function show(id: string, word: string | null, themeId: string | null = null) {
    const token = ++loadToken;
    const c = findCorpus(id) ?? DEFAULT_CORPUS;
    corpusId = c.id;
    loading = true;
    error = null;
    try {
      const [list, specs] = await Promise.all([loadCorpus(c), loadThemeSpecs(c)]);
      if (token !== loadToken) return;
      if (list !== items) {
        items = list;
        themes = buildThemes(specs, list);
        activeTheme = null;
        await tick(); // let the map rebuild for the new layout
      }
      const t = themeId ? themes.find((x) => x.id === themeId) ?? null : null;
      const k = word ? list.find((x) => x.word === word) ?? null : null;
      if (t) selectTheme(t, !k);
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

  function selectTheme(t: Theme | null, fly = true) {
    activeTheme = t;
    themePanelOpen = false;
    if (t) {
      if (selected) select(null);
      if (fly) map?.flyToBounds(t.bounds);
    }
    writeHash();
  }

  /** Map taps: a word selects it; empty space closes the word, then the theme. */
  function onMapSelect(k: Kupu | null) {
    if (!k && !selected && activeTheme) selectTheme(null);
    else select(k);
  }

  function startTour() {
    themePanelOpen = false;
    touring = true;
  }

  function endTour() {
    touring = false;
    tourHighlight = [];
    if (activeTheme) selectTheme(null);
    if (selected) select(null);
    markTourSeen();
  }

  function onTourStep(step: TourStep) {
    const find = (w: string) => items.find((k) => k.word === w) ?? null;
    tourHighlight = [];
    themePanelOpen = false;
    const theme = step.theme ? (themes.find((t) => t.id === step.theme) ?? null) : null;
    if (theme !== activeTheme) selectTheme(theme, false);
    if (step.select) {
      const k = find(step.select);
      if (k) select(k);
    } else if (selected) {
      select(null);
    }
    if (theme) {
      map.flyToBounds(theme.bounds);
    } else if (step.focus) {
      const k = find(step.focus.word);
      if (k) {
        tourHighlight = [k, ...nearestInLayout(items, k, step.focus.neighbours ?? 8)];
        map.flyTo(k, { zoom: step.focus.zoom });
      }
    } else if (step.overview) {
      map.resetView();
    }
  }

  function onGlobalKey(e: KeyboardEvent) {
    const target = e.target as HTMLElement;
    const typing = target.closest('input, select, textarea');
    if (touring) return;
    if (e.key === '/' && !typing) {
      e.preventDefault();
      searchBox.focus();
    } else if (e.key === 'Escape' && !typing) {
      if (themePanelOpen) themePanelOpen = false;
      else if (selected) select(null);
      else if (activeTheme) selectTheme(null);
    }
  }

  onMount(() => {
    const h = readHash();
    show(h.corpus ?? DEFAULT_CORPUS.id, h.word, h.theme).then(() => {
      // First visit: show the tour, unless they arrived via a shared link.
      if (!tourSeen() && !h.word && !h.theme && !error) startTour();
    });
    const onHash = () => {
      const h = readHash();
      if (
        h.corpus !== corpusId ||
        h.word !== (selected?.word ?? null) ||
        h.theme !== (activeTheme?.id ?? null)
      ) {
        show(h.corpus ?? corpusId, h.word, h.theme);
      }
    };
    window.addEventListener('hashchange', onHash);
    return () => window.removeEventListener('hashchange', onHash);
  });
</script>

<svelte:window onkeydown={onGlobalKey} />

<main>
  <KupuMap
    bind:this={map}
    {items}
    {selected}
    {highlight}
    {themes}
    {showThemes}
    {activeTheme}
    onselect={onMapSelect}
    onthemeselect={(t) => selectTheme(t)}
  />

  <div class="bar">
    <div class="search-slot" data-tour="search">
      <Search bind:this={searchBox} bind:value={query} {items} onpick={select} />
    </div>
    {#if themes.length}
      <button
        class="themes-button"
        class:on={themePanelOpen}
        onclick={() => (themePanelOpen = !themePanelOpen)}
        aria-expanded={themePanelOpen}
        data-tour="themes"
      >
        {T.buttons.themes}
      </button>
      {#if themePanelOpen}
        <ThemePanel
          {themes}
          active={activeTheme}
          bind:showThemes
          onpick={(t) => selectTheme(t)}
          onclose={() => (themePanelOpen = false)}
        />
      {/if}
    {/if}
  </div>

  <div class="controls" class:raised={(selected !== null || activeTheme !== null) && !touring} data-tour="controls">
    <button onclick={() => about.open()} aria-label={T.buttons.about.screen_reader} title={T.buttons.about.tooltip}
      >ⓘ</button
    >
    <button onclick={startTour} aria-label={T.buttons.tour.screen_reader} title={T.buttons.tour.tooltip}>?</button>
    <button onclick={() => map.zoomBy(1.6)} aria-label={T.buttons.zoom_in.screen_reader}>+</button>
    <button onclick={() => map.zoomBy(1 / 1.6)} aria-label={T.buttons.zoom_out.screen_reader}>−</button>
    <button
      onclick={() => map.resetView()}
      aria-label={T.buttons.whole_map.screen_reader}
      title={T.buttons.whole_map.tooltip}>⤢</button
    >
  </div>

  {#if selected}
    <WordCard kupu={selected} {items} onpick={select} onclose={() => select(null)} />
  {:else if activeTheme && !touring}
    <ThemeCard theme={activeTheme} onpick={select} onclose={() => selectTheme(null)} />
  {/if}

  <About bind:this={about} ontour={startTour} />

  {#if touring && items.length}
    <Tour steps={TOUR_STEPS} onstep={onTourStep} onclose={endTour} />
  {/if}

  {#if loading}
    <p class="status">{T.page.loading}</p>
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
  .search-slot {
    flex: 1;
    min-width: 0;
    display: flex;
  }
  .themes-button {
    flex: none;
    padding: 0 14px;
    font: inherit;
    font-size: 15px;
    color: #eee;
    background: #111;
    border: 1px solid #444;
    border-radius: 8px;
    cursor: pointer;
  }
  .themes-button:hover,
  .themes-button.on {
    color: #fff;
    background: #2a2418;
    border-color: #6b5a36;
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
