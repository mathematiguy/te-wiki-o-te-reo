"""Stage phrases: join frequent word pairs, then pairs again, into phrases (kōrero_tuku_iho).

    python3 -m pumotomoto.stages.phrases --input ... --output ... --min-count 5 --threshold 10

As in notebooks/te_ara_language_model.ipynb: gensim's Phrases model is trained on the
sentences and applied (bigrams), then trained on the result and applied again (trigrams).
"""

import json
from pathlib import Path

import click
from gensim.models.phrases import Phrases
from gensim.models.word2vec import LineSentence


def apply_phrases(sentences: list[list[str]], min_count: int, threshold: float) -> list[list[str]]:
    model = Phrases(sentences, min_count=min_count, threshold=threshold).freeze()
    return [model[s] for s in sentences]


@click.command()
@click.option("--input", "input_path", type=click.Path(exists=True, path_type=Path), required=True)
@click.option("--output", type=click.Path(path_type=Path), required=True)
@click.option("--metrics", type=click.Path(path_type=Path), required=True)
@click.option("--min-count", type=int, required=True)
@click.option("--threshold", type=float, required=True)
def main(input_path, output, metrics, min_count, threshold):
    sentences = list(LineSentence(str(input_path)))
    bigrams = apply_phrases(sentences, min_count, threshold)
    trigrams = apply_phrases(bigrams, min_count, threshold)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(" ".join(s) for s in trigrams) + "\n", encoding="utf-8")

    tokens = [w for s in trigrams for w in s]
    stats = {
        "sentences": len(trigrams),
        "tokens": len(tokens),
        "types": len(set(tokens)),
        "phrase_types": len({w for w in tokens if "_" in w}),
    }
    metrics.parent.mkdir(parents=True, exist_ok=True)
    metrics.write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    for k, v in stats.items():
        click.echo(f"{k:>14}: {v:,}")


if __name__ == "__main__":
    main()
