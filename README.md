# A cargo bike on a straight road

A line of stations needs to return to its target inventory. How much work must the riders do?

```python
from rebalance import plan
print(plan([0,2,7], [5,0,1], [2,2,2]))
# (11, [(0, 1, 2), (0, 2, 1)])
```

The first station sends two bikes two kilometres and one bike seven kilometres. The result is **11 bike-kilometres**. Station identifiers in transfers are zero-based indices.

Every cut between adjacent stations has a required net flow equal to the surplus on its left. Matching sources and sinks from left to right avoids sending bikes both ways across any cut. That attains the lower bound. Distances are integers. There is no vehicle capacity, driver routing or time window constraint.

Run `python3 -m unittest` for a randomized comparison with the cut bound.
