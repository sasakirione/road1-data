"""歩ける道の選び方（ADR 0003）。OSM のタグだけを見る純粋関数。

方針は「歩ける道を広く入れる」。ただし車道と別の線として描かれた歩道と横断歩道は入れない。
歩道の上の軌跡は、端末の HMM で近くの車道の中心線に当てる。
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

WALKABLE_HIGHWAYS: frozenset[str] = frozenset({
    "trunk", "trunk_link",
    "primary", "primary_link",
    "secondary", "secondary_link",
    "tertiary", "tertiary_link",
    "unclassified", "residential", "living_street", "service",
    "pedestrian", "footway", "path", "steps", "track", "cycleway", "bridleway",
})
"""歩ける道の highway タグ。motorway・建設中・計画中・ホーム・屋内の通路などは入れない"""

SEPARATE_SIDEWALK_VALUES: frozenset[str] = frozenset({"sidewalk", "crossing"})
"""車道に付随する歩道や横断歩道を表す値（footway=sidewalk など）"""

PATHLIKE_HIGHWAYS: frozenset[str] = frozenset({"footway", "path", "cycleway"})
"""`<highway>=sidewalk` の形で歩道を表すことがある種類"""

FOOT_FORBIDDEN: frozenset[str] = frozenset({"no", "private", "use_sidepath"})
ACCESS_FORBIDDEN: frozenset[str] = frozenset({"no", "private"})
FOOT_ALLOWED: frozenset[str] = frozenset({"yes", "designated", "permissive"})
EXCLUDED_SERVICES: frozenset[str] = frozenset({"parking_aisle", "drive-through"})


@dataclass(frozen=True, slots=True)
class RoadAttributes:
    """辺に載せる道の属性。タイルの `h` と `n` になる"""

    highway: str
    name: str | None


def road_attributes(tags: Mapping[str, str]) -> RoadAttributes | None:
    """歩ける道なら属性を、そうでなければ None を返す"""
    highway = tags.get("highway")
    if highway is None or not _is_walkable(highway, tags):
        return None
    return RoadAttributes(highway=highway, name=tags.get("name"))


def _is_walkable(highway: str, tags: Mapping[str, str]) -> bool:
    return (
        highway in WALKABLE_HIGHWAYS
        and not _is_separate_sidewalk(highway, tags)
        and _is_foot_permitted(tags)
        and tags.get("area") != "yes"
        and tags.get("service") not in EXCLUDED_SERVICES
        and tags.get("motorroad") != "yes"
    )


def _is_separate_sidewalk(highway: str, tags: Mapping[str, str]) -> bool:
    return tags.get("footway") in SEPARATE_SIDEWALK_VALUES or (
        highway in PATHLIKE_HIGHWAYS and tags.get(highway) in SEPARATE_SIDEWALK_VALUES
    )


def _is_foot_permitted(tags: Mapping[str, str]) -> bool:
    foot = tags.get("foot")
    if foot in FOOT_FORBIDDEN:
        return False
    return tags.get("access") not in ACCESS_FORBIDDEN or foot in FOOT_ALLOWED
