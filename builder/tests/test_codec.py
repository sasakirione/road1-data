"""形式 v1 の書き出し。端末側 RoadTileCodec / RoadNetworkManifest の読み方に合わせる"""

import json

from road_network.codec import Manifest, encode_manifest, encode_tile
from road_network.coverage import TileRange
from road_network.geo import LatLon
from road_network.graph import Edge, NodeId
from road_network.tiles import TileCoord
from road_network.walkable import RoadAttributes

TILE = TileCoord(z=14, x=14552, y=6451)


def edge(a: int, b: int, *, via: int | None = None, name: str | None = None, highway: str = "residential") -> Edge:
    mids = () if via is None else (NodeId(via),)
    nodes = (NodeId(a), *mids, NodeId(b))
    geometry = tuple(LatLon(35.68 + i * 0.0005, 139.75 + i * 0.0005) for i in range(len(nodes)))
    return Edge(nodes=nodes, geometry=geometry, attributes=RoadAttributes(highway, name), via=None if via is None else NodeId(via))


def test_タイルは_formatVersion_dataVersion_座標_辺の配列を持つ() -> None:
    doc = json.loads(encode_tile(TILE, "2026-12-01", [edge(10, 20, name="靖国通り", highway="primary")]))
    assert doc == {
        "formatVersion": 1,
        "dataVersion": "2026-12-01",
        "z": 14, "x": 14552, "y": 6451,
        "edges": [{"a": 10, "b": 20, "g": [[35.68, 139.75], [35.6805, 139.7505]], "n": "靖国通り", "h": "primary"}],
    }


def test_via_と名前がない辺は_そのキーを書かない() -> None:
    doc = json.loads(encode_tile(TILE, "d", [edge(1, 2)]))
    assert set(doc["edges"][0]) == {"a", "b", "g", "h"}


def test_via_がある辺は書く() -> None:
    doc = json.loads(encode_tile(TILE, "d", [edge(1, 2, via=31)]))
    assert doc["edges"][0]["via"] == 31
    assert len(doc["edges"][0]["g"]) == 3


def test_座標は小数7桁に丸める() -> None:
    e = Edge(
        nodes=(NodeId(1), NodeId(2)),
        geometry=(LatLon(35.123456789, 139.987654321), LatLon(35.0, 139.0)),
        attributes=RoadAttributes("path", None),
    )
    doc = json.loads(encode_tile(TILE, "d", [e]))
    assert doc["edges"][0]["g"][0] == [35.1234568, 139.9876543]


def test_日本語はエスケープせず_空白なしで書く() -> None:
    raw = encode_tile(TILE, "d", [edge(1, 2, name="靖国通り")])
    assert "靖国通り".encode() in raw
    assert b" " not in raw and b"\n" not in raw


def test_辺は_a_b_via_の順に並べる() -> None:
    doc = json.loads(encode_tile(TILE, "d", [edge(5, 6), edge(1, 9, via=4), edge(1, 9, via=3), edge(1, 2)]))
    assert [(e["a"], e["b"], e.get("via")) for e in doc["edges"]] == [(1, 2, None), (1, 9, 3), (1, 9, 4), (5, 6, None)]


def test_辺のないタイルも書ける() -> None:
    assert json.loads(encode_tile(TILE, "d", []))["edges"] == []


def test_マニフェストは端末の_RoadNetworkManifest_の形() -> None:
    manifest = Manifest(data_version="2026-12-01", zoom=14, coverage=(TileRange(10, 12, 20, 21),))
    doc = json.loads(encode_manifest(manifest))
    assert doc["formatVersion"] == 1
    assert doc["dataVersion"] == "2026-12-01"
    assert doc["zoom"] == 14
    assert doc["coverage"] == [{"minX": 10, "maxX": 12, "minY": 20, "maxY": 21}]
    # 端末は知らないキーを読み飛ばす。出典とライセンスはここにも書いておく
    assert doc["license"] == "ODbL-1.0"
    assert doc["attribution"] == "© OpenStreetMap contributors"
