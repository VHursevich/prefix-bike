"""Successive shortest paths with integral residual capacities."""

from collections import defaultdict, deque
from dataclasses import dataclass
from heapq import heappop, heappush

from network import Network


@dataclass
class Arc:
    to: int
    reverse: int
    capacity: int
    price: int


class Residual:
    def __init__(self, size):
        self.adj = [[] for _ in range(size)]
        self.potential = [0] * size

    def add(self, u, v, count, price):
        forward = Arc(v, len(self.adj[v]), count, price)
        self.adj[v].append(Arc(u, len(self.adj[u]), 0, -price))
        self.adj[u].append(forward)
        return forward

    def shortest(self, source):
        distance = {source: 0}
        parent = {}
        queue = [(0, source)]
        while queue:
            cost, u = heappop(queue)
            if distance[u] != cost:
                continue
            for arc in self.adj[u]:
                v = arc.to
                if not arc.capacity:
                    continue
                reduced = arc.price + self.potential[u] - self.potential[v]
                if reduced < 0:
                    raise RuntimeError("negative residual cost after reweighting")
                better = cost + reduced
                if v not in distance or distance[v] > better:
                    distance[v] = better
                    parent[v] = (u, arc)
                    heappush(queue, (better, v))
        # Unreachable vertices may have edges into the reached set. Raising
        # their potentials by the maximum distance keeps those edges feasible.
        ceiling = max(distance.values())
        for i in range(len(self.adj)):
            self.potential[i] += distance.get(i, ceiling)
        return distance, parent

    def send(self, parent, source, sink):
        path = []
        v = sink
        while v != source:
            v, arc = parent[v]
            path.append(arc)
        amount = min(arc.capacity for arc in path)
        for arc in path:
            arc.capacity -= amount
            self.adj[arc.to][arc.reverse].capacity += amount
        return amount


def decompose(net, volume):
    """Emit real source-to-demand routes, skipping any zero-cost circulations."""
    outgoing = defaultdict(list)
    for lane in net.lanes:
        outgoing[lane.start].append(lane)
    balance = net.balance.copy()
    routes = []
    for source in balance:
        while balance[source] > 0:
            previous = {source: None}
            queue = deque([source])
            while queue:
                u = queue.popleft()
                if balance[u] < 0:
                    break
                for lane in outgoing[u]:
                    if volume[lane.name] and lane.end not in previous:
                        queue.append(lane.end)
                        previous[lane.end] = lane
            else:
                raise RuntimeError("cannot match residual supply")
            end = u
            lanes = []
            while u != source:
                lane = previous[u]
                lanes.append(lane.name)
                u = lane.start
            count = min(balance[source], -balance[end], *(volume[k] for k in lanes))
            balance[source] -= count
            balance[end] += count
            for key in lanes:
                volume[key] -= count
            routes.append({"bikes": count, "lanes": lanes[::-1]})
    return routes


def solve(net: Network):
    idx = {v: i for i, v in enumerate(net.balance)}
    source, sink = len(idx), len(idx) + 1
    graph = Residual(sink + 1)
    original = {
        lane.name: graph.add(idx[lane.start], idx[lane.end], lane.capacity, lane.cost)
        for lane in net.lanes
    }
    needed = 0
    for v, b in net.balance.items():
        if b > 0:
            graph.add(source, idx[v], b, 0)
            needed += b
        elif b < 0:
            graph.add(idx[v], sink, -b, 0)
    while needed:
        reached, parent = graph.shortest(source)
        if sink not in reached:
            return {
                "status": "infeasible",
                "cut": [v for v in idx if idx[v] in reached],
                "shortfall": needed,
            }
        needed -= graph.send(parent, source, sink)
    volume = {l.name: l.capacity - original[l.name].capacity for l in net.lanes}
    cost = sum(l.cost * volume[l.name] for l in net.lanes)
    return {
        "status": "optimal",
        "cost": cost,
        "routes": decompose(net, volume),
        "potentials": {v: graph.potential[i] for v, i in idx.items()},
    }
