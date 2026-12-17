"""Stage clean_te_ara: Te Ara's Māori-language text -> one cleaned sentence per line.

    python3 -m pumotomoto.stages.clean_te_ara --source ... --output ... --metrics ...

Follows notebooks/cleaning-te-ara.ipynb; the steps are described in pumotomoto/corpus.py.
"""

import json
from pathlib import Path

import click

from pumotomoto.corpus import clean_corpus


@click.command()
@click.option("--source", type=click.Path(exists=True, path_type=Path), required=True)
@click.option("--output", type=click.Path(path_type=Path), required=True)
@click.option("--metrics", type=click.Path(path_type=Path), required=True)
def main(source, output, metrics):
    sentences, stats = clean_corpus(source.read_text(encoding="utf-8"))
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(sentences) + "\n", encoding="utf-8")
    metrics.parent.mkdir(parents=True, exist_ok=True)
    metrics.write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    for k, v in stats.items():
        click.echo(f"{k:>24}: {v:,}")


if __name__ == "__main__":
    main()
