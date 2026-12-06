"""Web メルカトルのタイル（slippy map）。端末側 TileCoordinate と同じ計算をする。"""

from __future__ import annotations

import math
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from itertools import pairwise

from road_network.geo import LatLon

NETWORK_ZOOM = 14
"""道路網を配るズームレベル。首都圏で約2km四方"""


@dataclass(frozen=True, slots=True, order=True)
class TileCoord:
    z: int
    x: int
    y: int

    @property
    def north_west(self) -> LatLon:
        """タイルの北西の角"""
        n = float(1 << self.z)
        return LatLon(
            lat=math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * self.y / n)))),
            lon=self.x / n * 360 - 180,
        )


def fractional_tile(point: LatLon, zoom: int) -> tuple[float, float]:
    """点のタイル座標（小数）。整数部がタイル、小数部がタイルの中の位置"""
    n = float(1 << zoom)
    lat = math.radians(point.lat)
    return (point.lon + 180) / 360 * n, (1 - math.asinh(math.tan(lat)) / math.pi) / 2 * n


def tile_of(point: LatLon, zoom: int = NETWORK_ZOOM) -> TileCoord:
    """点を含むタイル"""
    fx, fy = fractional_tile(point, zoom)
    return TileCoord(z=zoom, x=math.floor(fx), y=math.floor(fy))


type Cell = tuple[int, int]
type Point2 = tuple[float, float]


def cells_crossed(start: Point2, end: Point2) -> frozenset[Cell]:
    """線分が通る格子のセル（Amanatides & Woo の格子の走査）。

    セルの角をちょうど通るときは、角を挟んだ両側のセルには入れない。
    """
    return frozenset(_walk_cells(start, end))


def _walk_cells(start: Point2, end: Point2) -> Iterator[Cell]:
    (x0, y0), (x1, y1) = start, end
    cx, cy = math.floor(x0), math.floor(y0)
    last = (math.floor(x1), math.floor(y1))
    dx, dy = x1 - x0, y1 - y0
    step_x, step_y = (1 if dx > 0 else -1), (1 if dy > 0 else -1)
    # 次の縦／横の境界に着くまでの媒介変数 t と、セル1つ分進むのに要る t
    t_max_x = ((cx + (step_x > 0)) - x0) / dx if dx != 0 else math.inf
    t_max_y = ((cy + (step_y > 0)) - y0) / dy if dy != 0 else math.inf
    t_delta_x = abs(1 / dx) if dx != 0 else math.inf
    t_delta_y = abs(1 / dy) if dy != 0 else math.inf
    yield cx, cy
    # セルの数は高々 |Δx| + |Δy| + 1。浮動小数の誤差で止まらなくならないよう上限を置く
    for _ in range(abs(last[0] - cx) + abs(last[1] - cy)):
        if (cx, cy) == last:
            return
        if t_max_x < t_max_y:
            cx, t_max_x = cx + step_x, t_max_x + t_delta_x
        elif t_max_y < t_max_x:
            cy, t_max_y = cy + step_y, t_max_y + t_delta_y
        else:  # 角をちょうど通る
            cx, cy = cx + step_x, cy + step_y
            t_max_x, t_max_y = t_max_x + t_delta_x, t_max_y + t_delta_y
        yield cx, cy


def tiles_crossed(points: Sequence[LatLon], zoom: int = NETWORK_ZOOM) -> frozenset[TileCoord]:
    """折れ線が通るタイル。辺はこのすべてのタイルに入れる"""
    fractional = [fractional_tile(p, zoom) for p in points]
    cells = (
        frozenset((math.floor(x), math.floor(y)) for x, y in fractional)
        if len(fractional) < 2
        else frozenset().union(*(cells_crossed(a, b) for a, b in pairwise(fractional)))
    )
    return frozenset(TileCoord(z=zoom, x=x, y=y) for x, y in cells)
