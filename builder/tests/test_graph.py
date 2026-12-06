"""交差点で辺に切る（ADR 0003・CONTEXT.md の「辺」）"""

from road_network.geo import LatLon
from road_network.graph import Edge, NodeId, Way, build_edges
from road_network.walkable import RoadAttributes

RES = RoadAttributes("residential", None)


def way(way_id: int, *nodes: int, attributes: RoadAttributes = RES) -> Way:
    return Way(id=way_id, nodes=tuple(NodeId(n) for n in nodes), attributes=attributes)


def grid(*nodes: int) -> dict[NodeId, LatLon]:
    """ノードID n を (35 + n/1000, 139 + n/1000) に置く。距離はIDの差にほぼ比例する"""
    return {NodeId(n): LatLon(35 + n / 1000, 139 + (n % 7) / 1000) for n in nodes}


def node_seqs(edges: tuple[Edge, ...]) -> list[tuple[int, ...]]:
    return [e.nodes for e in edges]


LOC = grid(*range(1, 60))


def test_交差点のない1本の_way_は1本の辺() -> None:
    edges = build_edges([way(1, 1, 2, 3)], LOC)
    assert node_seqs(edges) == [(1, 2, 3)]
    assert edges[0].geometry == (LOC[NodeId(1)], LOC[NodeId(2)], LOC[NodeId(3)])
    assert edges[0].attributes == RES
    assert edges[0].via is None


def test_十字路で4本の辺に切る() -> None:
    edges = build_edges([way(1, 1, 5, 2), way(2, 3, 5, 4)], LOC)
    assert node_seqs(edges) == [(1, 5), (2, 5), (3, 5), (4, 5)]


def test_T字路で3本の辺に切る() -> None:
    edges = build_edges([way(1, 1, 5, 2), way(2, 5, 3)], LOC)
    assert node_seqs(edges) == [(1, 5), (2, 5), (3, 5)]


def test_交差点でないところで切れた_way_はつなげて1本の辺にする() -> None:
    edges = build_edges([way(1, 1, 2, 3), way(2, 3, 4, 5)], LOC)
    assert node_seqs(edges) == [(1, 2, 3, 4, 5)]


def test_辺は小さいノードIDの端から始める() -> None:
    edges = build_edges([way(1, 9, 4, 2)], LOC)
    assert node_seqs(edges) == [(2, 4, 9)]
    assert edges[0].geometry == (LOC[NodeId(2)], LOC[NodeId(4)], LOC[NodeId(9)])


def test_重なった_way_の同じ区間は1つと数える() -> None:
    # 2本の way が 2-3 を共有しても、そこは交差点にならない
    edges = build_edges([way(1, 1, 2, 3, 4), way(2, 2, 3)], LOC)
    assert node_seqs(edges) == [(1, 2, 3, 4)]


def test_同じ2つの交差点を結ぶ辺が複数あれば_最初の中間ノードで区別する() -> None:
    # 1 と 5 は交差点（行き止まりの枝 20, 21 を付けて次数を3にする）
    ways = [way(1, 1, 2, 5), way(2, 1, 3, 4, 5), way(3, 1, 20), way(4, 5, 21)]
    edges = build_edges(ways, LOC)
    parallel = [e for e in edges if (e.nodes[0], e.nodes[-1]) == (1, 5)]
    assert sorted((e.nodes, e.via) for e in parallel) == [((1, 2, 5), 2), ((1, 3, 4, 5), 3)]
    assert all(e.via is None for e in edges if e not in parallel)


def test_交差点から出て戻る輪は_向きを決めて最初の中間ノードで区別する() -> None:
    # 柄 1-10、輪 10-14-12-11-10。向きは2番目のノードが小さくなるほう
    edges = build_edges([way(1, 1, 10), way(2, 10, 14, 12, 11, 10)], LOC)
    assert node_seqs(edges) == [(1, 10), (10, 11, 12, 14, 10)]
    assert edges[1].via == 11


def test_どこにもつながらない輪は_いちばん小さいノードから始める() -> None:
    edges = build_edges([way(1, 13, 17, 11, 15, 13)], LOC)
    assert node_seqs(edges) == [(11, 15, 13, 17, 11)]
    assert edges[0].via == 15


def test_位置がないノードのところで切る() -> None:
    loc = {k: v for k, v in LOC.items() if k != 3}
    edges = build_edges([way(1, 1, 2, 3, 4, 5)], loc)
    assert node_seqs(edges) == [(1, 2), (4, 5)]


def test_way_をつないだ辺の属性は_いちばん長い部分のもの() -> None:
    primary = RoadAttributes("primary", "靖国通り")
    edges = build_edges([way(1, 1, 2, attributes=RES), way(2, 2, 3, 9, attributes=primary)], LOC)
    assert node_seqs(edges) == [(1, 2, 3, 9)]
    assert edges[0].attributes == primary


def test_way_の順番によらず同じ辺になる() -> None:
    ways = [way(1, 1, 5, 2), way(2, 3, 5, 4), way(3, 2, 6, 7), way(4, 13, 17, 11, 15, 13)]
    assert build_edges(ways, LOC) == build_edges(list(reversed(ways)), LOC)


def test_同じノードが続く_way_は1つにまとめる() -> None:
    edges = build_edges([way(1, 1, 2, 2, 3)], LOC)
    assert node_seqs(edges) == [(1, 2, 3)]
