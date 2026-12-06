"""コマンドライン（入出力の端）。sample.osm から一式を書き出して確かめる"""

import json
from pathlib import Path

import pytest

from road_network.cli import main, parse_bbox
from road_network.coverage import BBox

SAMPLE = Path(__file__).parent / "data" / "sample.osm"
# タイル (14552..14553, 6451..6452) を覆う矩形
SAMPLE_BBOX = "35.66,139.75,35.69,139.78"


def test_矩形の指定を読む() -> None:
    assert parse_bbox("35.6,139.7,35.7,139.8") == BBox(south=35.6, west=139.7, north=35.7, east=139.8)


@pytest.mark.parametrize("bad", ["35.6,139.7,35.7", "a,b,c,d", "35.7,139.7,35.6,139.8"])
def test_おかしな矩形の指定は受け付けない(bad: str) -> None:
    with pytest.raises(ValueError):
        parse_bbox(bad)


def test_矩形を指定して一式を書き出し_確かめられる(tmp_path: Path) -> None:
    out = tmp_path / "network"
    assert main(["build", str(SAMPLE), "--out", str(out), "--bbox", SAMPLE_BBOX, "--data-version", "2026-12-01"]) == 0

    manifest = json.loads((out / "manifest.json").read_text())
    assert manifest["dataVersion"] == "2026-12-01"
    assert manifest["coverage"] == [{"minX": 14552, "maxX": 14553, "minY": 6451, "maxY": 6452}]
    tiles = sorted(p.relative_to(out).as_posix() for p in (out / "tiles").rglob("*.json"))
    assert tiles == [
        "tiles/14/14552/6451.json", "tiles/14/14552/6452.json",
        "tiles/14/14553/6451.json", "tiles/14/14553/6452.json",
    ]
    west = json.loads((out / "tiles/14/14552/6451.json").read_text())
    east = json.loads((out / "tiles/14/14553/6451.json").read_text())
    assert [(e["a"], e["b"]) for e in west["edges"]] == [(1, 1), (1, 2), (2, 3), (2, 5), (2, 7)]
    assert [(e["a"], e["b"]) for e in east["edges"]] == [(2, 3), (3, 4), (3, 4), (4, 14)]

    assert main(["verify", str(out)]) == 0


def test_書き直すと前の範囲のタイルは残らない(tmp_path: Path) -> None:
    out = tmp_path / "network"
    stale = out / "tiles" / "14" / "1" / "1.json"
    stale.parent.mkdir(parents=True)
    stale.write_text("{}")
    assert main(["build", str(SAMPLE), "--out", str(out), "--bbox", SAMPLE_BBOX, "--data-version", "d"]) == 0
    assert not stale.exists()


def test_データの版がわからなければ書き出さない(tmp_path: Path) -> None:
    out = tmp_path / "network"
    assert main(["build", str(SAMPLE), "--out", str(out), "--bbox", SAMPLE_BBOX]) != 0
    assert not out.exists()


def test_壊れた一式は確かめると失敗する(tmp_path: Path) -> None:
    out = tmp_path / "network"
    main(["build", str(SAMPLE), "--out", str(out), "--bbox", SAMPLE_BBOX, "--data-version", "d"])
    (out / "tiles/14/14553/6452.json").unlink()
    assert main(["verify", str(out)]) != 0
