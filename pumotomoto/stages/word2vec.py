"""Stage word2vec: train skip-gram word vectors on the phrase-joined sentences.

    python3 -m pumotomoto.stages.word2vec --input ... --output ... [parameters]

As in notebooks/te_ara_language_model.ipynb: Word2Vec(size=100, window=5, min_count=20, sg=1)
trains for gensim's default 5 epochs, then model.train() runs 10 more. Unlike the notebook,
a seed and a single worker make the run deterministic (with PYTHONHASHSEED fixed, as in the
analysis container).
"""

import json
from pathlib import Path

import click
from gensim.models import Word2Vec
from gensim.models.word2vec import LineSentence


@click.command()
@click.option("--input", "input_path", type=click.Path(exists=True, path_type=Path), required=True)
@click.option("--output", type=click.Path(path_type=Path), required=True, help="Directory for the model.")
@click.option("--metrics", type=click.Path(path_type=Path), required=True)
@click.option("--vector-size", type=int, required=True)
@click.option("--window", type=int, required=True)
@click.option("--min-count", type=int, required=True)
@click.option("--sg", type=int, required=True)
@click.option("--initial-epochs", type=int, required=True)
@click.option("--extra-epochs", type=int, required=True)
@click.option("--workers", type=int, required=True)
@click.option("--seed", type=int, required=True)
def main(input_path, output, metrics, vector_size, window, min_count, sg, initial_epochs, extra_epochs, workers, seed):
    sentences = LineSentence(str(input_path))
    model = Word2Vec(
        sentences,
        vector_size=vector_size,
        window=window,
        min_count=min_count,
        sg=sg,
        workers=workers,
        seed=seed,
        epochs=initial_epochs,
    )
    model.train(sentences, total_examples=model.corpus_count, epochs=extra_epochs)
    output.mkdir(parents=True, exist_ok=True)
    model.save(str(output / "word2vec.model"))

    stats = {"vocabulary": len(model.wv), "corpus_sentences": model.corpus_count, "corpus_words": model.corpus_total_words}
    metrics.parent.mkdir(parents=True, exist_ok=True)
    metrics.write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    for k, v in stats.items():
        click.echo(f"{k:>16}: {v:,}")


if __name__ == "__main__":
    main()
