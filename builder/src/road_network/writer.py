"""道路網一式をディレクトリに書き出す。副作用はここだけ。

URL の規則（端末側 RemoteRoadNetworkProvider）：`network/manifest.json`、`network/tiles/{z}/{x}/{y}.json`
書き直すときは `tiles/` を丸ごと入れ替え、マニフェストを最後に書く。`LICENSE` などほかのファイルには触らない。
"""

from __future__ import annotations

import os
import shutil
from pathlib import Path

from road_network.codec import encode_manifest
from road_network.pipeline import NetworkBuild
from road_network.tiles import TileCoord

MANIFEST_NAME = "manifest.json"
TILES_DIR = "tiles"


def tile_path(root: Path, tile: TileCoord) -> Path:
    return root / TILES_DIR / str(tile.z) / str(tile.x) / f"{tile.y}.json"


def read_tile(root: Path, tile: TileCoord) -> bytes | None:
    path = tile_path(root, tile)
    return path.read_bytes() if path.is_file() else None


def write_network(build: NetworkBuild, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    staging = out / f".{TILES_DIR}.staging"
    old = out / f".{TILES_DIR}.old"
    for leftover in (staging, old):
        shutil.rmtree(leftover, ignore_errors=True)

    for tile, data in build.tiles.items():
        path = staging / str(tile.z) / str(tile.x) / f"{tile.y}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    current = out / TILES_DIR
    if current.exists():
        current.rename(old)
    staging.rename(current)
    shutil.rmtree(old, ignore_errors=True)
    _write_atomic(out / MANIFEST_NAME, encode_manifest(build.manifest))


def _write_atomic(path: Path, data: bytes) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)
