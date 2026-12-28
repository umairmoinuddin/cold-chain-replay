# Correcting shipment alerts when readings arrive late

A temperature reading arrives out of order and invalidates an alert that an operator has already seen. I replay the shipment in event time and keep the earlier assessment in the history so the operator can see why the recommendation changed.

![BOX-7 event time in minutes versus synthetic temperature with a late reading at minute ten](preview.png)

[Replay the ten readings](events.json) or inspect the [ordering tests](test_replay.py). Across 100 shuffled sequences, the final hot window for BOX-7 stayed at minutes 15–25.

## Quick start

Python 3.10+ with the standard library is sufficient for the local run.

    python3 replay.py
    python3 -m unittest -v

## Replay the incident

| Incoming event | Observed evidence | Result |
|---|---|---|
| b and c | Minutes 5 and 15 above the fictional limit | Request review |
| Duplicate c | Same ID and payload | Ignore |
| late | Minute 10 fell below the limit | Retract the earlier window and monitor |
| d and e | New sequence from 15 through 25 | Request review again |
| BOX-8 | Thirty minutes between readings | Request review for missing evidence |

[Messages](events.json) use event ID, shipment ID, event minute and simulated reading. The thresholds are invented for this exercise. The brief must never authorize shipment release.

~~~mermaid
flowchart LR
 A[Arrival order] --> B{ID and time consistent?}
 B -->|Conflict| C[Reject]
 B -->|New| D[Per-shipment event-time ledger]
 D --> E[Recompute windows and gaps]
 E --> F[Append changed assessment]
 F --> G[Templated operator brief]
~~~

## Architecture decision

A last-message-wins cache loses corrections. Replaying a shipment costs O(n log n) per update but permits deterministic correction of older alerts. A window requires readings above 8 spanning at least 10 simulated minutes without an intervening lower reading or a gap over 10 minutes. This describes observations, without assuming continuous exposure. There is no wall-clock timeout for a completely silent device.

The test reorders the ten messages 100 times with seed 42. All permutations produce the same final hot window for BOX-7 and the same missing interval for BOX-8. Intermediate alerts can differ.

A production design would persist immutable raw events, quarantine conflicts, enforce device identity, use a bounded event-time buffer and reconcile later corrections from durable storage. Have the assistant cite the assessment revision before a human acts. This local prototype uses a deterministic brief and keeps state only in memory.

## Project notes

An independent prototype by [Umair Moinuddin](https://github.com/umairmoinuddin) using synthetic data. [Implementation background](ORIGIN.md)
