"""Independent checks for transfer plans. No residual graph required."""

import argparse
from collections import Counter
from pathlib import Path

from network import Network, read


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def verify(net, result):
    require(isinstance(result, dict), "missing result")
    if result.get("status") == "infeasible":
        cut = result.get("cut")
        require(
            isinstance(cut, list) and all(isinstance(v, str) for v in cut),
            "invalid cut",
        )
        group = set(cut)
        require(len(group) == len(cut) and group <= set(net.balance), "bad cut station")
        surplus = sum(net.balance[v] for v in group)
        capacity = sum(
            l.capacity for l in net.lanes if l.start in group and l.end not in group
        )
        require(
            type(result.get("shortfall")) is int
            and surplus - capacity == result["shortfall"] > 0,
            "cut fails to prove a shortage",
        )
        return
    require(result.get("status") == "optimal", "missing status")
    p = result.get("potentials")
    require(
        isinstance(p, dict)
        and p.keys() == net.balance.keys()
        and all(type(v) is int for v in p.values()),
        "invalid station prices",
    )
    lanes = {l.name: l for l in net.lanes}
    remaining = net.balance.copy()
    used = Counter()
    require(isinstance(result.get("routes"), list), "missing routes")
    for route in result["routes"]:
        require(isinstance(route, dict), "bad route")
        n = route.get("bikes")
        keys = route.get("lanes")
        require(
            type(n) is int and n > 0 and isinstance(keys, list) and keys, "bad transfer"
        )
        require(all(isinstance(k, str) and k in lanes for k in keys), "unknown lane")
        u = lanes[keys[0]].start
        require(remaining[u] >= n, "insufficient supply")
        remaining[u] -= n
        for key in keys:
            lane = lanes[key]
            require(u == lane.start, "discontinuous route")
            used[key] += n
            require(used[key] <= lane.capacity, "lane over capacity")
            u = lane.end
        require(remaining[u] <= -n, "excess delivery")
        remaining[u] += n
    require(not any(remaining.values()), "unmet target")
    cost = sum(used[l.name] * l.cost for l in net.lanes)
    require(
        type(result.get("cost")) is int and cost == result["cost"], "wrong total cost"
    )
    # Every feasible flow has cost at least this dual bound. A matching
    # value proves that no route modification could save another unit.
    bound = -sum(p[v] * b for v, b in net.balance.items())
    for lane in net.lanes:
        reduced = lane.cost + p[lane.start] - p[lane.end]
        bound += min(0, reduced) * lane.capacity
    require(bound == cost, "prices do not certify optimality")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("network", type=Path)
    parser.add_argument("solution", type=Path)
    args = parser.parse_args()
    try:
        verify(Network.parse(read(args.network)), read(args.solution))
    except (OSError, ValueError) as err:
        parser.error(str(err))
    print("verified")
