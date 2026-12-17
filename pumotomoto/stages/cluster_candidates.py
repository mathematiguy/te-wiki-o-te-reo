"""Stage cluster_candidates: list every cluster of every pass, used or not.

    python3 -m pumotomoto.stages.cluster_candidates --layout ... --spec ... --numbers ...

The numbers behind the worksheet for curating themes (reports/themes/te-ara-tsne-candidates.tex): it shows what each clustering pass
finds, which clusters already back a theme, and the largest ones that don't.
To turn a candidate into a theme, add it to the spec with one of its words as
the seed.
"""

from __future__ import annotations

import json
from pathlib import Path

import click
import yaml

from pumotomoto.themes import build_themes, describe_pass, extent, read_layout


@click.command()
@click.option("--layout", "layout_path", required=True, type=click.Path(exists=True, path_type=Path))
@click.option("--spec", "spec_path", required=True, type=click.Path(exists=True, path_type=Path))
@click.option("--params", "params_path", default="params.yaml", type=click.Path(exists=True, path_type=Path))
@click.option("--numbers", "numbers_path", required=True, type=click.Path(path_type=Path),
              help="Folder for numbers.json, which the candidates worksheet reads.")
def main(layout_path, spec_path, params_path, numbers_path):
    params = yaml.safe_load(params_path.read_text(encoding="utf-8"))["stages"]
    passes = params["build_themes"]["passes"]
    opts = params["cluster_candidates"]
    spec = yaml.safe_load(spec_path.read_text(encoding="utf-8"))["themes"]
    layout = read_layout(layout_path)

    themes, results = build_themes(layout, passes, spec)
    used: dict[str, list[str]] = {}
    for t in themes:
        for c, _ in t.sources:
            used.setdefault(c.id, []).append(t.id)

    out_passes = []
    for name, cfg in passes.items():
        clusters = [c for c in results[name] if len(c.words) >= opts["min_size"]]
        clusters.sort(key=lambda c: (c.id not in used, -len(c.words)))
        out_passes.append({
            "name": name,
            "description": describe_pass(name, cfg),
            "clusters_total": len(results[name]),
            "clusters": [
                {
                    "id": c.id,
                    "size": len(c.words),
                    "extent": round(extent(layout, c.words), 4),
                    "used_by": used.get(c.id, []),
                    "top_words": c.words[: opts["top_words"]],
                }
                for c in clusters
            ],
        })
    numbers = {"layout": str(layout_path), "spec": str(spec_path), "min_size": opts["min_size"],
               "top_words": opts["top_words"], "passes": out_passes}
    out = {"stage": "cluster_candidates", "sources": [str(spec_path), str(layout_path), "params.yaml"], "numbers": numbers}
    numbers_path.mkdir(parents=True, exist_ok=True)
    (numbers_path / "numbers.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    click.echo(f"{sum(len(v) for v in results.values())} clusters across {len(results)} passes -> {numbers_path}")


if __name__ == "__main__":
    main()
