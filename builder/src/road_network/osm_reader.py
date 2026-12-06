"""pyosmium で OSM のファイル（.osm.pbf / .osm）を読む。入出力はここに閉じ込める。

読むのは `highway` を持つ way のうち、歩ける道だけ。ノードの位置は pyosmium に解決させる。
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import osmium

from road_network.geo import LatLon
from road_network.graph import NodeId, Way
from road_network.walkable import road_attributes

HEADER_TIMESTAMP_KEYS = ("osmosis_replication_timestamp", "timestamp")
"""Geofabrik の .osm.pbf はレプリケーションの日時をヘッダーに持っている"""


@dataclass(frozen=True, slots=True)
class OsmExtract:
    ways: tuple[Way, ...]
    locations: dict[NodeId, LatLon]
    """読んだ way が使うノードの位置"""
    timestamp: str | None
    """データの日時（ISO 8601）。ヘッダーになければ None"""


def read_extract(path: Path, *, keep: Callable[[LatLon], bool] = lambda _: True) -> OsmExtract:
    """歩ける道の way を読む。`keep` を満たす点を1つも持たない way は捨てる"""
    processor = osmium.FileProcessor(str(path)).with_locations().with_filter(osmium.filter.KeyFilter("highway"))
    ways: list[Way] = []
    locations: dict[NodeId, LatLon] = {}
    for obj in processor:
        if not isinstance(obj, osmium.osm.Way):
            continue
        attributes = road_attributes({tag.k: tag.v for tag in obj.tags})
        if attributes is None:
            continue
        located = {NodeId(n.ref): LatLon(n.lat, n.lon) for n in obj.nodes if n.location.valid()}
        if not any(keep(p) for p in located.values()):
            continue
        ways.append(Way(id=obj.id, nodes=tuple(NodeId(n.ref) for n in obj.nodes), attributes=attributes))
        locations.update(located)
    return OsmExtract(ways=tuple(ways), locations=locations, timestamp=_header_timestamp(processor))


def _header_timestamp(processor: osmium.FileProcessor) -> str | None:
    header = processor.header
    return next((v for v in (header.get(k) for k in HEADER_TIMESTAMP_KEYS) if v), None)


def data_version_from_timestamp(timestamp: str) -> str:
    """データの版：データの日時の日付（UTC、YYYY-MM-DD）"""
    return timestamp[:10]
