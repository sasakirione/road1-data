"""タイルの形式 v1 と `network/manifest.json` の書き出し。純粋関数だけ。

形は端末側の `RoadTileCodec`（road1/Domain/RoadTile.swift）の読み方に合わせる。
ファイルは素の JSON。転送時の gzip は GitHub Pages がかける（端末は `JSONDecoder` でそのまま読む）。
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from dataclasses import dataclass
from typing import NotRequired, TypedDict

from road_network.coverage import TileRange
from road_network.graph import Edge
from road_network.tiles import TileCoord

FORMAT_VERSION = 1
COORD_DECIMALS = 7
"""OSM の座標の精度（約1cm）"""

LICENSE = "ODbL-1.0"
ATTRIBUTION = "© OpenStreetMap contributors"


class EdgeDoc(TypedDict):
    a: int
    b: int
    via: NotRequired[int]
    g: list[list[float]]
    n: NotRequired[str]
    h: str


class TileDoc(TypedDict):
    formatVersion: int
    dataVersion: str
    z: int
    x: int
    y: int
    edges: list[EdgeDoc]


class TileRangeDoc(TypedDict):
    minX: int
    maxX: int
    minY: int
    maxY: int


class ManifestDoc(TypedDict):
    formatVersion: int
    dataVersion: str
    zoom: int
    coverage: list[TileRangeDoc]
    license: str
    attribution: str


@dataclass(frozen=True, slots=True)
class Manifest:
    data_version: str
    zoom: int
    coverage: tuple[TileRange, ...]
    format_version: int = FORMAT_VERSION


def edge_doc(edge: Edge) -> EdgeDoc:
    doc: EdgeDoc = {
        "a": edge.start,
        "b": edge.end,
        "g": [[round(p.lat, COORD_DECIMALS), round(p.lon, COORD_DECIMALS)] for p in edge.geometry],
        "h": edge.attributes.highway,
    }
    if edge.via is not None:
        doc["via"] = edge.via
    if edge.attributes.name is not None:
        doc["n"] = edge.attributes.name
    return doc


def tile_doc(tile: TileCoord, data_version: str, edges: Iterable[Edge]) -> TileDoc:
    ordered = sorted(edges, key=lambda e: (e.start, e.end, -1 if e.via is None else e.via, e.nodes))
    return {
        "formatVersion": FORMAT_VERSION,
        "dataVersion": data_version,
        "z": tile.z,
        "x": tile.x,
        "y": tile.y,
        "edges": [edge_doc(e) for e in ordered],
    }


def manifest_doc(manifest: Manifest) -> ManifestDoc:
    return {
        "formatVersion": manifest.format_version,
        "dataVersion": manifest.data_version,
        "zoom": manifest.zoom,
        "coverage": [
            {"minX": r.min_x, "maxX": r.max_x, "minY": r.min_y, "maxY": r.max_y} for r in manifest.coverage
        ],
        "license": LICENSE,
        "attribution": ATTRIBUTION,
    }


def encode_tile(tile: TileCoord, data_version: str, edges: Iterable[Edge]) -> bytes:
    """タイル1枚を、空白のない UTF-8 の JSON にする"""
    return _compact_json(tile_doc(tile, data_version, edges))


def encode_manifest(manifest: Manifest) -> bytes:
    """マニフェストを、人が読める JSON にする（1つしかないので小ささより読みやすさ）"""
    return (json.dumps(manifest_doc(manifest), ensure_ascii=False, indent=2) + "\n").encode()


def _compact_json(doc: object) -> bytes:
    return json.dumps(doc, ensure_ascii=False, separators=(",", ":")).encode()
