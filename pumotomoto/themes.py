"""Derive the map's themes from the word layout, reproducibly.

A theme spec (themes/<layout>.yaml) names each theme and says where its words
come from: "the cluster containing <seed word> in clustering pass <pass>".
Passes are DBSCAN runs over the 2D layout, configured in params.yaml:

- a pass with ``scope: all`` clusters every word;
- a pass with ``scope: unthemed`` clusters the words not yet claimed by
  themes drawn from the passes listed in ``after``;
- a pass with ``within: <pass>`` re-clusters each cluster of that pass
  separately, with tighter settings, to split regions too big for one theme.

Clusters are referred to by a seed word rather than a cluster number, so a
spec stays valid when cluster numbering changes.
"""

from __future__ import annotations

import csv
import math
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from sklearn.cluster import DBSCAN


@dataclass(frozen=True)
class Word:
    word: str
    x: float
    y: float
    count: int
    rank: int


@dataclass
class Layout:
    words: list[Word]
    by_word: dict[str, Word] = field(init=False)
    #: Longer side of the layout's bounding box; extents are fractions of it.
    span: float = field(init=False)

    def __post_init__(self):
        self.by_word = {w.word: w for w in self.words}
        xs = [w.x for w in self.words]
        ys = [w.y for w in self.words]
        self.span = max(max(xs) - min(xs), max(ys) - min(ys)) or 1.0


def read_layout(path: str | Path) -> Layout:
    with open(path, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    words = [
        Word(
            word=r["word"],
            x=float(r["x_coord"]),
            y=float(r["y_coord"]),
            count=int(r["word_count"]),
            rank=int(r.get("rank") or i + 1),
        )
        for i, r in enumerate(rows)
    ]
    return Layout(sorted(words, key=lambda w: w.rank))


# --------------------------------------------------------------------- passes


@dataclass
class Cluster:
    pass_name: str
    #: Stable within a run: "<pass>:<n>" or "<pass>:<parent n>.<n>".
    id: str
    words: list[str]  # most frequent first


def dbscan(layout: Layout, words: list[str], eps: float, min_samples: int) -> list[list[str]]:
    """DBSCAN over the given words' layout positions; returns clusters (noise dropped)."""
    if len(words) < min_samples:
        return []
    ordered = sorted(words, key=lambda w: layout.by_word[w].rank)
    xy = np.array([[layout.by_word[w].x, layout.by_word[w].y] for w in ordered])
    labels = DBSCAN(eps=eps, min_samples=min_samples).fit(xy).labels_
    groups: dict[int, list[str]] = {}
    for w, label in zip(ordered, labels):
        if label >= 0:
            groups.setdefault(int(label), []).append(w)
    return [groups[k] for k in sorted(groups)]


def describe_pass(name: str, cfg: dict) -> str:
    """One-line, human-readable description of a pass, for reports."""
    algo = f"DBSCAN (eps {cfg['eps']}, min_samples {cfg['min_samples']})"
    if "within" in cfg:
        return f"`{name}`: {algo} run separately inside each cluster of pass `{cfg['within']}`"
    if cfg.get("scope") == "unthemed":
        return f"`{name}`: {algo} over words not in themes drawn from {', '.join(f'`{p}`' for p in cfg['after'])}"
    return f"`{name}`: {algo} over all words"


def run_passes(layout: Layout, passes: dict, spec: list[dict]) -> dict[str, list[Cluster]]:
    """Run every pass in order. `spec` is needed for passes scoped to unthemed words."""
    results: dict[str, list[Cluster]] = {}
    for name, cfg in passes.items():
        eps, min_samples = cfg["eps"], cfg["min_samples"]
        if "within" in cfg:
            clusters = []
            for parent in results[cfg["within"]]:
                parent_n = parent.id.split(":", 1)[1]
                for i, ws in enumerate(dbscan(layout, parent.words, eps, min_samples)):
                    clusters.append(Cluster(name, f"{name}:{parent_n}.{i}", ws))
        else:
            if cfg.get("scope", "all") == "all":
                pool = [w.word for w in layout.words]
            elif cfg["scope"] == "unthemed":
                claimed = themed_words(results, cfg["after"], spec)
                pool = [w.word for w in layout.words if w.word not in claimed]
            else:
                raise ValueError(f"pass {name}: unknown scope {cfg['scope']!r}")
            clusters = [
                Cluster(name, f"{name}:{i}", ws) for i, ws in enumerate(dbscan(layout, pool, eps, min_samples))
            ]
        results[name] = clusters
    return results


def find_cluster(results: dict[str, list[Cluster]], pass_name: str, seed: str) -> Cluster:
    if pass_name not in results:
        raise SpecError(f"unknown pass {pass_name!r}")
    for c in results[pass_name]:
        if seed in c.words:
            return c
    raise SpecError(f"seed {seed!r} is not in any cluster of pass {pass_name!r} (it may be noise there)")


def themed_words(results: dict[str, list[Cluster]], passes: list[str], spec: list[dict]) -> set[str]:
    """Words taken by themes whose clusters come from the given passes."""
    out: set[str] = set()
    for theme in spec:
        for src in theme["clusters"]:
            if src["pass"] in passes:
                out.update(find_cluster(results, src["pass"], src["seed"]).words)
    return out


# --------------------------------------------------------------------- themes


class SpecError(ValueError):
    pass


@dataclass
class Theme:
    id: str
    name: str
    english: str
    name_status: str
    notes: str
    sources: list[tuple[Cluster, str]]  # (cluster, seed)
    words: list[str]  # most frequent first


REQUIRED = ("id", "name", "english", "name_status", "clusters")
NAME_STATUSES = ("draft", "reviewed")


def build_themes(layout: Layout, passes: dict, spec: list[dict]) -> tuple[list[Theme], dict[str, list[Cluster]]]:
    ids = set()
    for t in spec:
        missing = [k for k in REQUIRED if k not in t]
        if missing:
            raise SpecError(f"theme {t.get('id', '?')}: missing {', '.join(missing)}")
        if t["id"] in ids:
            raise SpecError(f"duplicate theme id {t['id']!r}")
        if t["name_status"] not in NAME_STATUSES:
            raise SpecError(f"theme {t['id']}: name_status must be one of {NAME_STATUSES}")
        ids.add(t["id"])

    results = run_passes(layout, passes, spec)
    themes = []
    for t in spec:
        sources = []
        words: set[str] = set()
        for src in t["clusters"]:
            c = find_cluster(results, src["pass"], src["seed"])
            sources.append((c, src["seed"]))
            words.update(c.words)
        themes.append(
            Theme(
                id=t["id"],
                name=t["name"],
                english=t["english"],
                name_status=t["name_status"],
                notes=t.get("notes", ""),
                sources=sources,
                words=sorted(words, key=lambda w: layout.by_word[w].rank),
            )
        )
    return themes, results


# --------------------------------------------------------------------- checks


def extent(layout: Layout, words: list[str]) -> float:
    """Size of the words' bounding box as a fraction of the whole layout."""
    xs = [layout.by_word[w].x for w in words]
    ys = [layout.by_word[w].y for w in words]
    return max(max(xs) - min(xs), max(ys) - min(ys)) / layout.span


def centroid_distance(layout: Layout, a: list[str], b: list[str]) -> float:
    def c(ws):
        return (
            sum(layout.by_word[w].x for w in ws) / len(ws),
            sum(layout.by_word[w].y for w in ws) / len(ws),
        )

    return math.dist(c(a), c(b)) / layout.span


def convex_hull(points: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Andrew's monotone chain; counter-clockwise (same as the web app's)."""
    pts = sorted(set(points))
    if len(pts) < 3:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower: list = []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper: list = []
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def in_hull(hull: list[tuple[float, float]], p: tuple[float, float]) -> bool:
    if len(hull) < 3:
        return False
    n = len(hull)
    return all(
        (hull[(i + 1) % n][0] - hull[i][0]) * (p[1] - hull[i][1])
        - (hull[(i + 1) % n][1] - hull[i][1]) * (p[0] - hull[i][0])
        >= 0
        for i in range(n)
    )


def check_themes(layout: Layout, themes: list[Theme], max_extent: float, max_swallowed: int) -> list[str]:
    """Problems that would make the map misleading or messy; empty if all is well."""
    problems = []
    owner: dict[str, str] = {}
    for t in themes:
        for w in t.words:
            if w in owner:
                problems.append(f"{w!r} is in both {owner[w]} and {t.id}")
            owner[w] = t.id
        e = extent(layout, t.words)
        if e > max_extent:
            problems.append(f"{t.id} spans {e:.3f} of the map (max {max_extent})")
    hulls = {t.id: convex_hull([(layout.by_word[w].x, layout.by_word[w].y) for w in t.words]) for t in themes}
    for a in themes:
        for b in themes:
            if a is b:
                continue
            n = sum(in_hull(hulls[a.id], (layout.by_word[w].x, layout.by_word[w].y)) for w in b.words)
            if n > max_swallowed:
                problems.append(f"{a.id}'s outline covers {n} words of {b.id}")
    return problems
