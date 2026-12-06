"""コマンドライン。

    build-road-network build kanto-latest.osm.pbf --out ../network --region capital
    build-road-network build kanto-latest.osm.pbf --out /tmp/network --bbox 35.65,139.68,35.70,139.75
    build-road-network verify ../network
"""

from __future__ import annotations

import argparse
import sys
import time
from collections.abc import Sequence
from pathlib import Path

from road_network.coverage import CAPITAL_REGION, BBox
from road_network.geo import LatLon
from road_network.graph import build_edges
from road_network.osm_reader import data_version_from_timestamp, read_extract
from road_network.pipeline import build_network
from road_network.tiles import NETWORK_ZOOM
from road_network.verify import verify_network
from road_network.writer import MANIFEST_NAME, read_tile, write_network

REGIONS: dict[str, tuple[BBox, ...]] = {"capital": CAPITAL_REGION}

DEFAULT_MARGIN_DEG = 0.02
"""配る範囲の外も、これだけ広く読む（約2km）。範囲の端の交差点を正しく判定するため"""


def parse_bbox(text: str) -> BBox:
    """`南,西,北,東`（度）"""
    parts = text.split(",")
    if len(parts) != 4:
        raise ValueError(f"矩形は 南,西,北,東 の4つの数で指定する: {text!r}")
    south, west, north, east = (float(p) for p in parts)
    if south >= north or west >= east:
        raise ValueError(f"南 < 北、西 < 東 になっていない: {text!r}")
    return BBox(south=south, west=west, north=north, east=east)


def main(argv: Sequence[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    match args.command:
        case "build":
            return _build(args)
        case "verify":
            return _verify(Path(args.network))
        case _:
            return 2


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="build-road-network", description="OSM から road1 の道路網タイルを作る")
    sub = parser.add_subparsers(dest="command", required=True)

    build = sub.add_parser("build", help="OSM のファイルから道路網一式を書き出す")
    build.add_argument("input", type=Path, help=".osm.pbf / .osm")
    build.add_argument("--out", type=Path, required=True, help="書き出す先（network/ ディレクトリ）")
    area = build.add_mutually_exclusive_group(required=True)
    area.add_argument("--region", choices=sorted(REGIONS), help="配る範囲の名前")
    area.add_argument("--bbox", type=parse_bbox, help="配る範囲の矩形 南,西,北,東")
    build.add_argument("--margin", type=float, default=DEFAULT_MARGIN_DEG, help="範囲の外を読む幅（度）")
    build.add_argument("--data-version", help="データの版。省略するとファイルのヘッダーの日付")

    verify = sub.add_parser("verify", help="書き出した一式を端末の読み方で確かめる")
    verify.add_argument("network", help="network/ ディレクトリ")
    return parser


def _build(args: argparse.Namespace) -> int:
    areas: tuple[BBox, ...] = REGIONS[args.region] if args.region else (args.bbox,)
    reading = tuple(a.expanded(args.margin) for a in areas)

    def keep(p: LatLon) -> bool:
        return any(a.contains(p) for a in reading)

    started = time.monotonic()
    extract = read_extract(args.input, keep=keep)
    _log(f"way {len(extract.ways):,} 本、ノード {len(extract.locations):,} 個を読んだ", started)

    data_version = args.data_version or (extract.timestamp and data_version_from_timestamp(extract.timestamp))
    if not data_version:
        print("データの版がわからない。--data-version で指定する", file=sys.stderr)
        return 1

    edges = build_edges(extract.ways, extract.locations)
    _log(f"辺 {len(edges):,} 本に切った", started)

    coverage = tuple(a.tile_range(NETWORK_ZOOM) for a in areas)
    build = build_network(edges, coverage=coverage, zoom=NETWORK_ZOOM, data_version=data_version)
    write_network(build, args.out)
    size = sum(len(b) for b in build.tiles.values())
    _log(f"タイル {len(build.tiles):,} 枚（{size / 1e6:.1f} MB）を {args.out} に書いた（版 {data_version}）", started)
    return 0


def _verify(root: Path) -> int:
    manifest = root / MANIFEST_NAME
    if not manifest.is_file():
        print(f"{manifest} がない", file=sys.stderr)
        return 1
    problems = verify_network(manifest.read_bytes(), lambda t: read_tile(root, t))
    for p in problems:
        print(p, file=sys.stderr)
    print("問題なし" if not problems else f"問題 {len(problems)} 件")
    return 0 if not problems else 1


def _log(message: str, started: float) -> None:
    print(f"[{time.monotonic() - started:7.1f}s] {message}", file=sys.stderr)


if __name__ == "__main__":
    sys.exit(main())
