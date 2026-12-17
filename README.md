# te-wiki-o-te-reo
NLP for Te Reo Māori for Te Wiki o Te Reo 2018  

## Kupu map (`web/`)

An interactive map of Māori words laid out by word-embedding similarity. It is a
rewrite of the D3 mock-up in `D3/`, built with Svelte 5, TypeScript and Vite, and
drawn on a canvas so it stays fast on phones.

- Search ignores macrons and case (`nga` finds `ngā`); press `/` to jump to it.
- Tap or click a word to see its frequency, a Te Aka dictionary link and nearby words.
- Pinch/scroll to zoom, drag to pan; the map refits on resize and rotation.
- The URL keeps the corpus and selected word, e.g. `#c=niupepa&w=aroha`, so views can be shared.
- Corpora: Niupepa (t-SNE), Te Ara (t-SNE) and Te Ara (UMAP), from `web/public/data/`.

Everything runs in Docker:

```sh
make web-docker   # build the node image (once)
make web-dev      # dev server on http://localhost:5173
make web-test     # unit tests
make web-check    # type and Svelte checks
make web-build    # static site in web/dist/, deployable to any static host
```
