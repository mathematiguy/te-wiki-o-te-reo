"""Stage layouts: word vectors -> 2D t-SNE and UMAP layouts, as the CSVs the web app loads.

    python3 -m pumotomoto.stages.layouts --model ... --sentences ... --tsne ... --umap ... [parameters]

As in notebooks/te_ara_language_model.ipynb: the vectors are L2-normalised, turned into a
cosine-similarity matrix, and each word is described by its row of that matrix (its similarity
to every other word). t-SNE and UMAP project those rows to two dimensions. Each CSV has
word, x_coord, y_coord, word_count (occurrences in the phrase-joined corpus) and rank
(1 = most frequent). The t-SNE settings default to scikit-learn 0.19's, which the notebook used.
"""

from collections import Counter
from pathlib import Path

import click
import numpy as np
import yaml
from gensim.models import Word2Vec
from sklearn.manifold import TSNE


def similarity_rows(model: Word2Vec) -> tuple[list[str], np.ndarray]:
    """Vocabulary, most frequent first, and its cosine-similarity matrix."""
    words = sorted(model.wv.index_to_key, key=lambda w: (-model.wv.get_vecattr(w, "count"), model.wv.key_to_index[w]))
    vectors = np.stack([model.wv.get_vector(w, norm=True) for w in words])
    return words, vectors @ vectors.T


def write_layout(path: Path, words: list[str], xy: np.ndarray, counts: Counter) -> None:
    order = sorted(range(len(words)), key=lambda i: (-counts[words[i]], i))
    rank = {i: r + 1 for r, i in enumerate(order)}
    lines = ["word,x_coord,y_coord,word_count,rank"]
    for i in order:
        lines.append(f"{words[i]},{xy[i, 0]:.6f},{xy[i, 1]:.6f},{counts[words[i]]},{rank[i]}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


@click.command()
@click.option("--model", "model_dir", type=click.Path(exists=True, path_type=Path), required=True)
@click.option("--sentences", type=click.Path(exists=True, path_type=Path), required=True)
@click.option("--tsne", "tsne_path", type=click.Path(path_type=Path), required=True)
@click.option("--umap", "umap_path", type=click.Path(path_type=Path), required=True)
@click.option("--params", "params_path", default="params.yaml", type=click.Path(exists=True, path_type=Path))
def main(model_dir, sentences, tsne_path, umap_path, params_path):
    params = yaml.safe_load(params_path.read_text(encoding="utf-8"))["stages"]["layouts"]
    model = Word2Vec.load(str(model_dir / "word2vec.model"))
    words, sim = similarity_rows(model)
    counts = Counter(w for line in sentences.read_text(encoding="utf-8").splitlines() for w in line.split())
    click.echo(f"{len(words):,} words; similarity matrix {sim.shape}")

    tsne_xy = TSNE(n_components=2, **params["tsne"]).fit_transform(sim)
    write_layout(tsne_path, words, tsne_xy, counts)
    click.echo(f"t-SNE -> {tsne_path}")

    import umap  # slow import (numba); only needed here

    umap_xy = umap.UMAP(n_components=2, **params["umap"]).fit_transform(sim)
    write_layout(umap_path, words, umap_xy, counts)
    click.echo(f"UMAP -> {umap_path}")


if __name__ == "__main__":
    main()
