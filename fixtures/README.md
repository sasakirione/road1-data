# 道路網タイルの fixture

端末（road1）の `RoadTileCodec`・`RoadNetwork`・`RoadTileStore` のテスト用。
手で書いた小さい OSM データ（`builder/tests/data/sample.osm`）を、本番と同じビルダーに通して作った。
OSM のデータは含まない。

```
network/
  manifest.json                 範囲 x 14552〜14553、y 6451〜6452（4枚）、版 2026-12-01
  tiles/14/14552/6451.json      辺 5 本（西のタイル）
  tiles/14/14553/6451.json      辺 4 本（東のタイル）
  tiles/14/14552/6452.json      辺なし（配っている範囲の中の、道のないタイル）
  tiles/14/14553/6452.json      辺なし
```

## 入っている辺

経度 139.76806640625 が、西と東のタイルの境界。

| a | b | via | h | n | タイル | 見どころ |
|---|---|---|---|---|---|---|
| 1 | 1 | 15 | path | | 西 | 交差点 1 から出て戻る輪。2番目のノードIDが小さくなる向き |
| 1 | 2 | | primary | テスト通り | 西 | |
| 2 | 3 | | primary | テスト通り | 西・東 | タイルの境界をまたぐので両方に入る。端末で1本に重複を除く |
| 2 | 5 | | residential | | 西 | |
| 2 | 7 | | residential | | 西 | 2 本の way（101・102）を、交差点でない切れ目 6 でつないだ辺。形は 3 点 |
| 3 | 4 | | primary | テスト通り | 東 | 3 と 4 を結ぶ辺がほかにもあるが、中間ノードがないので via なし |
| 3 | 4 | 12 | footway | | 東 | 同じ両端の辺。最初の中間ノード 12 で区別する |
| 4 | 14 | | service | | 東 | 行き止まり |

`sample.osm` にあって、タイルに入れていないもの：車道と別に描かれた歩道（`footway=sidewalk`）、motorway、`access=private` の道、highway のない way。

2 枚のタイルを `RoadNetwork(tiles:)` で合わせると、重複を除いて辺は 8 本になる。

## 作り直し方

```bash
.venv/bin/build-road-network build builder/tests/data/sample.osm --out fixtures/network --bbox 35.66,139.75,35.69,139.78 --data-version 2026-12-01
```

`builder/tests/test_fixtures.py` が、この fixture と今のビルダーの出力が一致していることを確かめる。
