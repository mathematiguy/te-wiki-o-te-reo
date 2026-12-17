"""Tests for salience (pumotomoto/salience.py)."""

import numpy as np

from pumotomoto.salience import (
    Params,
    csls,
    frequency_factor,
    local_centrality,
    mutual_neighbours,
    normalise_layout,
    pagerank,
    salience,
)


def test_mutual_neighbours_drops_one_way_links():
    # 0 and 1 are each other's closest; 2's closest is 0, but 0's is 1: no link for 2.
    sim = np.array([[0, 0.9, 0.5], [0.9, 0, 0.1], [0.5, 0.1, 0]])
    a = mutual_neighbours(sim, 1)
    assert a.tolist() == [[False, True, False], [True, False, False], [False, False, False]]


def test_pagerank_sums_to_one_and_ranks_linked_words_above_isolated_ones():
    # 0, 1, 2 are mutually close; 3 is closest to them but none of them to it.
    sim = np.array([[0, 0.9, 0.9, 0.1], [0.9, 0, 0.9, 0.1], [0.9, 0.9, 0, 0.1], [0.2, 0.2, 0.2, 0]])
    pr = pagerank(sim, out_degree=2, damping=0.85, iterations=200, tolerance=1e-12)
    assert abs(pr.sum() - 1) < 1e-9
    assert pr[:3].min() > pr[3]


def test_csls_formula():
    v = np.array([[1.0, 0.0], [0.6, 0.8], [0.0, 1.0]])
    s = csls(v, hub_neighbours=1)
    # r(x): cosine to the nearest other vector: 0.6, 0.8, 0.8
    assert np.isclose(s[0, 1], 2 * 0.6 - 0.6 - 0.8)
    assert np.isclose(s[0, 2], 2 * 0.0 - 0.6 - 0.8)


def test_csls_penalises_hubs():
    # 200 vectors sharing a component, plus that component itself: a hub, near everything.
    rng = np.random.default_rng(0)
    c = rng.normal(size=16)
    vectors = np.vstack([c * 0.6 + rng.normal(size=(200, 16)), c])
    x = vectors / np.linalg.norm(vectors, axis=1, keepdims=True)
    cos = x @ x.T
    np.fill_diagonal(cos, -np.inf)
    s = csls(vectors, hub_neighbours=10)
    np.fill_diagonal(s, -np.inf)
    in_top10 = lambda m: int((np.argsort(-m, axis=1)[:, :10] == 200).sum())  # noqa: E731
    assert in_top10(s) < in_top10(cos) / 2


def test_normalise_layout_spans_one():
    xy = normalise_layout(np.array([[0.0, 0.0], [10.0, 4.0], [5.0, 2.0]]))
    assert np.allclose(xy.max(axis=0) - xy.min(axis=0), [1.0, 0.4])
    assert np.allclose((xy.max(axis=0) + xy.min(axis=0)) / 2, 0)


def two_groups():
    """Two far-apart groups of 20 words on the map, each with its own direction in vector space,
    and one word alone between them."""
    rng = np.random.default_rng(1)
    xy = np.vstack([rng.normal(0, 0.01, size=(20, 2)) - 0.4, rng.normal(0, 0.01, size=(20, 2)) + 0.4, [[0.0, 0.0]]])
    centres = rng.normal(size=(2, 16))
    v = np.vstack([centres[0] + rng.normal(0, 0.5, size=(20, 16)), centres[1] + rng.normal(0, 0.5, size=(20, 16)),
                   rng.normal(size=(1, 16))])
    return xy, v


def test_small_windows_have_average_local_centrality():
    xy, v = two_groups()
    local = local_centrality(xy, csls(v, 5), Params(zooms=[4.0, 10000.0], out_degree=3, hub_neighbours=5, min_window=5))
    assert local[40].tolist() == [1.0, 1.0]  # alone in its window at both zooms
    assert np.allclose(local[:, 1], 1.0)  # at zoom 10,000 every window is tiny
    assert abs(local[:20, 0].mean() - 1) < 1e-9  # a group's window is the group: average 1


def test_score_is_local_over_global_times_frequency():
    xy, v = two_groups()
    counts = np.arange(1, 42, dtype=float) * 10
    params = Params(zooms=[4.0], out_degree=3, hub_neighbours=5, min_window=5, frequency_weight=2.0)
    scores, parts = salience(xy, csls(v, 5), counts, params)
    assert np.allclose(scores[:, 0], parts["local"][:, 0] / parts["global"] * parts["frequency"])
    off, _ = salience(xy, csls(v, 5), counts, Params(**{**params.__dict__, "global_weight": 0.0}))
    assert np.allclose(off[:, 0], parts["local"][:, 0] * parts["frequency"])
    assert np.allclose(parts["frequency"], frequency_factor(counts, 2.0))
    assert abs(parts["global"].mean() - 1) < 1e-9


def test_frequency_factor():
    f = frequency_factor(np.array([np.e, np.e**3]), 1.0)
    assert np.allclose(f, [0.5, 1.5])
