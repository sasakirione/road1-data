"""書き出した道路網一式（マニフェストと全タイル）を、端末の読み方で確かめる。

タイルの読み出しは関数で受け取るので、ここ自体は副作用を持たない。
"""

from __future__ import annotations

import json
from collections.abc import Callable, Iterator
from typing import Any

from road_network.codec import FORMAT_VERSION
from road_network.contract import DecodedTile, decode_tile_v1
from road_network.coverage import TileRange, covered_tiles
from road_network.tiles import TileCoord

type ReadTile = Callable[[TileCoord], bytes | None]


def verify_network(manifest: bytes, read_tile: ReadTile) -> list[str]:
    """問題の一覧。空なら端末がすべて読める"""
    parsed = _parse_manifest(manifest)
    if parsed is None:
        return ["manifest.json: 端末が読めない"]
    data_version, zoom, coverage = parsed
    return [p for tile in sorted(covered_tiles(coverage, zoom)) for p in _tile_problems(tile, data_version, read_tile)]


def _tile_problems(tile: TileCoord, data_version: str, read_tile: ReadTile) -> Iterator[str]:
    name = f"{tile.z}/{tile.x}/{tile.y}"
    data = read_tile(tile)
    if data is None:
        yield f"{name}: タイルがない"
        return
    decoded = decode_tile_v1(data)
    if not isinstance(decoded, DecodedTile):
        yield f"{name}: 端末が読めない（{decoded}）"
        return
    if decoded.coordinate != tile:
        c = decoded.coordinate
        yield f"{name}: 中の座標が {c.z}/{c.x}/{c.y}"
    if decoded.data_version != data_version:
        yield f"{name}: データの版が {decoded.data_version}（マニフェストは {data_version}）"


def _parse_manifest(data: bytes) -> tuple[str, int, tuple[TileRange, ...]] | None:
    """端末の RoadNetworkManifest と同じく、formatVersion・dataVersion・zoom・coverage を必須にする"""
    try:
        doc: Any = json.loads(data)
        if doc["formatVersion"] != FORMAT_VERSION or not isinstance(doc["dataVersion"], str):
            return None
        coverage = tuple(TileRange(r["minX"], r["maxX"], r["minY"], r["maxY"]) for r in doc["coverage"])
        return doc["dataVersion"], int(doc["zoom"]), coverage
    except (ValueError, KeyError, TypeError):
        return None
