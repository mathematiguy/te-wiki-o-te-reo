"""Tests for the theme pipeline (pumotomoto/themes.py)."""

import pytest
import yaml

from pumotomoto.themes import (
    Layout,
    SpecError,
    Word,
    build_themes,
    check_themes,
    convex_hull,
    in_hull,
    read_layout,
)

PASSES = {"base": {"scope": "all", "eps": 1.5, "min_samples": 3}}


def toy_layout():
    """Two tight groups of three words, far apart, plus one stray word."""
    pts = {"a1": (0, 0), "a2": (1, 0), "a3": (0, 1), "b1": (50, 50), "b2": (51, 50), "b3": (50, 51), "x": (25, 0)}
    return Layout([Word(w, x, y, count=10, rank=i + 1) for i, (w, (x, y)) in enumerate(pts.items())])


def theme(id, seed, pass_="base", **kw):
    return {"id": id, "name": id, "english": id, "name_status": "draft", "clusters": [{"pass": pass_, "seed": seed}], **kw}


def test_seed_picks_the_cluster_that_contains_it():
    themes, _ = build_themes(toy_layout(), PASSES, [theme("a", "a2"), theme("b", "b3")])
    assert [t.words for t in themes] == [["a1", "a2", "a3"], ["b1", "b2", "b3"]]


def test_noise_seed_is_an_error():
    with pytest.raises(SpecError, match="not in any cluster"):
        build_themes(toy_layout(), PASSES, [theme("x", "x")])


def test_spec_validation():
    with pytest.raises(SpecError, match="duplicate"):
        build_themes(toy_layout(), PASSES, [theme("a", "a1"), theme("a", "b1")])
    with pytest.raises(SpecError, match="name_status"):
        build_themes(toy_layout(), PASSES, [theme("a", "a1", name_status="maybe")])


def test_unthemed_pass_only_sees_leftover_words():
    passes = {**PASSES, "rest": {"scope": "unthemed", "after": ["base"], "eps": 1.5, "min_samples": 3}}
    themes, results = build_themes(toy_layout(), passes, [theme("a", "a1"), theme("b", "b1", pass_="rest")])
    assert [c.words for c in results["rest"]] == [["b1", "b2", "b3"]]
    assert themes[1].words == ["b1", "b2", "b3"]


def test_within_pass_splits_each_parent_cluster():
    passes = {"wide": {"scope": "all", "eps": 80, "min_samples": 3}, "split": {"within": "wide", "eps": 1.5, "min_samples": 3}}
    _, results = build_themes(toy_layout(), passes, [])
    assert len(results["wide"]) == 1
    assert sorted(c.words for c in results["split"]) == [["a1", "a2", "a3"], ["b1", "b2", "b3"]]


def test_checks_catch_shared_words_and_sprawl():
    lay = toy_layout()
    spec = [theme("a", "a1"), {**theme("ab", "b1"), "clusters": [{"pass": "base", "seed": "a1"}, {"pass": "base", "seed": "b1"}]}]
    themes, _ = build_themes(lay, PASSES, spec)
    problems = check_themes(lay, themes, max_extent=0.5, max_swallowed=2)
    assert any("in both" in p for p in problems)
    assert any("spans" in p for p in problems)


def test_hull():
    hull = convex_hull([(0, 0), (2, 0), (2, 2), (0, 2), (1, 1)])
    assert len(hull) == 4
    assert in_hull(hull, (1, 1)) and not in_hull(hull, (3, 1))


def test_shipped_spec_builds_and_passes_checks():
    params = yaml.safe_load(open("params.yaml", encoding="utf-8"))["stages"]["build_themes"]
    spec = yaml.safe_load(open(params["spec"], encoding="utf-8"))["themes"]
    layout = read_layout(params["layout"])
    themes, _ = build_themes(layout, params["passes"], spec)
    assert check_themes(layout, themes, **params["checks"]) == []
