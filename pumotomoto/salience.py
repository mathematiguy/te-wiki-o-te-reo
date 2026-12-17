"""Salience: which words best represent the part of the map around them, for choosing labels.

For a view of the map at zoom z (1 = the whole map), a word's *window* is the words within
radius 0.5 / z of it in the layout (whose longer side spans 1): roughly what is on screen when
the map is centred on it. Inside each window we build a directed graph from the word vectors:
every word points to its k most similar words in the window. Its PageRank in that graph,
times the window's size (so 1 is average), is its salience at that zoom: a word scores highly
when many of the words around it count it among their closest.

Similarity is CSLS (cross-domain similarity local scaling) rather than plain cosine:
csls(x, y) = 2 cos(x, y) - r(x) - r(y), where r(x) is x's mean cosine to its nearest neighbours
over the whole vocabulary. This penalises "hubs", words close to everything, which plain cosine
would rank first everywhere.

Because each word is ranked within its own window, every part of the map has its own winners:
the scores spread labels across the map rather than concentrating them on its densest cluster.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class Params:
    zooms: list[float]
    out_degree: int = 10  # k: edges from each word to its most similar words in the window
    hub_neighbours: int = 10  # neighbours used for CSLS's r(x)
    damping: float = 0.85
    min_window: int = 12  # smaller windows give every word salience 1
    iterations: int = 100
    tolerance: float = 1e-9


def normalise_layout(xy: np.ndarray) -> np.ndarray:
    """Centre the layout and scale it so its longer side spans 1, as the web app does (data.ts)."""
    lo, hi = xy.min(axis=0), xy.max(axis=0)
    span = float((hi - lo).max()) or 1.0
    return (xy - (lo + hi) / 2) / span


def csls(vectors: np.ndarray, hub_neighbours: int) -> np.ndarray:
    """CSLS similarity between every pair of rows of `vectors`."""
    x = vectors / np.linalg.norm(vectors, axis=1, keepdims=True)
    cos = x @ x.T
    np.fill_diagonal(cos, -np.inf)
    k = min(hub_neighbours, len(x) - 1)
    r = np.sort(cos, axis=1)[:, -k:].mean(axis=1) if k > 0 else np.zeros(len(x))
    np.fill_diagonal(cos, 1.0)
    return 2 * cos - r[:, None] - r[None, :]


def pagerank(sim: np.ndarray, out_degree: int, damping: float, iterations: int, tolerance: float) -> np.ndarray:
    """PageRank of the graph where each node points (equally) to its `out_degree` most similar others."""
    n = len(sim)
    k = min(out_degree, n - 1)
    s = sim.copy()
    np.fill_diagonal(s, -np.inf)
    targets = np.argpartition(-s, k - 1, axis=1)[:, :k]  # each row's k most similar
    rank = np.full(n, 1.0 / n)
    for _ in range(iterations):
        incoming = np.zeros(n)
        np.add.at(incoming, targets.ravel(), np.repeat(rank / k, k))
        new = (1 - damping) / n + damping * incoming
        done = np.abs(new - rank).sum() < tolerance
        rank = new
        if done:
            break
    return rank


def salience(xy: np.ndarray, sim: np.ndarray, params: Params) -> np.ndarray:
    """Salience of every word at every zoom: an array of shape (words, zooms)."""
    n = len(xy)
    out = np.ones((n, len(params.zooms)))
    d2 = ((xy[:, None, :] - xy[None, :, :]) ** 2).sum(axis=2)
    for zi, z in enumerate(params.zooms):
        radius2 = (0.5 / z) ** 2
        for i in range(n):
            window = np.flatnonzero(d2[i] <= radius2)
            if len(window) < params.min_window:
                continue
            pr = pagerank(sim[np.ix_(window, window)], params.out_degree, params.damping,
                          params.iterations, params.tolerance)
            out[i, zi] = pr[np.searchsorted(window, i)] * len(window)
    return out


def window_ranking(xy, sim, centre: int, zoom: float, params: Params) -> tuple[np.ndarray, np.ndarray]:
    """The words in `centre`'s window at `zoom` (indices) and their PageRank there, for reports."""
    d2 = ((xy - xy[centre]) ** 2).sum(axis=1)
    window = np.flatnonzero(d2 <= (0.5 / zoom) ** 2)
    pr = pagerank(sim[np.ix_(window, window)], params.out_degree, params.damping, params.iterations,
                  params.tolerance)
    return window, pr * len(window)
