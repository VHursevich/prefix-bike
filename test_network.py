import copy
import random
import unittest
from itertools import product
from pathlib import Path

from flow import solve
from network import Lane, Network, read
from rebalance import plan
from transfer import stress
from verify import verify


def exhaustive(net):
    best = None
    for flows in product(*(range(edge.capacity + 1) for edge in net.lanes)):
        left = net.balance.copy()
        value = 0
        for edge, n in zip(net.lanes, flows):
            left[edge.start] -= n
            left[edge.end] += n
            value += n * edge.cost
        if not any(left.values()) and (best is None or value < best):
            best = value
    return best


class NetworkTests(unittest.TestCase):
    def test_enumerated(self):
        rng = random.Random(27)
        names = "abcd"
        for _ in range(600):
            stock = [rng.randrange(4) for _ in names]
            target = rng.sample(stock, len(stock))
            net = Network(
                dict(zip(names, [a - b for a, b in zip(stock, target)])),
                tuple(
                    Lane(
                        str(i),
                        *rng.sample(names, 2),
                        rng.randrange(3),
                        rng.randrange(5),
                    )
                    for i in range(7)
                ),
            )
            result = solve(net)
            verify(net, result)
            self.assertEqual(result.get("cost"), exhaustive(net))

    def test_line(self):
        rng = random.Random(136)
        for _ in range(80):
            x = sorted(rng.sample(range(1000), 12))
            a = [rng.randrange(30) for _ in x]
            b = rng.sample(a, len(a))
            lanes = []
            for i in range(1, len(x)):
                for u, v in [(i - 1, i), (i, i - 1)]:
                    lanes.append(
                        Lane(str(len(lanes)), str(u), str(v), sum(a), x[i] - x[i - 1])
                    )
            net = Network({str(i): a[i] - b[i] for i in range(len(x))}, tuple(lanes))
            result = solve(net)
            verify(net, result)
            self.assertEqual(result["cost"], plan(x, a, b)[0])

    def test_reroute(self):
        net = Network.parse(read(Path("scenarios/detour.json")))
        result = solve(net)
        verify(net, result)
        self.assertEqual(result["cost"], 16)
        self.assertEqual(
            {r["lanes"][0] for r in result["routes"]}, {"underpass", "hill"}
        )
        self.assertEqual(stress(net, result)["closures"]["hill"], {"increase": 28})
        for item, expected in [
            ("potentials", "optimality"),
            ("routes", "insufficient"),
            ("cost", "wrong total"),
        ]:
            with self.subTest(field=item):
                modified = copy.deepcopy(result)
                if item == "potentials":
                    modified[item] = {k: 0 for k in net.balance}
                elif item == "routes":
                    modified[item][0]["bikes"] = 5
                else:
                    modified[item] = 0
                with self.assertRaisesRegex(ValueError, expected):
                    verify(net, modified)

    def test_parallel_and_cut(self):
        net = Network.parse(read(Path("scenarios/ferry.json")))
        base = solve(net)
        verify(net, base)
        self.assertEqual(base["cost"], 35)
        effects = stress(net, base)["closures"]
        self.assertEqual(effects["early"]["shortfall"], 2)
        restricted = Network(
            net.balance, tuple(l for l in net.lanes if l.name != "early")
        )
        verify(restricted, effects["early"])
        with self.assertRaisesRegex(ValueError, "shortage"):
            verify(
                restricted, {"status": "infeasible", "cut": ["East"], "shortfall": 2}
            )

    def test_schema(self):
        data = read(Path("scenarios/ferry.json"))
        for attr, value in [
            ("cost", -5),
            ("capacity", 0.9),
            ("cost", True),
            ("from", "unknown"),
            ("id", "early"),
        ]:
            with self.subTest(attr=attr):
                invalid = copy.deepcopy(data)
                invalid["lanes"][0][attr] = value
                with self.assertRaises(ValueError):
                    Network.parse(invalid)
