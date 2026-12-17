"""Stage build_themes: theme spec + layout -> the web app's themes JSON, and numbers.json
for the review document (reports/themes/te-ara-tsne.tex).

    python3 -m pumotomoto.stages.build_themes --layout ... --spec ... --output ... --numbers ...

Parameters (the clustering passes and the checks) are read from params.yaml,
under stages.build_themes. The stage fails if any theme breaks a check.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import click
import yaml

from pumotomoto.themes import build_themes, check_themes, describe_pass, extent, read_layout


def write_json(themes, path: Path) -> None:
    """One theme per entry, words on one line, so diffs stay readable."""
    entries = [
        '  {"id": %s, "name": %s, "english": %s,\n   "words": %s}'
        % (
            json.dumps(t.id),
            json.dumps(t.name, ensure_ascii=False),
            json.dumps(t.english, ensure_ascii=False),
            json.dumps(t.words, ensure_ascii=False),
        )
        for t in themes
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("[\n" + ",\n".join(entries) + "\n]\n", encoding="utf-8")


def write_numbers(layout, themes, params, spec_path, layout_path, path: Path) -> None:
    """Everything the review document prints (reports/themes/te-ara-tsne.tex reads it through reports/values.py)."""
    numbers = {
        "layout": str(layout_path),
        "spec": str(spec_path),
        "words": len(layout.words),
        "themed_words": sum(len(t.words) for t in themes),
        "themes_count": len(themes),
        "reviewed": sum(t.name_status == "reviewed" for t in themes),
        "passes": [{"name": name, "description": describe_pass(name, cfg), **cfg} for name, cfg in params["passes"].items()],
        "checks": params["checks"],
        "themes": [
            {
                "id": t.id,
                "name": t.name,
                "english": t.english,
                "name_status": t.name_status,
                "notes": t.notes,
                "extent": round(extent(layout, t.words), 4),
                "sources": [
                    {"pass": c.pass_name, "seed": seed, "cluster": c.id, "size": len(c.words)} for c, seed in t.sources
                ],
                "words": t.words,
            }
            for t in themes
        ],
    }
    out = {"stage": "build_themes", "sources": [str(spec_path), str(layout_path), "params.yaml"], "numbers": numbers}
    path.mkdir(parents=True, exist_ok=True)
    (path / "numbers.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


@click.command()
@click.option("--layout", "layout_path", required=True, type=click.Path(exists=True, path_type=Path))
@click.option("--spec", "spec_path", required=True, type=click.Path(exists=True, path_type=Path))
@click.option("--params", "params_path", default="params.yaml", type=click.Path(exists=True, path_type=Path))
@click.option("--output", "output_path", required=True, type=click.Path(path_type=Path))
@click.option("--numbers", "numbers_path", required=True, type=click.Path(path_type=Path),
              help="Folder for numbers.json, which the review document reads.")
def main(layout_path, spec_path, params_path, output_path, numbers_path):
    params = yaml.safe_load(params_path.read_text(encoding="utf-8"))["stages"]["build_themes"]
    spec = yaml.safe_load(spec_path.read_text(encoding="utf-8"))["themes"]
    layout = read_layout(layout_path)

    themes, _ = build_themes(layout, params["passes"], spec)
    problems = check_themes(layout, themes, **params["checks"])
    if problems:
        click.echo("Theme checks failed:", err=True)
        for p in problems:
            click.echo(f"  - {p}", err=True)
        sys.exit(1)

    write_json(themes, output_path)
    write_numbers(layout, themes, params, spec_path, layout_path, numbers_path)
    themed = sum(len(t.words) for t in themes)
    click.echo(f"{len(themes)} themes, {themed} of {len(layout.words)} words -> {output_path}")


if __name__ == "__main__":
    main()
