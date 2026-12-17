"""Stage salience: word vectors + layout -> each word's salience at a range of zoom levels
(pumotomoto/salience.py explains it), for the web app to choose which words to label.

    python3 -m pumotomoto.stages.salience --model ... --layout ... --output ... --numbers ...

Words on the map that the model doesn't have (its phrases and cleaning differ a little from the
2018 run that made the layout) get average centrality: their score is their frequency factor alone.
"""

from __future__ import annotations

import json
from pathlib import Path

import click
import numpy as np
import yaml
from gensim.models import Word2Vec

from pumotomoto.salience import Params, csls, frequency_factor, mutual_neighbours, normalise_layout, salience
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
    keys = ("zooms", "out_degree", "hub_neighbours", "damping", "min_window", "frequency_weight", "global_weight")
    params = Params(**{k: cfg[k] for k in keys})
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
    counts = np.array([w.count for w in layout.words], dtype=float)
    freq_all = frequency_factor(counts, params.frequency_weight)
    scores = np.repeat(freq_all[:, None], len(params.zooms), axis=1)  # missing words: frequency alone
    scores[have], parts = salience(xy, sim, counts[have], params)
    scores[have] *= freq_all[have, None] / parts["frequency"][:, None]  # one frequency scale for all words
    write_json(words, params.zooms, scores, output_path)

    # Numbers for the report: how the score differs from frequency, overall and in example windows.
    cos = vectors / np.linalg.norm(vectors, axis=1, keepdims=True)
    cos = cos @ cos.T
    np.fill_diagonal(cos, -np.inf)
    k = params.out_degree
    plain_hubs = np.bincount(np.argsort(-cos, axis=1)[:, :k].ravel(), minlength=len(have))
    sim_ = sim.copy()
    np.fill_diagonal(sim_, -np.inf)
    csls_hubs = np.bincount(np.argsort(-sim_, axis=1)[:, :k].ravel(), minlength=len(have))
    mutual_degree = mutual_neighbours(sim, k).sum(axis=1)
    glob = parts["global"]

    # Example areas: the words in a window round each example word, ranked by each word's own
    # scores (as the site would rank what is on screen).
    index = {w: j for j, w in enumerate(words[i] for i in have)}
    zi_of = {z: i for i, z in enumerate(params.zooms)}
    examples = []
    for ex in report["examples"]:
        j, zi = index[ex["word"]], zi_of[ex["zoom"]]
        window = np.flatnonzero(((xy - xy[j]) ** 2).sum(axis=1) <= (0.5 / ex["zoom"]) ** 2)
        top = report["top"]
        rank = lambda key: [words[have[o]] for o in window[np.argsort(-key[window], kind="stable")][:top]]  # noqa: E731
        examples.append({
            "word": ex["word"],
            "zoom": ex["zoom"],
            "window": len(window),
            "by_frequency": rank(counts[have]),
            "by_local": rank(parts["local"][:, zi]),
            "by_score": rank(scores[have, zi]),
        })

    per_zoom = []
    for zi, z in enumerate(params.zooms):
        s = scores[have, zi]
        order = np.argsort(-s)
        per_zoom.append({
            "zoom": z,
            "radius": 0.5 / z,
            "ranked": int((parts["local"][:, zi] != 1).sum()),
            "spearman_with_count": round(spearman(s, counts[have]), 3),
            "top": [[words[have[o]], round(float(s[o]), 2)] for o in order[: report["top"]]],
        })

    # The same parts combined with other weights, to show why params.yaml's were chosen.
    comparison = []
    for setting in report["compare"]:
        gw, fw = setting["global_weight"], setting["frequency_weight"]
        sc = parts["local"] / glob[:, None] ** gw * frequency_factor(counts[have], fw)[:, None]
        z_all = zi_of[report["map_zoom"]]
        row = {
            "global_weight": gw,
            "frequency_weight": fw,
            "chosen": gw == params.global_weight and fw == params.frequency_weight,
            "spearman_with_count": [round(spearman(sc[:, i], counts[have]), 2) for i in range(len(params.zooms))],
            "top_whole_map": [words[have[o]] for o in np.argsort(-sc[:, z_all])[: report["top"]]],
            "examples": [],
        }
        for ex in report["examples"]:
            j = index[ex["word"]]
            d2 = ((xy - xy[j]) ** 2).sum(axis=1)
            window = np.flatnonzero(d2 <= (0.5 / ex["zoom"]) ** 2)
            order = window[np.argsort(-sc[window, zi_of[ex["zoom"]]])][: report["compare_top"]]
            row["examples"].append([words[have[o]] for o in order])
        comparison.append(row)

    frequent = [words[i] for i in range(report["frequent"])]
    numbers = {
        "model": str(model_path),
        "layout": str(layout_path),
        "words": len(words),
        "in_model": len(have),
        "missing": missing,
        "params": {**{p: getattr(params, p) for p in keys if p != "zooms"}, "zooms": params.zooms},
        "per_zoom": per_zoom,
        "frequent": [
            {"word": w, "count": int(counts[words.index(w)]),
             "salience": [round(float(x), 2) for x in scores[words.index(w)]]}
            for w in frequent
        ],
        "hubs": {
            "plain_top": [[words[have[o]], int(plain_hubs[o])] for o in np.argsort(-plain_hubs)[: report["top"]]],
            "csls_top": [[words[have[o]], int(csls_hubs[o])] for o in np.argsort(-csls_hubs)[: report["top"]]],
            "mutual_top": [[words[have[o]], int(mutual_degree[o])] for o in np.argsort(-mutual_degree)[: report["top"]]],
            "global_top": [[words[have[o]], round(float(glob[o]), 2)] for o in np.argsort(-glob)[: report["top"]]],
            "isolated": int((mutual_degree == 0).sum()),
        },
        "examples": examples,
        "comparison": comparison,
        "global_range": [round(float(glob.min()), 2), round(float(np.median(glob)), 2), round(float(glob.max()), 2)],
        "global_lowest": [[words[have[o]], round(float(glob[o]), 2)] for o in np.argsort(glob)[: report["top"]]],
    }
    out = {"stage": "salience", "sources": [str(model_path), str(layout_path), "params.yaml"], "numbers": numbers}
    numbers_path.mkdir(parents=True, exist_ok=True)
    (numbers_path / "numbers.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    click.echo(f"salience for {len(have)} of {len(words)} words at zooms {params.zooms} -> {output_path}")


if __name__ == "__main__":
    main()
