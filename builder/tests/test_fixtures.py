"""端末側のテスト用の fixture（リポジトリの fixtures/network）が、今のビルダーの出力と一致しているか"""

from pathlib import Path

from road_network.cli import main

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "fixtures" / "network"
SAMPLE = Path(__file__).parent / "data" / "sample.osm"
# fixtures/README.md に書いたコマンドと同じ引数
ARGS = ["--bbox", "35.66,139.75,35.69,139.78", "--data-version", "2026-12-01"]


def files(root: Path) -> dict[str, bytes]:
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(root.rglob("*.json"))}


def test_fixture_は今のビルダーで作り直したものと同じ(tmp_path: Path) -> None:
    assert main(["build", str(SAMPLE), "--out", str(tmp_path), *ARGS]) == 0
    assert files(FIXTURES) == files(tmp_path)
