"""Stage salience: word vectors + layout -> each word's salience at a range of zoom levels
(pumotomoto/salience.py explains it), for the web app to choose which words to label.

    python3 -m pumotomoto.stages.salience --model ... --layout ... --output ... --numbers ...

Words on the map that the model doesn't have (its phrases and cleaning differ a little from the
2018 run that made the layout) get salience 1, the average, at every zoom.
"""

from __future__ import annotations

import json
from pathlib import Path

import click
import numpy as np
import yaml
from gensim.models import Word2Vec

from pumotomoto.salience import Params, csls, normalise_layout, salience, window_ranking
from pumotomoto.themes import read_layout


def spearman(a: np.ndarray, b: np.ndarray) -> float:
    ra = np.argsort(np.argsort(a))
    rb = np.argsort(np.argsort(b))
    return float(np.corrcoef(ra, rb)[0, 1])


def write_json(words, zooms, scores, path: Path) -> None:
    """One word per line, in the map's order: {"zooms": [...], "words": {"te": [s at each zoom], ...}}."""
    lines = [
        "  %s: %s" % (json.dumps(w, ensure_ascii=False), json.dumps([round(float(s), 3) for s in row]))
        for w, row in zip(words, scores)
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('{"zooms": %s, "words": {\n' % json.dumps(zooms) + ",\n".join(lines) + "\n}}\n",
                    encoding="utf-8")


@click.command()
@click.option("--model", "model_path", required=True, type=click.Path(exists=True, path_type=Path))
@click.option("--layout", "layout_path", required=True, type=click.Path(exists=True, path_type=Path))
@click.option("--params", "params_path", default="params.yaml", type=click.Path(exists=True, path_type=Path))
@click.option("--output", "output_path", required=True, type=click.Path(path_type=Path))
@click.option("--numbers", "numbers_path", required=True, type=click.Path(path_type=Path))
def main(model_path, layout_path, params_path, output_path, numbers_path):
    cfg = yaml.safe_load(params_path.read_text(encoding="utf-8"))["stages"]["salience"]
    params = Params(**{k: cfg[k] for k in ("zooms", "out_degree", "hub_neighbours", "damping", "min_window")})
    report = cfg["report"]

    layout = read_layout(layout_path)
    wv = Word2Vec.load(str(model_path / "word2vec.model")).wv
    words = [w.word for w in layout.words]
    have = [i for i, w in enumerate(words) if w in wv.key_to_index]
    missing = [w for w in words if w not in wv.key_to_index]

    xy_all = normalise_layout(np.array([[w.x, w.y] for w in layout.words]))
    xy = xy_all[have]
    vectors = np.array([wv[words[i]] for i in have], dtype=np.float64)
    sim = csls(vectors, params.hub_neighbours)
    scores = np.ones((len(words), len(params.zooms)))
    scores[have] = salience(xy, sim, params)
    write_json(words, params.zooms, scores, output_path)

    # Numbers for the report: how salience differs from frequency, overall and in example windows.
    counts = np.array([w.count for w in layout.words], dtype=float)
    cos = vectors / np.linalg.norm(vectors, axis=1, keepdims=True)
    cos = cos @ cos.T
    np.fill_diagonal(cos, -np.inf)
    plain_hubs = np.bincount(np.argsort(-cos, axis=1)[:, : params.out_degree].ravel(), minlength=len(have))
    sim_ = sim.copy()
    np.fill_diagonal(sim_, -np.inf)
    csls_hubs = np.bincount(np.argsort(-sim_, axis=1)[:, : params.out_degree].ravel(), minlength=len(have))

    index = {w: j for j, w in enumerate(words[i] for i in have)}
    examples = []
    for ex in report["examples"]:
        j = index[ex["word"]]
        window, pr = window_ranking(xy, sim, j, ex["zoom"], params)
        names = [words[have[w]] for w in window]
        by_freq = sorted(range(len(window)), key=lambda a: -counts[have[window[a]]])
        by_sal = sorted(range(len(window)), key=lambda a: -pr[a])
        top = report["top"]
        examples.append({
            "word": ex["word"],
            "zoom": ex["zoom"],
            "window": len(window),
            "by_frequency": [names[a] for a in by_freq[:top]],
            "by_salience": [[names[a], round(float(pr[a]), 2)] for a in by_sal[:top]],
        })

    per_zoom = []
    for zi, z in enumerate(params.zooms):
        s = scores[have, zi]
        order = np.argsort(-s)
        windows = int((s != 1).sum())
        per_zoom.append({
            "zoom": z,
            "radius": 0.5 / z,
            "ranked": windows,
            "spearman_with_count": round(spearman(s, counts[have]), 3),
            "top": [[words[have[o]], round(float(s[o]), 2)] for o in order[: report["top"]]],
        })

    frequent = [words[i] for i in range(report["frequent"])]
    numbers = {
        "model": str(model_path),
        "layout": str(layout_path),
        "words": len(words),
        "in_model": len(have),
        "missing": missing,
        "params": {**{k: getattr(params, k) for k in ("out_degree", "hub_neighbours", "damping", "min_window")},
                   "zooms": params.zooms},
        "per_zoom": per_zoom,
        "frequent": [
            {"word": w, "count": int(counts[words.index(w)]),
             "salience": [round(float(x), 2) for x in scores[words.index(w)]]}
            for w in frequent
        ],
        "hubs": {
            "plain_top": [[words[have[o]], int(plain_hubs[o])] for o in np.argsort(-plain_hubs)[: report["top"]]],
            "csls_top": [[words[have[o]], int(csls_hubs[o])] for o in np.argsort(-csls_hubs)[: report["top"]]],
        },
        "examples": examples,
    }
    out = {"stage": "salience", "sources": [str(model_path), str(layout_path), "params.yaml"], "numbers": numbers}
    numbers_path.mkdir(parents=True, exist_ok=True)
    (numbers_path / "numbers.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    click.echo(f"salience for {len(have)} of {len(words)} words at zooms {params.zooms} -> {output_path}")


if __name__ == "__main__":
    main()
