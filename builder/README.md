# 道路網ビルダー（road_network）

OSM（Geofabrik の地域抽出データ）から、road1 の**道路網**タイル（形式 v1）を作る。
決めごとは road1 リポジトリの ADR 0003〜0005 にある。タイルの形は端末側の
`road1/Domain/RoadTile.swift`（`RoadTileCodec`）の読み方に合わせている。

## 流れ

```
.osm.pbf ──read_extract──> 歩ける道の way ──build_edges──> 辺 ──build_network──> タイル一式 ──write_network──> network/
            (osm_reader)    (walkable)                     (graph)                 (pipeline, codec)            (writer)
```

| モジュール | 中身 | 副作用 |
|---|---|---|
| `walkable` | 歩ける道の選び方（タグだけを見る） | なし |
| `graph` | 交差点で辺に切る。向きと `via` を端末の `EdgeKey` の規則に合わせる | なし |
| `tiles` | z14 のタイル座標と、折れ線が通るタイル | なし |
| `coverage` | 配っている範囲（首都圏1都3県の矩形） | なし |
| `codec` | 形式 v1 とマニフェストの JSON | なし |
| `pipeline` | 辺をタイルに振り分ける。境界をまたぐ辺は両方に入れる | なし |
| `contract` / `verify` | 端末の読み方を写した検査 | なし |
| `osm_reader` | pyosmium で読む | ファイル読み込み |
| `writer` / `cli` | 書き出しとコマンド | ファイル書き込み |

## 歩ける道（ADR 0003「歩ける道を広く入れる」）

- `highway` が trunk・primary・secondary・tertiary（と各 `_link`）、unclassified、residential、
  living_street、service、pedestrian、footway、path、steps、track、cycleway、bridleway
- 入れない：車道と別に描かれた歩道と横断歩道（`footway=sidewalk|crossing` など）、`foot=no|private|use_sidepath`、
  `access=no|private`（`foot=yes|designated|permissive` があれば入れる）、`area=yes`、
  `service=parking_aisle|drive-through`、`motorroad=yes`

## 辺（CONTEXT.md「辺」）

- 交差点（または行き止まり）＝ つながっている区間の数が 2 でないノード。way の切れ目では切らない
- 向き：小さいノードIDの端から。輪の辺は 2 番目のノードIDが小さくなる向き（端末の等分の順番がこれで決まる）
- `via`：同じ両端の辺がほかにもあるときと輪の辺に、最初の中間ノードIDを入れる
- way をつないだ辺の `h`・`n` は、いちばん長い部分のもの

## タイル

- `network/manifest.json`、`network/tiles/{z}/{x}/{y}.json`。z は 14
- ファイルは素の JSON（空白なし、UTF-8）。転送時の gzip は GitHub Pages がかける
- 配る範囲のタイルは、辺がなくても空で書く（端末が 404 を取りに行き続けないように）
- 範囲の外も `--margin`（既定 0.02°）だけ広く読み、範囲の端の交差点を正しく判定する

## 使い方

```bash
python3 -m venv .venv
.venv/bin/pip install -e "builder[dev]"

# テスト
(cd builder && ../.venv/bin/pytest -q && ../.venv/bin/mypy)

# 小さい範囲で試す（出力はリポジトリの外に）
.venv/bin/build-road-network build data/kanto-latest.osm.pbf --out /tmp/network --bbox 35.65,139.68,35.70,139.75
.venv/bin/build-road-network verify /tmp/network

# 首都圏全体
.venv/bin/build-road-network build data/kanto-latest.osm.pbf --out network --region capital
```

`--data-version` を省くと、.osm.pbf のヘッダーのレプリケーション日時の日付（例 `2026-12-01`）を版にする。

## 公開（GitHub Actions）

`.github/workflows/pages.yml` が、道路パックと道路網をまとめて Pages にデプロイする。
タイルは git にコミットしない（約 500MB を毎月差し替えると履歴が膨らむ）。

- 毎月3日と、手で動かして「作り直す」を選んだとき：関東の抽出データを落としてタイルを作り直す
- main への push：前に作ったタイルを Actions のキャッシュから戻して使う。消えていたら作り直す
- テストか `verify` が落ちたらデプロイしない

前提として、リポジトリの Settings → Pages → Source を「GitHub Actions」にしておく。
