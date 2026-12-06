from road_network.geo import LatLon
from road_network.tiles import TileCoord, cells_crossed, tile_of, tiles_crossed


def test_東京駅はz14の14552_6451() -> None:
    # 端末側 RoadTileTests.tokyoStation と同じ値
    assert tile_of(LatLon(35.681236, 139.767125), zoom=14) == TileCoord(z=14, x=14552, y=6451)


def test_タイルの北西の角の緯度経度() -> None:
    # 端末側 RoadTileTests.northWestCorner と同じ値
    corner = TileCoord(z=14, x=14552, y=6451).north_west
    assert abs(corner.lat - 35.6929946320988) < 1e-9
    assert abs(corner.lon - 139.74609375) < 1e-9


def test_北西の角はそのタイル自身に入る() -> None:
    tile = TileCoord(z=14, x=14552, y=6451)
    assert tile_of(tile.north_west, zoom=14) == tile


# --- 折れ線が通るタイル ---

def test_1つのセルの中だけを通る線は_そのセルだけ() -> None:
    assert cells_crossed((0.2, 0.2), (0.8, 0.7)) == {(0, 0)}


def test_縦の境界をまたぐ線は_両側のセル() -> None:
    assert cells_crossed((0.5, 0.5), (1.5, 0.5)) == {(0, 0), (1, 0)}


def test_長い線は_頂点のない途中のセルも通る() -> None:
    assert cells_crossed((0.5, 0.2), (2.5, 0.9)) == {(0, 0), (1, 0), (2, 0)}


def test_斜めの線は_通った順にセルをたどる() -> None:
    # x=1 を y=0.8 で越え、そのあと y=1 を x≒1.27 で越える
    assert cells_crossed((0.2, 0.2), (1.8, 1.4)) == {(0, 0), (1, 0), (1, 1)}


def test_逆向きの線も同じセル() -> None:
    assert cells_crossed((1.8, 1.4), (0.2, 0.2)) == {(0, 0), (1, 0), (1, 1)}


def test_折れ線が通るタイル_境界をまたぐと2枚() -> None:
    west = TileCoord(z=14, x=14552, y=6451)
    east = TileCoord(z=14, x=14553, y=6451)
    boundary = east.north_west
    line = (
        LatLon(boundary.lat - 0.003, boundary.lon - 0.002),
        LatLon(boundary.lat - 0.003, boundary.lon + 0.002),
    )
    assert tiles_crossed(line, zoom=14) == {west, east}


def test_点が1つでも_その点のタイル() -> None:
    tile = TileCoord(z=14, x=14552, y=6451)
    p = LatLon(tile.north_west.lat - 0.001, tile.north_west.lon + 0.001)
    assert tiles_crossed((p,), zoom=14) == {tile}
