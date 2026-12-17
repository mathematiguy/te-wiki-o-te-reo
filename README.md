# te-wiki-o-te-reo
NLP for Te Reo Māori for Te Wiki o Te Reo 2018  

## Pūmotomoto (`web/`)

Pūmotomoto is an interactive map of Māori words laid out by word-embedding similarity. It is a
rewrite of the D3 mock-up in `D3/`, built with Svelte 5, TypeScript and Vite, and
drawn on a canvas so it stays fast on phones.

- Search ignores macrons and case (`nga` finds `ngā`); press `/` to jump to it.
- Tap or click a word to see its frequency, a Te Aka dictionary link and nearby words.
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

## Attribution

The Te Ara word layouts are derived from the Māori-language text of
[Te Ara – the Encyclopedia of New Zealand](https://teara.govt.nz/mi).
Licensed by Manatū Taonga Ministry for Culture and Heritage for re-use under the
[Creative Commons Attribution-NonCommercial 3.0 New Zealand Licence](http://creativecommons.org/licenses/by-nc/3.0/nz/).
The same credit is shown in the map's About panel (the ⓘ button).
