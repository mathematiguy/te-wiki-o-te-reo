<script lang="ts">
  import { T, fill, md } from './text.svelte';

  let { ontour }: { ontour: () => void } = $props();

  let dialog: HTMLDialogElement;
  type Tab = 'about' | 'nerds' | 'me';
  let tab = $state<Tab>('about');

  // The About me tab appears once its text in text.yaml (about: me:) is written.
  const tabs = $derived<Tab[]>((T.about.me ?? '').trim() ? ['about', 'nerds', 'me'] : ['about', 'nerds']);

  export function open() {
    tab = 'about';
    dialog.showModal();
  }

  function close() {
    dialog.close();
  }

  function replayTour() {
    close();
    ontour();
  }

  // Clicking the backdrop (outside the panel) closes the dialog.
  function onclick(e: MouseEvent) {
    if (e.target === dialog) close();
  }

  function onTabKey(e: KeyboardEvent) {
    if (e.key === 'ArrowRight' || e.key === 'ArrowLeft') {
      const step = e.key === 'ArrowRight' ? 1 : -1;
      tab = tabs[(tabs.indexOf(tab) + step + tabs.length) % tabs.length];
      document.getElementById(`tab-${tab}`)?.focus();
    }
  }
</script>

<dialog bind:this={dialog} {onclick} aria-labelledby="about-title">
  <div class="panel">
    <header>
      <h2 id="about-title">{T.about.heading}</h2>
      <button class="close" onclick={close} aria-label={T.about.close}>×</button>
    </header>

    <div class="tabs" role="tablist" aria-label={T.about.tabs_screen_reader}>
      <button
        id="tab-about"
        role="tab"
        aria-selected={tab === 'about'}
        aria-controls="panel-about"
        tabindex={tab === 'about' ? 0 : -1}
        onclick={() => (tab = 'about')}
        onkeydown={onTabKey}>{T.about.tab}</button
      >
      <button
        id="tab-nerds"
        role="tab"
        aria-selected={tab === 'nerds'}
        aria-controls="panel-nerds"
        tabindex={tab === 'nerds' ? 0 : -1}
        onclick={() => (tab = 'nerds')}
        onkeydown={onTabKey}>{T.about.nerds_tab}</button
      >
      {#if tabs.includes('me')}
        <button
          id="tab-me"
          role="tab"
          aria-selected={tab === 'me'}
          aria-controls="panel-me"
          tabindex={tab === 'me' ? 0 : -1}
          onclick={() => (tab = 'me')}
          onkeydown={onTabKey}>{T.about.me_tab}</button
        >
      {/if}
    </div>

    <!-- The text is Markdown from src/content/text.yaml (about:), escaped and converted by md(). -->
    {#if tab === 'about'}
      <div id="panel-about" role="tabpanel" aria-labelledby="tab-about">
        {@html md(fill(T.about.text))}
        <p>
          <button class="link" onclick={replayTour}>{T.about.replay_tour}</button>
        </p>

        <h3>{T.about.source_heading}</h3>
        {@html md(fill(T.about.source))}
        <div class="licence">{@html md(T.about.licence)}</div>
      </div>
    {:else if tab === 'me'}
      <div id="panel-me" role="tabpanel" aria-labelledby="tab-me">
        {@html md(fill(T.about.me))}
      </div>
    {:else}
      <div id="panel-nerds" role="tabpanel" aria-labelledby="tab-nerds">
        {#each T.about.nerds as section (section.heading)}
          <h3>{section.heading}</h3>
          {@html md(fill(section.text))}
        {/each}
      </div>
    {/if}
  </div>
</dialog>

<style>
  dialog {
    width: min(520px, calc(100% - 24px));
    max-height: calc(100dvh - 48px);
    box-sizing: border-box;
    padding: 0;
    color: #eee;
    background: #141414;
    border: 1px solid #555;
    border-radius: 12px;
    box-shadow: 0 12px 32px rgba(0, 0, 0, 0.7);
  }
  dialog {
    overflow-y: auto;
    overscroll-behavior: contain;
  }
  dialog::backdrop {
    background: rgba(0, 0, 0, 0.6);
  }
  .panel {
    padding: 16px 20px 20px;
  }
  header {
    display: flex;
    align-items: start;
    justify-content: space-between;
    gap: 8px;
  }
  h2 {
    margin: 0 0 8px;
    font-size: 20px;
    font-weight: 600;
  }
  .tabs {
    display: flex;
    gap: 4px;
    margin: 4px 0 14px;
    border-bottom: 1px solid #333;
  }
  [role='tab'] {
    margin-bottom: -1px;
    padding: 8px 12px;
    font: inherit;
    font-size: 15px;
    color: #999;
    background: none;
    border: none;
    border-bottom: 2px solid transparent;
    cursor: pointer;
  }
  [role='tab']:hover {
    color: #ddd;
  }
  [role='tab'][aria-selected='true'] {
    color: #fff;
    border-bottom-color: #e05a47;
  }
  dialog :global(code) {
    font-size: 0.9em;
    padding: 1px 4px;
    background: #222;
    border-radius: 4px;
  }
  [role='tabpanel'] > h3:first-child {
    margin-top: 0;
  }
  h3 {
    margin: 18px 0 6px;
    font-size: 13px;
    font-weight: 500;
    color: #888;
    text-transform: uppercase;
    letter-spacing: 0.04em;
  }
  dialog :global(p) {
    margin: 0 0 10px;
    font-size: 15px;
    line-height: 1.5;
    color: #ccc;
  }
  .licence :global(p) {
    margin: 0;
  }
  .licence {
    margin: 0 0 10px;
    padding: 10px 12px;
    font-size: 14px;
    background: #1d1d1d;
    border-left: 3px solid #c0392b;
    border-radius: 4px;
  }
  dialog :global(a),
  .link {
    color: #f08a78;
  }
  .link {
    padding: 0;
    font: inherit;
    text-decoration: underline;
    background: none;
    border: none;
    cursor: pointer;
  }
  .close {
    flex: none;
    width: 36px;
    height: 36px;
    margin: -6px -10px 0 0;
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
</style>
