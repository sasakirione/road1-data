"""緯度経度と、球面の上の距離。値型と純粋関数だけ。"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from itertools import pairwise

EARTH_RADIUS_M = 6_371_008.8


@dataclass(frozen=True, slots=True)
class LatLon:
    """WGS84 の点（度）"""

    lat: float
    lon: float


def distance_m(a: LatLon, b: LatLon) -> float:
    """2点の間の大円距離（haversine、m）"""
    phi1, phi2 = math.radians(a.lat), math.radians(b.lat)
    dphi = phi2 - phi1
    dlambda = math.radians(b.lon - a.lon)
    h = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(min(1.0, math.sqrt(h)))


def polyline_length_m(points: Sequence[LatLon]) -> float:
    """折れ線の長さ（m）"""
    return sum(distance_m(a, b) for a, b in pairwise(points))
