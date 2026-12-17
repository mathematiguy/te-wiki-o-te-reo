"""Salience: which words best represent the part of the map around them, for choosing labels.

For a view of the map at zoom z (1 = the whole map), a word's *window* is the words within
radius 0.5 / z of it in the layout (whose longer side spans 1): roughly what is on screen when
the map is centred on it. A word's score at that zoom is the product of three parts:

1. Local centrality. Inside the window, link two words when each is among the other's k most
   similar words in the window (mutual nearest neighbours), and take the word's PageRank in
   that graph, times the window's size (so 1 is average). Requiring the link both ways cuts off
   "hubs": words, often rare ones, that are close to everything but whose own nearest words are
   elsewhere.
2. Divided by global centrality ** global_weight: the word's PageRank in the same kind of graph
   over the whole vocabulary (also scaled so 1 is average), so a word central everywhere gets no
   bonus anywhere. With mutual links there turn out to be no such words (global centrality is
   at most about 1.4), and dividing inflates words whose neighbours are spread over the map
   (global centrality near 0.3), so params.yaml sets global_weight to 0: off.
3. Times frequency: (log count / mean log count) ** frequency_weight, so a topical word that is
   also reasonably common beats both a rare word and a grammar word.

Similarity is CSLS (cross-domain similarity local scaling) rather than plain cosine:
csls(x, y) = 2 cos(x, y) - r(x) - r(y), where r(x) is x's mean cosine to its nearest neighbours
over the whole vocabulary, which also penalises hubs.

Because each word is ranked within its own window, every part of the map has its own winners:
the scores spread labels across the map rather than concentrating them on its densest cluster.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class Params:
    zooms: list[float]
    out_degree: int = 10  # k: each word's most similar words in the window (links are mutual)
    hub_neighbours: int = 10  # neighbours used for CSLS's r(x)
    damping: float = 0.85
    min_window: int = 12  # smaller windows give every word local centrality 1
    frequency_weight: float = 1.0
    global_weight: float = 1.0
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


def mutual_neighbours(sim: np.ndarray, k: int) -> np.ndarray:
    """Boolean adjacency: i and j linked when each is among the other's k most similar."""
    n = len(sim)
    k = min(k, n - 1)
    s = sim.copy()
    np.fill_diagonal(s, -np.inf)
    top = np.argpartition(-s, k - 1, axis=1)[:, :k]
    a = np.zeros((n, n), dtype=bool)
    a[np.repeat(np.arange(n), k), top.ravel()] = True
    return a & a.T


def pagerank(sim: np.ndarray, out_degree: int, damping: float, iterations: int, tolerance: float) -> np.ndarray:
    """PageRank over the mutual-nearest-neighbour graph of `sim` (sums to 1). A word with no
    links spreads its rank evenly, as in standard PageRank."""
    n = len(sim)
    adj = mutual_neighbours(sim, out_degree).astype(float)
    degree = adj.sum(axis=1)
    linked = degree > 0
    walk = np.zeros_like(adj)
    walk[linked] = adj[linked] / degree[linked, None]
    rank = np.full(n, 1.0 / n)
    for _ in range(iterations):
        dangling = rank[~linked].sum()
        new = (1 - damping) / n + damping * (rank @ walk + dangling / n)
        done = np.abs(new - rank).sum() < tolerance
        rank = new
        if done:
            break
    return rank


def global_centrality(sim: np.ndarray, params: Params) -> np.ndarray:
    """Each word's PageRank over the whole vocabulary, times its size (1 is average)."""
    return pagerank(sim, params.out_degree, params.damping, params.iterations, params.tolerance) * len(sim)


def frequency_factor(counts: np.ndarray, weight: float) -> np.ndarray:
    """(log count / mean log count) ** weight."""
    logs = np.log(counts)
    return (logs / logs.mean()) ** weight


def local_centrality(xy: np.ndarray, sim: np.ndarray, params: Params) -> np.ndarray:
    """Each word's PageRank in its own window, times the window's size: shape (words, zooms)."""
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


def salience(xy, sim, counts, params: Params) -> tuple[np.ndarray, dict]:
    """Scores of shape (words, zooms), and the parts they are made of (for reports)."""
    local = local_centrality(xy, sim, params)
    glob = global_centrality(sim, params)
    freq = frequency_factor(counts, params.frequency_weight)
    scores = local / glob[:, None] ** params.global_weight * freq[:, None]
    return scores, {"local": local, "global": glob, "frequency": freq}
