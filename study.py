"""Compare two ingestion strategies using the same decision rule and arrivals."""

from itertools import permutations
from pathlib import Path
import json
from replay import Ledger, events, assess

ROOT = Path(__file__).parent
EXPECTED = [[15, 25]]


def play(stream):
    ledger = Ledger()
    forward = {}
    revisions = {}
    frames = []
    for key, box, minute, value in stream:
        duplicate = key in ledger.seen
        change = ledger.ingest([key, box, minute, value])
        current = forward.setdefault(box, {})
        if not current or minute > max(current):
            current[minute] = value
        if change:
            revisions[box] = revisions.get(box, 0) + 1
        frames.append(
            dict(
                event=key,
                box=box,
                minute=minute,
                value=value,
                revision=revisions[box],
                status="duplicate"
                if duplicate
                else "late"
                if change and change["late"]
                else "accepted"
                if change
                else "unchanged",
                baseline=assess(current),
                replay=assess(ledger.samples[box]),
                samples=sorted(ledger.samples[box].items()),
            )
        )
    return frames


def experiment():
    rows = [e for e in events() if e[1] == "BOX-7"]
    unique = list(dict.fromkeys(map(tuple, rows)))
    if len(unique) != 7:
        raise ValueError("Review fixture and independent expected window")
    counts = dict(
        orders=0,
        baseline_window=0,
        replay_window=0,
        baseline_action=0,
        replay_action=0,
        baseline_false_gap=0,
    )
    for order in permutations(unique):
        last = play(order)[-1]
        counts["orders"] += 1
        for method in ("baseline", "replay"):
            state = last[method]
            counts[method + "_window"] += (
                state["observed_hot_windows"] == EXPECTED
                and not state["missing_intervals"]
            )
            counts[method + "_action"] += state["action"] == "request review"
        counts["baseline_false_gap"] += bool(last["baseline"]["missing_intervals"])
    return counts


def render():
    return (
        (ROOT / "viewer.html.in")
        .read_text()
        .replace("/*STEPS*/", json.dumps(play(events())).replace("<", "\\u003c"))
    )


if __name__ == "__main__":
    stats = experiment()
    print(json.dumps(stats, indent=2))
    (ROOT / "study.json").write_text(json.dumps(stats, indent=2) + "\n")
    (ROOT / "walkthrough.html").write_text(render())
