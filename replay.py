"""Replay event-time readings. All limits are fictional simulation parameters."""

import json
import math
from pathlib import Path


def assess(samples):
    # No interpolation over gaps. Require repeated observations.
    hot_since = last = None
    incidents = []
    gaps = []
    previous = None
    for minute, value in sorted(samples.items()):
        if previous is not None and minute - previous > 10:
            gaps.append([previous, minute])
            hot_since = last = None
        if value > 8:
            if hot_since is None:
                hot_since = minute
            last = minute
            if minute - hot_since >= 10:
                if incidents and incidents[-1][0] == hot_since:
                    incidents[-1][1] = minute
                else:
                    incidents.append([hot_since, minute])
        else:
            hot_since = last = None
        previous = minute
    return {
        "observed_hot_windows": incidents,
        "missing_intervals": gaps,
        "action": "request review" if gaps or incidents else "monitor",
        "latest_minute": previous,
        "open_hot_since": hot_since if last is not None else None,
    }


class Ledger:
    def __init__(self):
        self.seen = {}
        self.samples = {}
        self.history = []

    def ingest(self, event):
        key, box, minute, value = event
        if (
            not all(isinstance(x, str) and x.strip() for x in (box, key))
            or type(minute) is not int
            or minute < 0
            or type(value) not in (int, float)
            or not math.isfinite(value)
        ):
            raise ValueError("Invalid reading")
        if key in self.seen:
            if self.seen[key] != tuple(event):
                raise ValueError("ID collision")
            return None
        samples = self.samples.setdefault(box, {})
        if minute in samples and samples[minute] != value:
            raise ValueError("Conflicting time slot")
        before = assess(samples)
        samples[minute] = value
        self.seen[key] = tuple(event)
        after = assess(samples)
        if before == after:
            return None
        row = {
            "event": key,
            "shipment": box,
            "late": before["latest_minute"] is not None
            and minute < before["latest_minute"],
            "prior_action": before["action"],
            **after,
        }
        self.history.append(row)
        return row

    def brief(self, box):
        if box not in self.samples:
            return "No readings. Request evidence."
        s = assess(self.samples[box])
        return f"{box} through minute {s['latest_minute']}: {s['action']}. Observed hot windows {s['observed_hot_windows']}. Missing intervals {s['missing_intervals']}. No release decision."


def events():
    return json.loads(Path(__file__).with_name("events.json").read_text())


if __name__ == "__main__":
    ledger = Ledger()
    for event in events():
        row = ledger.ingest(event)
        if row:
            print(json.dumps(row))
    for box in ledger.samples:
        print(ledger.brief(box))
