"""端末側 RoadTileCodec.decode の読み方を Python で写したもの。書き出したタイルの検査に使う。
ケースは road1Tests/RoadTileTests.swift の RoadTileCodecTests と同じ"""

import json

from road_network.codec import encode_tile
from road_network.contract import DecodedEdge, DecodedTile, Malformed, UnsupportedFormat, decode_tile_v1
from road_network.geo import LatLon
from road_network.graph import Edge, NodeId
from road_network.tiles import TileCoord
from road_network.walkable import RoadAttributes

SWIFT_SAMPLE = """
{"formatVersion":1,"dataVersion":"2026-12-01","z":14,"x":14552,"y":6451,
 "edges":[
   {"a":20,"b":10,"g":[[35.68,139.75],[35.681,139.75]],"n":"靖国通り","h":"primary"},
   {"a":10,"b":20,"via":31,"g":[[35.68,139.75],[35.6805,139.7505],[35.681,139.75]],"h":"footway"}
 ]}
"""


def test_端末のテストと同じ_v1_のタイルを読める() -> None:
    tile = decode_tile_v1(SWIFT_SAMPLE.encode())
    assert isinstance(tile, DecodedTile)
    assert tile.coordinate == TileCoord(14, 14552, 6451)
    assert tile.data_version == "2026-12-01"
    assert tile.edges[0] == DecodedEdge(a=20, b=10, via=None, geometry=((35.68, 139.75), (35.681, 139.75)), name="靖国通り", highway="primary")
    assert tile.edges[1].via == 31 and tile.edges[1].name is None and len(tile.edges[1].geometry) == 3


def test_知らない形式のバージョンは読まない() -> None:
    v2 = SWIFT_SAMPLE.replace('"formatVersion":1', '"formatVersion":2')
    assert decode_tile_v1(v2.encode()) == UnsupportedFormat(2)


def test_点が2つ未満の辺があるタイルは壊れているとみなす() -> None:
    bad = '{"formatVersion":1,"dataVersion":"d","z":14,"x":1,"y":2,"edges":[{"a":1,"b":2,"g":[[35.0,139.0]],"h":"path"}]}'
    assert decode_tile_v1(bad.encode()) == Malformed()
    assert decode_tile_v1(b"not json") == Malformed()


def test_必須のキーが欠けていたら壊れている() -> None:
    doc = json.loads(SWIFT_SAMPLE)
    for key in ("dataVersion", "z", "x", "y", "edges"):
        broken = {k: v for k, v in doc.items() if k != key}
        assert decode_tile_v1(json.dumps(broken).encode()) == Malformed(), key
    no_highway = {**doc, "edges": [{k: v for k, v in doc["edges"][0].items() if k != "h"}]}
    assert decode_tile_v1(json.dumps(no_highway).encode()) == Malformed()


def test_ビルダーが書いたタイルは端末の読み方で読める() -> None:
    edge = Edge(
        nodes=(NodeId(3), NodeId(7), NodeId(9)),
        geometry=(LatLon(35.68, 139.75), LatLon(35.6805, 139.7505), LatLon(35.681, 139.75)),
        attributes=RoadAttributes("primary", "靖国通り"),
        via=NodeId(7),
    )
    tile = decode_tile_v1(encode_tile(TileCoord(14, 1, 2), "2026-12-01", [edge]))
    assert tile == DecodedTile(
        coordinate=TileCoord(14, 1, 2),
        data_version="2026-12-01",
        edges=(DecodedEdge(3, 9, 7, ((35.68, 139.75), (35.6805, 139.7505), (35.681, 139.75)), "靖国通り", "primary"),),
    )
