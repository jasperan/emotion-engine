"""Place the locations of a scenario on a flat map.

Scenarios only say which places are next to each other. This finds positions whose
distances match the number of steps between places, and keeps the arrangement with the
fewest crossing paths. Deterministic: the same places always give the same map.
"""
from __future__ import annotations

import math
from collections import deque
from itertools import combinations, permutations

Point = tuple[float, float]


def place_positions(nearby: dict[str, list[str]]) -> dict[str, Point]:
    """Name -> (x, y), both within 0..1."""
    names = list(nearby)
    if len(names) < 2:
        return {n: (0.5, 0.5) for n in names}
    links = {frozenset((a, b)) for a in names for b in nearby[a] if b in nearby and a != b}
    hops = {a: _hops(a, links) for a in names}

    best: tuple[int, float, dict[str, Point]] | None = None
    for start in range(min(len(names), 12)):
        order = names[start:] + names[:start]
        if start % 2:
            order = order[::2] + order[1::2]
        points = {
            n: (math.cos(2 * math.pi * i / len(order)), math.sin(2 * math.pi * i / len(order)))
            for i, n in enumerate(order)
        }
        points = _relax(points, hops, len(names))
        score = (_crossings(points, links), round(_strain(points, hops, len(names)), 6))
        if best is None or score < best[:2]:
            best = (*score, points)
    assert best is not None
    return _fit(_landscape(best[2]))


def _hops(start: str, links: set[frozenset[str]]) -> dict[str, int]:
    seen, queue = {start: 0}, deque([start])
    while queue:
        here = queue.popleft()
        for link in sorted(links, key=sorted):
            if here in link:
                (other,) = link - {here}
                if other not in seen:
                    seen[other] = seen[here] + 1
                    queue.append(other)
    return seen


def _relax(points: dict[str, Point], hops: dict[str, dict[str, int]], far: int) -> dict[str, Point]:
    """Stress majorization: move each place to where all the others want it."""
    points = dict(points)
    for _ in range(200):
        for a in points:
            sx = sy = total = 0.0
            for b in points:
                if a == b:
                    continue
                want = hops[a].get(b, far)
                weight = want ** -2
                dx, dy = points[a][0] - points[b][0], points[a][1] - points[b][1]
                reach = want / (math.hypot(dx, dy) or 1e-9)
                sx += weight * (points[b][0] + dx * reach)
                sy += weight * (points[b][1] + dy * reach)
                total += weight
            points[a] = (sx / total, sy / total)
    return points


def _strain(points: dict[str, Point], hops: dict[str, dict[str, int]], far: int) -> float:
    return sum(
        ((math.dist(points[a], points[b]) - hops[a].get(b, far)) / hops[a].get(b, far)) ** 2
        for a, b in combinations(points, 2)
    )


def _crossings(points: dict[str, Point], links: set[frozenset[str]]) -> int:
    def side(p: Point, q: Point, r: Point) -> bool:
        return (q[0] - p[0]) * (r[1] - p[1]) > (q[1] - p[1]) * (r[0] - p[0])

    count = 0
    for one, two in combinations(sorted(links, key=sorted), 2):
        if one & two:
            continue
        (a, b), (c, d) = ([points[n] for n in sorted(link)] for link in (one, two))
        count += side(a, b, c) != side(a, b, d) and side(c, d, a) != side(c, d, b)
    return count


def _landscape(points: dict[str, Point]) -> dict[str, Point]:
    """Turn the map so its longest side runs left to right."""
    a, b = max(permutations(points, 2), key=lambda pair: (math.dist(points[pair[0]], points[pair[1]]), pair))
    angle = -math.atan2(points[b][1] - points[a][1], points[b][0] - points[a][0])
    cos, sin = math.cos(angle), math.sin(angle)
    return {n: (x * cos - y * sin, x * sin + y * cos) for n, (x, y) in points.items()}


def _fit(points: dict[str, Point]) -> dict[str, Point]:
    xs, ys = [p[0] for p in points.values()], [p[1] for p in points.values()]

    def unit(value: float, low: float, high: float) -> float:
        return round((value - low) / (high - low), 4) if high - low > 1e-6 else 0.5

    return {n: (unit(x, min(xs), max(xs)), unit(y, min(ys), max(ys))) for n, (x, y) in points.items()}
