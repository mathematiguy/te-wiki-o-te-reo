"""Tests for salience (pumotomoto/salience.py)."""

import numpy as np

from pumotomoto.salience import Params, csls, normalise_layout, pagerank, salience


def test_pagerank_favours_the_node_everyone_points_to():
    # Node 0 is everyone's most similar; with out_degree 1 every edge goes to it (0 points to 1).
    sim = np.array([[0, 1, 0.5, 0.5], [1, 0, 0.2, 0.1], [0.9, 0.1, 0, 0.3], [0.9, 0.2, 0.3, 0]], dtype=float)
    pr = pagerank(sim, out_degree=1, damping=0.85, iterations=200, tolerance=1e-12)
    assert pr.argmax() == 0
    assert abs(pr.sum() - 1) < 1e-9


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


def test_salience_ranks_within_each_window_and_leaves_small_windows_at_one():
    rng = np.random.default_rng(1)
    # Two far-apart groups on the map; in each, word 0 / 20 is the vector everyone else is near.
    xy = np.vstack([rng.normal(0, 0.01, size=(20, 2)) - 0.4, rng.normal(0, 0.01, size=(20, 2)) + 0.4, [[0.0, 0.0]]])
    centres = rng.normal(size=(2, 16))
    v = np.vstack([centres[0] + rng.normal(0, 0.3, size=(20, 16)), centres[1] + rng.normal(0, 0.3, size=(20, 16)),
                   rng.normal(size=(1, 16))])
    v[0], v[20] = centres[0], centres[1]
    s = salience(xy, csls(v, 5), Params(zooms=[4.0], out_degree=3, hub_neighbours=5, min_window=5))
    assert s[:20, 0].argmax() == 0
    assert s[20:40, 0].argmax() == 0
    assert s[40, 0] == 1.0  # alone in its window
