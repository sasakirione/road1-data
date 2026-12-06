"""辺をタイルに振り分け、配るファイル一式（マニフェストと全タイル）にする。純粋関数だけ。"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from road_network.codec import Manifest, encode_tile
from road_network.coverage import TileRange, covered_tiles
from road_network.graph import Edge
from road_network.tiles import TileCoord, tiles_crossed


@dataclass(frozen=True, slots=True)
class NetworkBuild:
    """書き出す前の道路網。tiles はタイル → 形式 v1 のバイト列"""

    manifest: Manifest
    tiles: Mapping[TileCoord, bytes]


def assign_to_tiles(edges: Iterable[Edge], zoom: int) -> dict[TileCoord, tuple[Edge, ...]]:
    """辺を、形が通るすべてのタイルに入れる。辺のIDはタイルによらないので、端末で重複を除ける"""
    buckets: defaultdict[TileCoord, list[Edge]] = defaultdict(list)
    for edge in edges:
        for tile in tiles_crossed(edge.geometry, zoom):
            buckets[tile].append(edge)
    return {tile: tuple(es) for tile, es in buckets.items()}


def build_network(
    edges: Iterable[Edge], *, coverage: tuple[TileRange, ...], zoom: int, data_version: str
) -> NetworkBuild:
    """配る範囲のタイルを全部作る。辺のないタイルも空で作る（端末が 404 を取りに行き続けないように）"""
    by_tile = assign_to_tiles(edges, zoom)
    return NetworkBuild(
        manifest=Manifest(data_version=data_version, zoom=zoom, coverage=coverage),
        tiles={
            tile: encode_tile(tile, data_version, by_tile.get(tile, ()))
            for tile in sorted(covered_tiles(coverage, zoom))
        },
    )
