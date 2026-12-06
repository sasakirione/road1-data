"""歩ける道の way を、交差点で辺に切る（ADR 0003・CONTEXT.md の「辺」）。純粋関数だけ。

- 道路網を「ノードとノードを結ぶ区間（arc）」のグラフとみなす。重なった way の同じ区間は1つと数える
- 交差点（または行き止まり）＝ つながっている区間の数が 2 でないノード
- 辺 ＝ 交差点から次の交差点までの区間の列。way の切れ目は見ない
- 向き：小さいノードIDの端から始める。輪の辺は、2番目のノードIDが小さくなる向き
- via：同じ2つの交差点を結ぶ辺がほかにもあるときと、輪の辺のときに、最初の中間ノードIDを入れる
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from itertools import groupby, pairwise
from typing import NewType

from road_network.geo import LatLon, distance_m
from road_network.walkable import RoadAttributes

NodeId = NewType("NodeId", int)

type ArcKey = tuple[NodeId, NodeId]
"""向きのない区間。小さいノードIDが先"""

type Path = tuple[NodeId, ...]


@dataclass(frozen=True, slots=True)
class Way:
    """歩ける道として選んだ OSM の way"""

    id: int
    nodes: tuple[NodeId, ...]
    attributes: RoadAttributes


@dataclass(frozen=True, slots=True)
class Edge:
    """道路網の辺。nodes[0] から nodes[-1] へ向かう"""

    nodes: Path
    geometry: tuple[LatLon, ...]
    attributes: RoadAttributes
    via: NodeId | None = None

    @property
    def start(self) -> NodeId:
        return self.nodes[0]

    @property
    def end(self) -> NodeId:
        return self.nodes[-1]

    @property
    def is_loop(self) -> bool:
        return self.start == self.end


def build_edges(ways: Iterable[Way], locations: Mapping[NodeId, LatLon]) -> tuple[Edge, ...]:
    """way の集まりを、交差点で切った辺の列にする。結果は (start, end, via) の順に並ぶ"""
    arcs = arcs_of(ways, locations)
    paths = tuple(canonical_path(p) for p in trace_paths(adjacency_of(arcs)))
    edges = (
        Edge(nodes=p, geometry=tuple(locations[n] for n in p), attributes=dominant_attributes(p, arcs, locations))
        for p in paths
    )
    return tuple(sorted(assign_via(edges), key=_edge_order))


def arcs_of(ways: Iterable[Way], locations: Mapping[NodeId, LatLon]) -> dict[ArcKey, RoadAttributes]:
    """区間 → 属性。同じ区間を複数の way が持つときは、way ID の小さいほうの属性にする。
    位置のないノードにかかる区間と、同じノードが続く区間は捨てる"""
    arcs: dict[ArcKey, RoadAttributes] = {}
    for way in sorted(ways, key=lambda w: w.id):
        for u, v in pairwise(way.nodes):
            if u != v and u in locations and v in locations:
                arcs.setdefault(arc_key(u, v), way.attributes)
    return arcs


def arc_key(u: NodeId, v: NodeId) -> ArcKey:
    return (u, v) if u < v else (v, u)


def adjacency_of(arcs: Iterable[ArcKey]) -> dict[NodeId, tuple[NodeId, ...]]:
    """ノード → 隣のノード（昇順）"""
    neighbors: defaultdict[NodeId, list[NodeId]] = defaultdict(list)
    for u, v in arcs:
        neighbors[u].append(v)
        neighbors[v].append(u)
    return {n: tuple(sorted(ns)) for n, ns in neighbors.items()}


def trace_paths(adjacency: Mapping[NodeId, Sequence[NodeId]]) -> Iterator[Path]:
    """すべての区間をちょうど1回ずつ通るように、交差点から交差点までたどる。
    交差点を1つも含まない輪は、最後にいちばん小さいノードから1周する"""
    visited: set[ArcKey] = set()

    def is_junction(n: NodeId) -> bool:
        return len(adjacency[n]) != 2

    def walk(start: NodeId, first: NodeId) -> Path:
        path = [start, first]
        prev, cur = start, first
        while not is_junction(cur) and cur != start:
            prev, cur = cur, next(n for n in adjacency[cur] if n != prev)
            path.append(cur)
        visited.update(arc_key(a, b) for a, b in pairwise(path))
        return tuple(path)

    nodes = sorted(adjacency)
    for start in (n for n in nodes if is_junction(n)):
        for first in adjacency[start]:
            if arc_key(start, first) not in visited:
                yield walk(start, first)
    for start in nodes:  # 残りは交差点のない輪だけ。昇順に見るので、輪のいちばん小さいノードから始まる
        if arc_key(start, adjacency[start][0]) not in visited:
            yield walk(start, adjacency[start][0])


def canonical_path(path: Path) -> Path:
    """辺の向きを決める。小さいノードIDの端から。輪は2番目のノードIDが小さくなる向き"""
    if path[0] != path[-1]:
        return path if path[0] < path[-1] else path[::-1]
    return path if path[1] < path[-2] else path[::-1]


def dominant_attributes(
    path: Path, arcs: Mapping[ArcKey, RoadAttributes], locations: Mapping[NodeId, LatLon]
) -> RoadAttributes:
    """way をつないだ辺の属性：いちばん長い部分の属性。同じ長さなら種類と名前の辞書順"""
    lengths: defaultdict[RoadAttributes, float] = defaultdict(float)
    for u, v in pairwise(path):
        lengths[arcs[arc_key(u, v)]] += distance_m(locations[u], locations[v])
    return min(lengths, key=lambda a: (-lengths[a], a.highway, a.name or ""))


def assign_via(edges: Iterable[Edge]) -> Iterator[Edge]:
    """同じ両端を持つ辺がほかにもあるときと、輪の辺に、最初の中間ノードIDを入れる"""
    for _, group in groupby(sorted(edges, key=_ends), key=_ends):
        siblings = tuple(group)
        needs_via = len(siblings) > 1 or siblings[0].is_loop
        for edge in siblings:
            yield _with_via(edge) if needs_via else edge


def _with_via(edge: Edge) -> Edge:
    via = edge.nodes[1] if len(edge.nodes) > 2 else None
    return Edge(nodes=edge.nodes, geometry=edge.geometry, attributes=edge.attributes, via=via)


def _ends(edge: Edge) -> tuple[NodeId, NodeId]:
    return edge.start, edge.end


def _edge_order(edge: Edge) -> tuple[int, int, int, Path]:
    return edge.start, edge.end, -1 if edge.via is None else edge.via, edge.nodes
