"""Plan minimum-cost repositioning and test individual lane closures."""

import argparse
import json
import sys
from pathlib import Path

from flow import solve
from network import Network, read
from verify import verify


def checked(net):
    plan = solve(net)
    verify(net, plan)
    return plan


def stress(net, base):
    if base["status"] != "optimal":
        raise ValueError("the starting network is already infeasible")
    used = {k for r in base["routes"] for k in r["lanes"]}
    effects = {}
    for lane in net.lanes:
        # Removing an unused lane preserves both feasibility and the old bound.
        if lane.name not in used:
            effects[lane.name] = {"increase": 0}
            continue
        changed = Network(
            net.balance, tuple(other for other in net.lanes if other != lane)
        )
        answer = checked(changed)
        effects[lane.name] = (
            answer
            if answer["status"] == "infeasible"
            else {"increase": answer["cost"] - base["cost"]}
        )
    return {"cost": base["cost"], "closures": effects}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("network", type=Path)
    parser.add_argument(
        "--stress", action="store_true", help="close one lane at a time"
    )
    args = parser.parse_args()
    try:
        net = Network.parse(read(args.network))
        answer = checked(net)
        result = stress(net, answer) if args.stress else answer
    except (OSError, ValueError) as err:
        parser.error(str(err))
    print(json.dumps(result, indent=2))
    return int(answer["status"] == "infeasible")


if __name__ == "__main__":
    sys.exit(main())
