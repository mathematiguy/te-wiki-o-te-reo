"""Stage build_translations: translations/te-ara-tsne.yaml + layout -> the web app's translations
JSON, and numbers.json for the reports.

    python3 -m pumotomoto.stages.build_translations --layout ... --spec ... --output ... --numbers ...

The stage fails unless the file has exactly one valid entry for every word on the map.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import click
import yaml

from pumotomoto.themes import read_layout
from pumotomoto.translations import SpecError, read_translations, to_json


def write_json(status, translations, path: Path) -> None:
    """One word per line, in the map's order, so diffs stay readable."""
    lines = [
        "  %s: %s" % (json.dumps(t.word, ensure_ascii=False), json.dumps(to_json(t), ensure_ascii=False))
        for t in translations
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        '{"status": %s, "words": {\n' % json.dumps(status) + ",\n".join(lines) + "\n}}\n", encoding="utf-8"
    )


def write_numbers(status, translations, spec_path, layout_path, path: Path) -> None:
    proper = [t for t in translations if t.proper]
    numbers = {
        "status": status,
        "words": len(translations),
        "translated": sum(1 for t in translations if not t.proper and t.english),
        "proper": len(proper),
        "proper_described": sum(1 for t in proper if t.about),
        "check": sum(t.check for t in translations),
        "untranslated": sum(1 for t in translations if not t.proper and not t.english),
    }
    out = {"stage": "build_translations", "sources": [str(spec_path), str(layout_path)], "numbers": numbers}
    path.mkdir(parents=True, exist_ok=True)
    (path / "numbers.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


@click.command()
@click.option("--layout", "layout_path", required=True, type=click.Path(exists=True, path_type=Path))
@click.option("--spec", "spec_path", required=True, type=click.Path(exists=True, path_type=Path))
@click.option("--output", "output_path", required=True, type=click.Path(path_type=Path))
@click.option("--numbers", "numbers_path", required=True, type=click.Path(path_type=Path),
              help="Folder for numbers.json, which the reports read.")
def main(layout_path, spec_path, output_path, numbers_path):
    layout = read_layout(layout_path)
    spec = yaml.safe_load(spec_path.read_text(encoding="utf-8"))
    try:
        status, translations = read_translations(spec, [w.word for w in layout.words])
    except SpecError as e:
        click.echo(f"Translations check failed: {e}", err=True)
        sys.exit(1)
    write_json(status, translations, output_path)
    write_numbers(status, translations, spec_path, layout_path, numbers_path)
    click.echo(f"{len(translations)} words ({status}) -> {output_path}")


if __name__ == "__main__":
    main()
