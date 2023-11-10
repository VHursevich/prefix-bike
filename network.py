"""Directed transfer lanes, including parallel lanes with different budgets."""

import json
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Lane:
    name: str
    start: str
    end: str
    capacity: int
    cost: int


def identifier(value):
    if not isinstance(value, str) or not value.strip() or len(value) > 80:
        raise ValueError("use nonempty string identifiers up to 80 characters")
    return value


def natural(value):
    if type(value) is not int or not 0 <= value <= 10**12:
        raise ValueError("expected an integer between zero and one trillion")
    return value


@dataclass(frozen=True)
class Network:
    balance: dict[str, int]
    lanes: tuple[Lane, ...]

    @classmethod
    def parse(cls, obj):
        if not isinstance(obj, dict) or set(obj) != {"stations", "lanes"}:
            raise ValueError("supply stations and lanes arrays")
        stations, rows = obj["stations"], obj["lanes"]
        if not isinstance(stations, list) or not stations or not isinstance(rows, list):
            raise ValueError("supply at least one station and a lane list")
        balance = {}
        for station in stations:
            if not isinstance(station, dict) or set(station) != {
                "id",
                "stock",
                "target",
            }:
                raise ValueError("station needs id, stock and target")
            name = identifier(station["id"])
            if name in balance:
                raise ValueError(f"duplicate station {name}")
            balance[name] = natural(station["stock"]) - natural(station["target"])
        if sum(balance.values()):
            raise ValueError("inventory must balance")
        lanes = {}
        for row in rows:
            if not isinstance(row, dict) or set(row) != {
                "id",
                "from",
                "to",
                "capacity",
                "cost",
            }:
                raise ValueError("lane needs id, from, to, capacity and cost")
            name = identifier(row["id"])
            start, end = identifier(row["from"]), identifier(row["to"])
            if (
                name in lanes
                or start not in balance
                or end not in balance
                or start == end
            ):
                raise ValueError(f"bad endpoints or repeated lane {name}")
            lanes[name] = Lane(
                name, start, end, natural(row["capacity"]), natural(row["cost"])
            )
        return cls(balance, tuple(lanes.values()))


def distinct_keys(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f"duplicate JSON key {key}")
        out[key] = value
    return out


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=distinct_keys)
