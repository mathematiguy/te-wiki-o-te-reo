# te-wiki-o-te-reo
NLP for Te Reo Māori for Te Wiki o Te Reo 2018  

## Pūmotomoto (`web/`)

Pūmotomoto is an interactive map of Māori words laid out by word-embedding similarity. It is a
rewrite of the D3 mock-up in `D3/`, built with Svelte 5, TypeScript and Vite, and
drawn on a canvas so it stays fast on phones.

- Search ignores macrons and case (`nga` finds `ngā`); press `/` to jump to it.
- Tap or click a word to see its English, its frequency, a Te Aka dictionary link and nearby words.
- English: every word has a draft English translation (names are left untranslated), shown in
  search results, and by default also on the word card, beside nearby words, and on the map, which
  labels words and themes in English with the Māori under them in italics. The te reo Māori button
  switches to te reo Māori only (remembered on the device). Search finds words by their English too (`love` finds `aroha`).
- Pinch/scroll to zoom, drag to pan; the map refits on resize and rotation.
- Themes: 98 named neighbourhoods (birds, sport, Te Tiriti o Waitangi…) are outlined on the
  map and can be browsed from the Themes button. They live in
  `web/public/data/te-ara-tsne.themes.json`; edit names or move words between themes there.
- First-time visitors get a guided tour of the map; the `?` button replays it.
  Edit the tour's text and stops in `web/src/lib/tour.ts`.
- The URL keeps the selected word and theme, e.g. `#c=te-ara-tsne&t=manu&w=kiwi`, so views can be shared.
- Shows the Te Ara t-SNE layout. The Niupepa and Te Ara UMAP layouts in
  `web/public/data/` are still reachable with `#c=niupepa` or `#c=te-ara-umap`.

Everything runs in Docker:

```sh
make web-docker   # build the node image (once)
make web-dev      # dev server on http://localhost:5173
make web-test     # unit tests
make web-check    # type and Svelte checks
make web-build    # static site in web/dist/, deployable to any static host
```

`web/dist/` is committed: it is the folder published to the webserver (`publish` in
`gorbachev.yaml`). Run `make web-build` and commit `web/dist/` whenever the app or its data
changes, so the published site matches the source.

Pushing a change to `web/dist/` to `master` publishes it to GitHub Pages
(`.github/workflows/pages.yml`), at https://mathematiguy.github.io/te-wiki-o-te-reo/. One-time
setup: in the repository's Settings → Pages, set the source to **GitHub Actions**.

## Reproducible analysis (DVC)

The analysis behind the map runs as a [DVC](https://dvc.org) pipeline (`dvc.yaml`, parameters in
`params.yaml`) in its own container (`containers/analysis.Dockerfile`):

```sh
make analysis-docker   # build the analysis image (once)
make repro             # run the pipeline (dvc repro)
make dvc-status        # what is out of date
make analysis-test     # pipeline unit tests
```

```
sources/teara-mi-content.txt
  └─ clean_te_ara ─ phrases ─ word2vec ─ layouts (frozen) ─┬─ build_themes
                                                           ├─ cluster_candidates
                                                           ├─ build_translations
                                                           └─ salience (also uses word2vec)
```

`reports/pipeline/2026-12-17.tex` (compiled with `make reports`) describes the whole pipeline:
every stage, what it reads and writes, where its data lives, and how it compares with the 2018
notebooks. Its numbers come from the `pipeline_numbers` stage.

**Word vectors and layouts.** The stages `clean_te_ara`, `phrases`, `word2vec` and `layouts`
are the 2018 notebooks in `notebooks/` written as pipeline stages (code in `pumotomoto/`):
Te Ara's Māori-language text is split into sentences, stripped of page markers, URLs, English
words (found with `taumahi` from `nga-kupu/`) and digits; frequent word pairs are joined into
phrases twice; skip-gram word2vec is trained; and t-SNE and UMAP lay out each word's row of
the cosine-similarity matrix. Each stage writes counts to `metrics/te-ara/` (`dvc metrics show`).

The source text, `sources/teara-mi-content.txt`, is tracked with DVC
(`sources/teara-mi-content.txt.dvc`). It is the Te Ara text the notebooks used, copied from
`data/corpus/te-ara.txt` in the controlled-generation-for-ocr project; there is no DVC remote
yet, so copy it into place on a new machine.

The `layouts` stage is **frozen**: its outputs are the original 2018 layouts the map is built
on, recorded with `dvc commit`. Re-running it would make a new, different map (t-SNE and UMAP
are random, and the libraries have changed). To make a new layout deliberately, run
`dvc unfreeze layouts` and `make repro`. The Niupepa layout (`web/public/data/niupepa.csv`)
predates the pipeline and is not built by it.

**Themes.** `themes/te-ara-tsne.yaml` is the human-readable source for the map's themes: each
theme's te reo Māori and English names, a `name_status`, reviewer notes, and where its words come
from, written as "the cluster containing *seed word* in clustering pass *pass*". The
`build_themes` stage re-derives every theme with the DBSCAN passes in `params.yaml`, checks that
themes are compact and don't overlap, and writes:

- `web/public/data/te-ara-tsne.themes.json`, which the web app loads;
- `outputs/themes/te-ara-tsne/numbers.json`, every theme's names, review status, source clusters,
  words and extent, for the review document.

`cluster_candidates` writes `outputs/themes/te-ara-tsne-candidates/numbers.json`, every cluster in
every pass with the themes built from it, for finding new themes.

**Reports.** The documents in `reports/` are LaTeX (style: `reports/pumotomoto.sty`), as in
controlled-generation-for-ocr. They type no numbers, names or words themselves: inline Python
(PythonTeX, `\usepackage{pmnumbers}`) prints them from the stages' `outputs/**/numbers.json`
through `reports/values.py`, and each document ends with a table of the DVC outputs it read and
their hashes in `dvc.lock`. The review document is `reports/themes/te-ara-tsne.tex`; the
candidates worksheet is `reports/themes/te-ara-tsne-candidates.tex`. They compile to PDFs beside
them in a TeX Live container (`containers/latex.Dockerfile`); PDFs are not committed.

```sh
make latex-docker   # build the LaTeX image (once; TeX Live full, ~6 GB)
make repro          # write the numbers the reports read
make reports        # compile every reports/**/*.tex whose source or numbers changed
make reports-watch  # recompile on save
```

**Reviewing names.** The theme names were drafted by Claude and are marked `name_status: draft`.
To review one, edit its `name` / `english` in `themes/te-ara-tsne.yaml`, set
`name_status: reviewed`, and run `make repro && make reports`. The PDF shows how many names are
still drafts.

**Translations.** `translations/te-ara-tsne.yaml` gives every word on the map an English gloss,
or marks it as a proper noun with a short description (its header explains the format). The
glosses were drafted by Claude with each word's eight nearest map neighbours in view, choosing the
sense that fits the neighbours, and the file is marked `status: draft`; entries the drafter was
unsure of have `check: true`. The `build_translations` stage checks there is exactly one entry for
every word on the map and writes `web/public/data/te-ara-tsne.translations.json` (and counts to
`outputs/translations/te-ara-tsne/numbers.json`). After reviewing, set `status: reviewed` and run
`make repro`; the site then stops calling the translations drafts.

**Salience (which words to label).** The `salience` stage scores every word, at zoom levels 2× to
24×, by how central it is among the words around it on the map: its PageRank in a graph linking
words that are among each other's nearest by their word vectors (CSLS similarity), weighted by
frequency. It writes `web/public/data/te-ara-tsne.salience.json`: the map labels the words on screen
in order of salience at the current zoom (falling back to frequency without the file), and the numbers for `reports/salience/te-ara-tsne.tex`, which explains the method and compares
settings. It uses the `word2vec` stage's vectors, since the 2018 vectors behind the layout are lost.

## Attribution

The Te Ara word layouts are derived from the Māori-language text of
[Te Ara – the Encyclopedia of New Zealand](https://teara.govt.nz/mi).
Licensed by Manatū Taonga Ministry for Culture and Heritage for re-use under the
[Creative Commons Attribution-NonCommercial 3.0 New Zealand Licence](http://creativecommons.org/licenses/by-nc/3.0/nz/).
The same credit is shown in the map's About panel (the ⓘ button).
