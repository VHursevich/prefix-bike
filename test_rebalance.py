import random, unittest
from rebalance import plan


class Transfers(unittest.TestCase):
    def test_cut_bound(self):
        r = random.Random(23)
        for _ in range(120):
            x = sorted(r.sample(range(100), 8))
            a = [r.randrange(10) for _ in x]
            b = r.sample(a, len(a))
            cost, trips = plan(x, a, b)
            self.assertEqual(
                cost,
                sum(
                    abs(sum(a[:i]) - sum(b[:i])) * (x[i] - x[i - 1])
                    for i in range(1, len(x))
                ),
            )
            for i, j, n in trips:
                a[i] -= n
                a[j] += n
            self.assertEqual(a, b)

    def test_unequal(self):
        self.assertRaises(ValueError, plan, [0], [2], [3])
