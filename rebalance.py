from collections import deque


def plan(positions, stock, target):
    if len(positions) != len(stock) or len(stock) != len(target):
        raise ValueError("arrays differ")
    if any(type(x) is not int for x in positions) or any(
        b <= a for a, b in zip(positions, positions[1:])
    ):
        raise ValueError("positions must increase")
    if any(type(x) is not int or x < 0 for x in [*stock, *target]) or sum(stock) != sum(
        target
    ):
        raise ValueError("inventories must balance")
    supply, demand = deque(), deque()
    for i, (s, t) in enumerate(zip(stock, target)):
        if s > t:
            supply.append([i, s - t])
        if t > s:
            demand.append([i, t - s])
    trips = []
    distance = 0
    while supply:
        i, a = supply[0]
        j, b = demand[0]
        moved = min(a, b)
        trips.append((i, j, moved))
        distance += abs(positions[i] - positions[j]) * moved
        for q in (supply, demand):
            q[0][1] -= moved
            if not q[0][1]:
                q.popleft()
    return distance, trips
