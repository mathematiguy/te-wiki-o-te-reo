"""Stage pipeline_numbers: the numbers the pipeline report (reports/pipeline/) prints.

    python3 -m pumotomoto.stages.pipeline_numbers --output outputs/pipeline [inputs]

Collects, into outputs/pipeline/numbers.json:
- source: the Te Ara text (characters, bytes, articles);
- notebook: what the 2018 notebooks printed when they were run (parsed from the outputs saved in the
  .ipynb files), so the report can set the pipeline beside them without retyping a number;
- pipeline: the counts the vector stages wrote (metrics/te-ara/*.json), plus a few from their outputs;
- layouts: the published 2018 layouts (web/public/data/*.csv), and how this pipeline's vocabulary
  compares with theirs.
"""

from __future__ import annotations

import csv
import json
import re
from collections import Counter
from pathlib import Path

import click


def notebook_text(path: Path) -> list[tuple[str, str]]:
    """(source, printed output) for each code cell of a notebook."""
    cells = json.loads(path.read_text(encoding="utf-8"))["cells"]
    out = []
    for c in cells:
        if c["cell_type"] != "code":
            continue
        printed = []
        for o in c.get("outputs", []):
            t = o.get("text") or o.get("data", {}).get("text/plain") or ""
            printed.append("".join(t))
        out.append(("".join(c["source"]), "\n".join(printed)))
    return out


def find(cells, pattern, after=0, group=1, cast=int):
    """The first match of pattern in the printed outputs, from cell index `after` on."""
    for i, (_, printed) in enumerate(cells):
        if i < after:
            continue
        m = re.search(pattern, printed)
        if m:
            return cast(m.group(group)), i
    raise ValueError(f"no notebook output matches {pattern!r}")


def wall_time(cells, source_pattern):
    """The %%time wall time printed by the cell whose source matches."""
    for src, printed in cells:
        if re.search(source_pattern, src):
            m = re.search(r"Wall time: ([^\n]+)", printed)
            if m:
                return m.group(1).strip()
    raise ValueError(f"no timed cell matches {source_pattern!r}")


def notebook_numbers(cleaning: Path, language_model: Path) -> dict:
    c = notebook_text(cleaning)
    characters, _ = find(c, r"Te Ara has (\d+) characters")
    sentences, i = find(c, r"There are (\d+) sentences in te_ara")
    markers, _ = find(c, r"'### New article': (\d+)")
    after_markers, _ = find(c, r"There are (\d+) sentences in te_ara", after=i + 1)
    urls, _ = find(c, r"There are (\d+) urls")
    english_types, _ = find(c, r"There are (\d+) unique kupu pākehā")
    english_tokens, _ = find(c, r"and (\d+) kupu pākeha in total")
    lm = notebook_text(language_model)
    te_count, _ = find(lm, r"word\s+word_count\s*\n0\s+te\s+(\d+)")
    return {
        "characters": characters,
        "sentences": sentences,
        "articles": markers,
        "after_dropping_markers": after_markers,
        "urls": urls,
        "english_word_types": english_types,
        "english_word_tokens": english_tokens,
        "te_count": te_count,
        "english_removal_wall_time": wall_time(c, r"multicore_apply\(te_ara_sents, clean_pākehā\)"),
        "tsne_wall_time": wall_time(lm, r"tsne = TSNE|TSNE\("),
    }


def read_layout(path: Path) -> dict:
    with path.open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    return {
        "path": str(path),
        "words": len(rows),
        "columns": list(rows[0].keys()),
        "top_word": rows[0]["word"],
        "top_count": int(rows[0]["word_count"]),
        "vocabulary": [r["word"] for r in rows],
    }


@click.command()
@click.option("--source", type=click.Path(exists=True, path_type=Path), required=True)
@click.option("--cleaning-notebook", type=click.Path(exists=True, path_type=Path), required=True)
@click.option("--language-model-notebook", type=click.Path(exists=True, path_type=Path), required=True)
@click.option("--metrics", type=click.Path(exists=True, path_type=Path), required=True, help="metrics/te-ara/")
@click.option("--sentences", type=click.Path(exists=True, path_type=Path), required=True, help="Phrase-joined sentences.")
@click.option("--model", "model_dir", type=click.Path(exists=True, path_type=Path), required=True)
@click.option("--layout", "layouts", type=click.Path(exists=True, path_type=Path), multiple=True, required=True)
@click.option("--output", type=click.Path(path_type=Path), required=True)
def main(source, cleaning_notebook, language_model_notebook, metrics, sentences, model_dir, layouts, output):
    text = source.read_text(encoding="utf-8")
    src = {
        "path": str(source),
        "characters": len(text),
        "bytes": source.stat().st_size,
        "articles": sum(line == "### New article" for line in text.split("\n")),
    }

    pipeline = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted(metrics.glob("*.json"))}
    counts = Counter(w for line in sentences.read_text(encoding="utf-8").splitlines() for w in line.split())
    pipeline["te_count"] = counts["te"]

    from gensim.models import Word2Vec

    vocab = set(Word2Vec.load(str(model_dir / "word2vec.model")).wv.index_to_key)
    lays = {}
    for path in layouts:
        lay = read_layout(path)
        published = set(lay.pop("vocabulary"))
        lay["shared_with_pipeline"] = len(published & vocab)
        lays[path.stem] = lay

    numbers = {
        "source": src,
        "notebook": notebook_numbers(cleaning_notebook, language_model_notebook),
        "pipeline": pipeline,
        "layouts": lays,
    }
    sources = [str(source), str(cleaning_notebook), str(language_model_notebook), str(metrics), str(sentences),
               str(model_dir), *map(str, layouts)]
    output.mkdir(parents=True, exist_ok=True)
    (output / "numbers.json").write_text(
        json.dumps({"stage": "pipeline_numbers", "sources": sources, "numbers": numbers}, ensure_ascii=False, indent=1)
        + "\n",
        encoding="utf-8",
    )
    click.echo(json.dumps(numbers["notebook"], ensure_ascii=False))


if __name__ == "__main__":
    main()
