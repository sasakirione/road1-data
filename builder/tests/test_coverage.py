from road_network.coverage import CAPITAL_REGION, BBox, TileRange, covered_tiles
from road_network.geo import LatLon
from road_network.tiles import TileCoord, tile_of


def test_緯度経度の矩形をタイルの範囲にする() -> None:
    nw = TileCoord(z=14, x=14552, y=6451).north_west
    bbox = BBox(south=nw.lat - 0.02, west=nw.lon + 0.001, north=nw.lat - 0.001, east=nw.lon + 0.03)
    r = bbox.tile_range(zoom=14)
    assert r == TileRange(min_x=14552, max_x=14553, min_y=6451, max_y=6452)


def test_範囲は両端を含む() -> None:
    r = TileRange(min_x=10, max_x=12, min_y=20, max_y=21)
    assert r.contains(TileCoord(14, 10, 20)) and r.contains(TileCoord(14, 12, 21))
    assert not r.contains(TileCoord(14, 13, 21))
    assert len(r.tiles(zoom=14)) == 6


def test_重なった範囲のタイルは1回だけ数える() -> None:
    ranges = (TileRange(0, 1, 0, 0), TileRange(1, 2, 0, 0))
    assert covered_tiles(ranges, zoom=14) == {TileCoord(14, x, 0) for x in range(3)}


def test_首都圏の範囲は1都3県の主な場所を含む() -> None:
    places = {
        "東京駅": LatLon(35.681236, 139.767125),
        "奥多摩駅": LatLon(35.8094, 139.0967),
        "横浜駅": LatLon(35.4657, 139.6223),
        "箱根湯本駅": LatLon(35.2326, 139.1063),
        "大宮駅": LatLon(35.9064, 139.6239),
        "秩父駅": LatLon(35.9917, 139.0856),
        "千葉駅": LatLon(35.6130, 140.1135),
        "銚子駅": LatLon(35.7298, 140.8269),
        "館山駅": LatLon(34.9928, 139.8686),
    }
    ranges = tuple(b.tile_range(14) for b in CAPITAL_REGION)
    missing = [name for name, p in places.items() if not any(r.contains(tile_of(p, 14)) for r in ranges)]
    assert missing == []


def test_矩形を広げると周りの点も含む() -> None:
    bbox = BBox(south=35.0, west=139.0, north=35.1, east=139.1)
    outside = LatLon(35.105, 139.05)
    assert not bbox.contains(outside)
    assert bbox.expanded(0.01).contains(outside)
    assert bbox.contains(LatLon(35.0, 139.1))  # 境界は含む
