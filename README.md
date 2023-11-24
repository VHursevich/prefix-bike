# Why leave the cheapest bike lane empty?

Four surplus bikes at Market, four at Pool. Station and Campus each need four. Each number is the cost of moving one bike.

| From | To Station | To Campus |
| --- | ---: | ---: |
| Market | 1 | 2 |
| Pool | 2 | 10 |

Sending all four Market bikes to Station first costs 4. That leaves a Pool → Campus bill of 40. Switching both destinations costs **16 in total**. The cheap lane stays empty.

```sh
python3 transfer.py scenarios/detour.json > plan.json
python3 verify.py scenarios/detour.json plan.json
python3 transfer.py scenarios/ferry.json --stress
```

The first command writes lane-by-lane route bundles and station potentials. The second audits the result without running the solver. The third tries closing each lane in [a two-bank network](scenarios/ferry.json).

## Will the bikes fit on the ferry?

The plan costs 35 with both sailings available. Cancel the early sailing and Park and West have seven bikes to send across the river. The remaining sailing can carry three, and the bridge can carry two. **At least two bikes are stranded.** The solver reports the set of stations on the surplus side of the bottleneck.

```json
{"status": "infeasible", "cut": ["Park", "West"], "shortfall": 2}
```

A closure of the bridge costs nothing in the original network. That changes if a ferry is also out. The stress report considers single closures independently.

### Input contract

Use the [detour file](scenarios/detour.json) as a template. Each station has a unique string `id`, a starting `stock` and an exact `target`. Total inventory is conserved. Each directed lane has a unique `id`, endpoints `from` and `to`, a total bike `capacity` and a unit `cost`. Parallel lanes are allowed. Add a second lane to allow reverse travel. All numeric inputs are integers between zero and 10¹².

The model allows intermediate transfers. There is no vehicle schedule, dock storage limit during transit or departure time. The sailing labels distinguish cost and capacity only. Exit codes are 0 for a solution, 1 for an infeasibility witness and 2 for an input error.

### Checking the answer

[Successive shortest paths](flow.py) move as many bikes as possible along a cheapest residual route. The reverse of an earlier move refunds its cost, so a later path can undo greedy choices. Station potentials keep reduced costs nonnegative for Dijkstra. A final decomposition emits only forward lanes between actual suppliers and recipients.

[The verifier](verify.py) reconstructs inventories from those routes and checks continuity, capacity and cost. For a lane from u to v with unit cost c, define its reduced price as `r = c + p[u] - p[v]`. Every feasible solution costs at least

```text
sum(capacity * min(0, r) for every lane)
  - sum(p[station] * (stock - target) for every station)
```

Matching that bound certifies optimality. For a failure, the verifier checks that the surplus inside the reported cut exceeds the total outgoing capacity by the stated amount. This certifies a lower bound on the shortfall.

## Special case — a straight road

A line of stations needs to return to its target inventory. How much work must the riders do?

```python
from rebalance import plan
print(plan([0,2,7], [5,0,1], [2,2,2]))
# (11, [(0, 1, 2), (0, 2, 1)])
```

The first station sends two bikes two kilometres and one bike seven kilometres. The result is **11 bike-kilometres**. Station identifiers in transfers are zero-based indices.

Every cut between adjacent stations has a required net flow equal to the surplus on its left. Matching sources and sinks from left to right avoids sending bikes both ways across any cut. That attains the lower bound. Distances are integers. There is no vehicle capacity, driver routing or time window constraint.

Run `python3 -m unittest` with Python 3.10+ and the standard library. The suite compares 600 small networks against exhaustive enumeration, 80 line networks against the direct solver and 120 straight roads against the cut bound.
