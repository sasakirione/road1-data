"""書き出した道路網一式を、端末の読み方で確かめる"""

from road_network.codec import Manifest, encode_manifest, encode_tile
from road_network.coverage import TileRange
from road_network.tiles import TileCoord
from road_network.verify import verify_network

MANIFEST = Manifest(data_version="2026-12-01", zoom=14, coverage=(TileRange(1, 2, 3, 3),))
GOOD = {t: encode_tile(t, "2026-12-01", []) for t in (TileCoord(14, 1, 3), TileCoord(14, 2, 3))}


def test_範囲のタイルが全部そろって読めれば問題なし() -> None:
    assert verify_network(encode_manifest(MANIFEST), GOOD.get) == []


def test_範囲のタイルが欠けていたら報告する() -> None:
    tiles = {TileCoord(14, 1, 3): GOOD[TileCoord(14, 1, 3)]}
    assert verify_network(encode_manifest(MANIFEST), tiles.get) == ["14/2/3: タイルがない"]


def test_端末が読めないタイルを報告する() -> None:
    tiles = {**GOOD, TileCoord(14, 2, 3): b"{}"}
    assert verify_network(encode_manifest(MANIFEST), tiles.get) == ["14/2/3: 端末が読めない（Malformed()）"]


def test_データの版や座標が食い違うタイルを報告する() -> None:
    tiles = {**GOOD, TileCoord(14, 2, 3): encode_tile(TileCoord(14, 9, 9), "2026-11-01", [])}
    assert verify_network(encode_manifest(MANIFEST), tiles.get) == [
        "14/2/3: 中の座標が 14/9/9",
        "14/2/3: データの版が 2026-11-01（マニフェストは 2026-12-01）",
    ]


def test_マニフェストが端末の形でなければ報告する() -> None:
    assert verify_network(b'{"formatVersion":1}', GOOD.get) == ["manifest.json: 端末が読めない"]
