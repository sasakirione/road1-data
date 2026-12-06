"""pyosmium で OSM のファイルを読む（入出力の端）。手で書いた tests/data/sample.osm を使う"""

from pathlib import Path

from road_network.coverage import BBox
from road_network.graph import build_edges
from road_network.osm_reader import data_version_from_timestamp, read_extract

SAMPLE = Path(__file__).parent / "data" / "sample.osm"


def test_歩ける道の_way_だけを読む() -> None:
    extract = read_extract(SAMPLE)
    assert sorted(w.id for w in extract.ways) == [100, 101, 102, 105, 106, 107]
    named = next(w for w in extract.ways if w.id == 100)
    assert named.attributes.name == "テスト通り" and named.attributes.highway == "primary"


def test_読んだ_way_を交差点で辺に切れる() -> None:
    extract = read_extract(SAMPLE)
    edges = build_edges(extract.ways, extract.locations)
    assert [(e.nodes, e.via) for e in edges] == [
        ((1, 15, 16, 17, 1), 15),
        ((1, 2), None),
        ((2, 3), None),
        ((2, 5), None),
        ((2, 6, 7), None),
        ((3, 4), None),
        ((3, 12, 13, 4), 12),
        ((4, 14), None),
    ]


def test_矩形に1点もかからない_way_は読まない() -> None:
    # 経度 139.772 より東だけ：105（3-12-13-4）と 106（4-14）、100（4 を含む）が残る
    extract = read_extract(SAMPLE, keep=BBox(south=35.0, west=139.772, north=36.0, east=140.0).contains)
    assert sorted(w.id for w in extract.ways) == [100, 105, 106]


def test_ヘッダーに日時がなければ_None() -> None:
    assert read_extract(SAMPLE).timestamp is None


def test_データの版はレプリケーションの日時の日付() -> None:
    assert data_version_from_timestamp("2026-12-01T21:21:02Z") == "2026-12-01"
