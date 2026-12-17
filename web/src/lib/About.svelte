<script lang="ts">
  let { ontour }: { ontour: () => void } = $props();

  let dialog: HTMLDialogElement;
  let tab = $state<'about' | 'nerds'>('about');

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
      tab = tab === 'about' ? 'nerds' : 'about';
      document.getElementById(`tab-${tab}`)?.focus();
    }
  }
</script>

<dialog bind:this={dialog} {onclick} aria-labelledby="about-title">
  <div class="panel">
    <header>
      <h2 id="about-title">Pūmotomoto</h2>
      <button class="close" onclick={close} aria-label="Close">×</button>
    </header>

    <div class="tabs" role="tablist" aria-label="About sections">
      <button
        id="tab-about"
        role="tab"
        aria-selected={tab === 'about'}
        aria-controls="panel-about"
        tabindex={tab === 'about' ? 0 : -1}
        onclick={() => (tab = 'about')}
        onkeydown={onTabKey}>About</button
      >
      <button
        id="tab-nerds"
        role="tab"
        aria-selected={tab === 'nerds'}
        aria-controls="panel-nerds"
        tabindex={tab === 'nerds' ? 0 : -1}
        onclick={() => (tab = 'nerds')}
        onkeydown={onTabKey}>For nerds</button
      >
    </div>

    {#if tab === 'about'}
      <div id="panel-about" role="tabpanel" aria-labelledby="tab-about">
        <p>
          Pūmotomoto is a map of words in te reo Māori. Each dot is a kupu that appears in Te Ara,
          the Encyclopedia of New Zealand.
        </p>
        <p>
          A computer read through all of Te Ara’s pages written in te reo Māori and paid attention to
          which words tend to turn up in the same kinds of sentences. Words that are used in similar
          ways are placed near each other. That is why you will find the names of birds gathered
          together, the months of the year side by side, and the names of the ancestral waka in one
          neighbourhood.
        </p>
        <p>
          Bigger, darker dots are words that appear more often. Tap any word to see how common it is,
          look it up in Te Aka Māori Dictionary, or jump to its neighbours.
        </p>
        <p>
          Some neighbourhoods are marked as themes, such as birds, sport or Te Tiriti o Waitangi. Open
          Themes to browse them, or tap a theme’s name on the map to see all of its words.
        </p>
        <p>
          Keep in mind that the map shows how words are <em>used</em>, not exactly what they mean.
          Words that sit together are often related, but not always in the way you might expect, and
          the map only knows what Te Ara has written.
        </p>
        <p>
          <button class="link" onclick={replayTour}>Take the tour again</button>
        </p>

        <h3>Source and licence</h3>
        <p>
          Word layout derived from the Māori-language text of
          <a href="https://teara.govt.nz/mi" target="_blank" rel="noopener">Te Ara – the Encyclopedia of New Zealand</a>.
        </p>
        <p class="licence">
          Licensed by Manatū Taonga Ministry for Culture and Heritage for re-use under the
          <a href="http://creativecommons.org/licenses/by-nc/3.0/nz/" target="_blank" rel="noopener license"
            >Creative Commons Attribution-NonCommercial 3.0 New Zealand Licence</a
          >.
        </p>
      </div>
    {:else}
      <div id="panel-nerds" role="tabpanel" aria-labelledby="tab-nerds">
        <h3>Corpus</h3>
        <p>
          The Māori-language edition of Te Ara: about 8.9 million characters across roughly 5,400
          pages. The text was split into sentences with NLTK, then cleaned: page markers and URLs
          removed, English words stripped out using the <code>taumahi</code> library from Te Hiku
          Media’s <code>nga-kupu</code> project, and everything lowercased with punctuation and digits
          removed.
        </p>

        <h3>Phrases</h3>
        <p>
          gensim’s <code>Phrases</code> model was run twice over the sentences, joining words that
          co-occur far more often than chance into bigrams and then trigrams. That is why some points
          are multi-word phrases, such as <em>kōrero tuku iho</em> or <em>tai rāwhiti</em> (stored as
          <code>kōrero_tuku_iho</code>).
        </p>

        <h3>Word vectors</h3>
        <p>
          A word2vec skip-gram model (gensim) was trained on the phrase-joined text, with 100
          dimensions, a context window of 5 words, and 10 further training epochs. Only words seen at
          least 20 times were kept, which leaves the 3,560 kupu on the map. Skip-gram learns a vector
          for each word that is good at predicting the words around it, so words that share contexts
          end up with similar vectors.
        </p>

        <h3>Layout</h3>
        <p>
          The vectors were L2-normalised and turned into a 3,560 × 3,560 cosine-similarity matrix.
          Each word is then described by its row, meaning its similarity to every other word, and
          t-SNE (scikit-learn, default settings) projects those rows down to two dimensions.
        </p>
        <p>
          t-SNE preserves local neighbourhoods well but not global geometry. Words that are close
          together are genuinely similar under the model, while the distance between two far-apart
          clusters, the axes and the overall orientation carry no meaning.
        </p>

        <h3>Themes</h3>
        <p>
          Themes were found by running DBSCAN over the 2D t-SNE layout to pick out dense groups of
          words, then curated by hand: only groups with a clear shared topic were kept and named, and
          two groups were merged into one theme only if they sit within about 3% of the map’s width of
          each other. Gaps were then filled by clustering the words left over, splitting regions too
          large to outline, and merging or dropping any group whose outline would cover another
          theme. About 2,000 of the 3,560 words now belong to one of 98 themes; the rest sit between
          them. Because themes come from the 2D layout rather than the original vectors, they
          inherit t-SNE’s strengths and quirks. Each outline is a padded convex hull of its words.
        </p>
        <p>
          The whole derivation is reproducible: the theme names and the clusters they come from are
          kept in a human-readable file, and a DVC pipeline re-runs the clustering, checks the
          themes, and writes a report on where each one comes from, including the clusters that were
          not used. The te reo Māori theme names are drafts awaiting review.
        </p>

        <h3>Drawing</h3>
        <p>
          Dot area grows with the log of a word’s frequency in the corpus, and colour follows its
          frequency rank. Labels are placed greedily, most frequent first, and a label is skipped if it
          would overlap one already drawn, so more labels appear as you zoom in. The “nearby” words on
          a word card are its nearest neighbours in the 2D layout, not in the original 100-dimensional
          space.
        </p>
        <p>
          The map itself is a Svelte app that draws everything on a single canvas, using d3-zoom for
          pan and zoom and a quadtree for picking the word under your finger or cursor.
        </p>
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
  code {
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
  p {
    margin: 0 0 10px;
    font-size: 15px;
    line-height: 1.5;
    color: #ccc;
  }
  .licence {
    padding: 10px 12px;
    font-size: 14px;
    background: #1d1d1d;
    border-left: 3px solid #c0392b;
    border-radius: 4px;
  }
  a,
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
