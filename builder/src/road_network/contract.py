"""端末側 `RoadTileCodec.decode`（road1/Domain/RoadTile.swift）の読み方を写したもの。

ビルダーが書いたタイルが端末で読めるかを確かめるためだけにある。端末側の規則：
- JSON として読めなければ壊れている
- `formatVersion` が 1 でなければ「知らない形式」
- `dataVersion`・`z`・`x`・`y`・`edges` のどれかがなければ壊れている
- 辺は `a`・`b`（整数）、`g`（[緯度, 経度] の列）、`h`（文字列）が必須。`via`・`n` は省略できる
- `g` のうち要素が2つでない組は捨てる。残りが2点未満の辺があれば、タイル全体が壊れている
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from road_network.codec import FORMAT_VERSION
from road_network.tiles import TileCoord


@dataclass(frozen=True, slots=True)
class DecodedEdge:
    a: int
    b: int
    via: int | None
    geometry: tuple[tuple[float, float], ...]
    name: str | None
    highway: str


@dataclass(frozen=True, slots=True)
class DecodedTile:
    coordinate: TileCoord
    data_version: str
    edges: tuple[DecodedEdge, ...]


@dataclass(frozen=True, slots=True)
class Malformed:
    pass


@dataclass(frozen=True, slots=True)
class UnsupportedFormat:
    version: int


type DecodeResult = DecodedTile | Malformed | UnsupportedFormat


class _Invalid(Exception):
    pass


def decode_tile_v1(data: bytes) -> DecodeResult:
    try:
        doc = json.loads(data)
        if not isinstance(doc, dict):
            raise _Invalid
        version = _int(doc.get("formatVersion"))
        if version != FORMAT_VERSION:
            return UnsupportedFormat(version)
        edges = doc.get("edges")
        if not isinstance(edges, list):
            raise _Invalid
        return DecodedTile(
            coordinate=TileCoord(z=_int(doc.get("z")), x=_int(doc.get("x")), y=_int(doc.get("y"))),
            data_version=_str(doc.get("dataVersion")),
            edges=tuple(_edge(e) for e in edges),
        )
    except (ValueError, _Invalid):
        return Malformed()


def _edge(raw: Any) -> DecodedEdge:
    if not isinstance(raw, dict):
        raise _Invalid
    g = raw.get("g")
    if not isinstance(g, list):
        raise _Invalid
    geometry = tuple((_float(p[0]), _float(p[1])) for p in map(_float_list, g) if len(p) == 2)
    if len(geometry) < 2:
        raise _Invalid
    return DecodedEdge(
        a=_int(raw.get("a")),
        b=_int(raw.get("b")),
        via=None if raw.get("via") is None else _int(raw["via"]),
        geometry=geometry,
        name=None if raw.get("n") is None else _str(raw["n"]),
        highway=_str(raw.get("h")),
    )


def _int(value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise _Invalid
    return value


def _float(value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise _Invalid
    return float(value)


def _float_list(value: Any) -> list[float]:
    if not isinstance(value, list):
        raise _Invalid
    return [_float(v) for v in value]


def _str(value: Any) -> str:
    if not isinstance(value, str):
        raise _Invalid
    return value
