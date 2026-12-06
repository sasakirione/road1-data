"""辺をタイルに振り分け、配る範囲のファイル一式にする"""

import json

from road_network.coverage import TileRange
from road_network.geo import LatLon
from road_network.graph import Edge, NodeId
from road_network.pipeline import assign_to_tiles, build_network
from road_network.tiles import TileCoord
from road_network.walkable import RoadAttributes

WEST = TileCoord(14, 14552, 6451)
EAST = TileCoord(14, 14553, 6451)
CORNER = EAST.north_west  # WEST と EAST の境界の上の点


def edge(a: int, b: int, *points: LatLon) -> Edge:
    return Edge(nodes=(NodeId(a), NodeId(b)), geometry=points, attributes=RoadAttributes("residential", None))


INSIDE_WEST = edge(1, 2, LatLon(CORNER.lat - 0.003, CORNER.lon - 0.004), LatLon(CORNER.lat - 0.004, CORNER.lon - 0.002))
ACROSS = edge(3, 4, LatLon(CORNER.lat - 0.003, CORNER.lon - 0.002), LatLon(CORNER.lat - 0.003, CORNER.lon + 0.002))


def test_境界をまたぐ辺は両方のタイルに入れる() -> None:
    tiles = assign_to_tiles([INSIDE_WEST, ACROSS], zoom=14)
    assert tiles == {WEST: (INSIDE_WEST, ACROSS), EAST: (ACROSS,)}


def test_配る範囲のタイルだけを書き_辺のないタイルも空で書く() -> None:
    coverage = (TileRange(min_x=14552, max_x=14552, min_y=6451, max_y=6452),)
    build = build_network([INSIDE_WEST, ACROSS], coverage=coverage, zoom=14, data_version="2026-12-01")
    assert set(build.tiles) == {WEST, TileCoord(14, 14552, 6452)}
    assert [e["a"] for e in json.loads(build.tiles[WEST])["edges"]] == [1, 3]
    assert json.loads(build.tiles[TileCoord(14, 14552, 6452)])["edges"] == []


def test_マニフェストに範囲とデータの版を書く() -> None:
    coverage = (TileRange(1, 2, 3, 4),)
    build = build_network([], coverage=coverage, zoom=14, data_version="2026-12-01")
    assert build.manifest.coverage == coverage
    assert build.manifest.data_version == "2026-12-01"
    assert build.manifest.zoom == 14
