"""配っているタイルの範囲（manifest の `coverage`）。端末側 TileRange と同じ意味。"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from road_network.geo import LatLon
from road_network.tiles import TileCoord, tile_of


@dataclass(frozen=True, slots=True)
class TileRange:
    """タイル座標の矩形（両端を含む）"""

    min_x: int
    max_x: int
    min_y: int
    max_y: int

    def contains(self, tile: TileCoord) -> bool:
        return self.min_x <= tile.x <= self.max_x and self.min_y <= tile.y <= self.max_y

    def tiles(self, zoom: int) -> frozenset[TileCoord]:
        return frozenset(
            TileCoord(zoom, x, y)
            for x in range(self.min_x, self.max_x + 1)
            for y in range(self.min_y, self.max_y + 1)
        )


@dataclass(frozen=True, slots=True)
class BBox:
    """緯度経度の矩形（度）"""

    south: float
    west: float
    north: float
    east: float

    def tile_range(self, zoom: int) -> TileRange:
        # タイルの y は北ほど小さい
        nw = tile_of(LatLon(self.north, self.west), zoom)
        se = tile_of(LatLon(self.south, self.east), zoom)
        return TileRange(min_x=nw.x, max_x=se.x, min_y=nw.y, max_y=se.y)

    def expanded(self, degrees: float) -> BBox:
        return BBox(self.south - degrees, self.west - degrees, self.north + degrees, self.east + degrees)

    def contains(self, point: LatLon) -> bool:
        return self.south <= point.lat <= self.north and self.west <= point.lon <= self.east


def covered_tiles(ranges: Iterable[TileRange], zoom: int) -> frozenset[TileCoord]:
    """範囲に含まれるタイル（重なりは1回）"""
    return frozenset().union(*(r.tiles(zoom) for r in ranges))


CAPITAL_REGION: tuple[BBox, ...] = (
    BBox(south=35.48, west=138.94, north=35.90, east=139.93),  # 東京都（島しょ部を除く）
    BBox(south=35.12, west=138.91, north=35.68, east=139.80),  # 神奈川県
    BBox(south=35.75, west=138.71, north=36.29, east=139.91),  # 埼玉県
    BBox(south=34.89, west=139.73, north=36.11, east=140.88),  # 千葉県
)
"""首都圏（1都3県）を覆う矩形。都県の境界より少し広い。伊豆・小笠原の島々はまだ配らない"""
