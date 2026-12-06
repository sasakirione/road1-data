import pytest

from road_network.walkable import RoadAttributes, road_attributes


@pytest.mark.parametrize(
    "highway",
    [
        "trunk", "trunk_link", "primary", "primary_link", "secondary", "secondary_link",
        "tertiary", "tertiary_link", "unclassified", "residential", "living_street",
        "service", "pedestrian", "footway", "path", "steps", "track", "cycleway", "bridleway",
    ],
)
def test_歩ける種類の道は入れる(highway: str) -> None:
    assert road_attributes({"highway": highway}) == RoadAttributes(highway=highway, name=None)


@pytest.mark.parametrize(
    "highway",
    ["motorway", "motorway_link", "construction", "proposed", "platform", "raceway", "bus_guideway", "corridor"],
)
def test_歩けない種類の道は入れない(highway: str) -> None:
    assert road_attributes({"highway": highway}) is None


def test_highway_のない_way_は入れない() -> None:
    assert road_attributes({"railway": "rail"}) is None


def test_名前を持つ() -> None:
    assert road_attributes({"highway": "primary", "name": "靖国通り"}) == RoadAttributes("primary", "靖国通り")


@pytest.mark.parametrize("value", ["sidewalk", "crossing"])
def test_車道と別に描かれた歩道と横断歩道は入れない(value: str) -> None:
    assert road_attributes({"highway": "footway", "footway": value}) is None
    assert road_attributes({"highway": "path", "path": value}) is None
    assert road_attributes({"highway": "cycleway", "cycleway": value}) is None


def test_車道の_cycleway_タグは歩道の印ではない() -> None:
    assert road_attributes({"highway": "secondary", "cycleway": "lane"}) is not None


@pytest.mark.parametrize("foot", ["no", "private", "use_sidepath"])
def test_歩行者が通れない道は入れない(foot: str) -> None:
    assert road_attributes({"highway": "residential", "foot": foot}) is None


@pytest.mark.parametrize("access", ["no", "private"])
def test_立ち入れない道は入れない(access: str) -> None:
    assert road_attributes({"highway": "service", "access": access}) is None


@pytest.mark.parametrize("foot", ["yes", "designated", "permissive"])
def test_立ち入れなくても歩行者が通れるなら入れる(foot: str) -> None:
    assert road_attributes({"highway": "service", "access": "private", "foot": foot}) is not None


def test_面として描かれた広場は入れない() -> None:
    assert road_attributes({"highway": "pedestrian", "area": "yes"}) is None


@pytest.mark.parametrize("service", ["parking_aisle", "drive-through"])
def test_駐車場の通路とドライブスルーは入れない(service: str) -> None:
    assert road_attributes({"highway": "service", "service": service}) is None


def test_自動車専用道路は入れない() -> None:
    assert road_attributes({"highway": "trunk", "motorroad": "yes"}) is None
