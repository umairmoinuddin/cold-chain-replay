# Cold-chain replay | When should an assistant withdraw an alert?

[![A late reading breaks the alert window. Minute 5 High, Minute 10 · late Low, Minute 15 High. Replay withdraws the alert and preserves the original decision.](story.png)](https://umairmoinuddin.github.io/cold-chain-replay/)

[Replay delayed sensor evidence](https://umairmoinuddin.github.io/cold-chain-replay/) · [Project walkthroughs](https://github.com/umairmoinuddin/umairmoinuddin/blob/main/PROJECTS.md)

**Event-time processing · Deterministic graders · Agent evaluation**

Inspect how a delayed reading invalidates an alert. Across the 5,040 permutations of one fixture, the simple baseline chose the right action with the wrong evidence 1,980 times.

A dispatcher has already asked a reviewer to investigate shipment BOX-7. Two high readings, recorded at minutes 5 and 15, triggered the alert. Then a package of delayed sensor data arrives. At minute 10 the reading was low.

**What should the next shift see?** Keeping the alert sends someone to investigate a window the evidence no longer supports. Deleting it leaves no explanation for the earlier call. I built this replay to keep both decisions and show exactly which observation changed the recommendation.

[**Download the interactive walkthrough**](https://github.com/umairmoinuddin/cold-chain-replay/raw/refs/heads/main/walkthrough.html) and open it locally. Step back to arrival 3, then advance to arrivals 5 and 7. No account, network service or model is needed after download.

[![Arrival 5. Discarding the late reading preserves a stale alert. Replay withdraws it.](dispatch.png)](walkthrough.html)

## My engineering decisions

- **Design** — I designed the replay to answer two questions. Does the alert still stand, and which readings support it?
- **Implementation** — I implemented [event replay](replay.py) and compared the result across every arrival order of one seven-event fixture.
- **AI assistance** — I used AI to help build the synthetic replay prototype and summarize the experiment.
- **What failed** — The baseline chose the right action with the wrong evidence in [1,980 of 5,040 orders](study.json). A delayed reading can invalidate an earlier alert.
- **Before production** — I’d persist each correction alongside the original alert and require acknowledgement when an operator has already acted.

## How the evidence changes

| Arrival | What the dispatcher knows | What the assistant should say |
|---|---|---|
| 3 | Readings of 11 and 12 at minutes 5 and 15 | Request review of minutes 5–15. |
| 4 | The gateway repeats the exact same event | Keep revision 3. No new evidence arrived. |
| 5 | A reading of 6 at minute 10 arrives late | Withdraw the 5–15 window. Keep monitoring. |
| 7 | Minutes 15, 20 and 25 now form another sequence | Request a new review of minutes 15–25. |
| 8 | The latest reading returns to 5 | Preserve the earlier window for review. |
| 10 | BOX-8 has low readings 30 minutes apart | Ask for missing evidence. The interval is unknown. |

![The observation at minute 10 separates two sequences on BOX-7](preview.png)

The fictional rule requires observations above 8 spanning at least 10 simulated minutes. A value at or below 8 or a gap over 10 minutes breaks a sequence. A gap itself requires review. These samples do not establish continuous exposure. **No assessment authorizes shipment release.** All values and thresholds are invented for this software exercise.

## Architecture flow

~~~mermaid
flowchart TD
 A["Gateway messages in arrival order"] --> B{"Validate ID, shipment, minute and value"}
 B -->|Conflict or invalid| C["Reject the event"]
 B -->|Exact duplicate| D["Keep the current revision"]
 B -->|New evidence| E["Insert into this shipment's ledger"]
 E --> F["Sort by event minute"]
 F --> G["Find high windows and missing intervals"]
 G --> H{"Has the assessment changed?"}
 H -->|No| D
 H -->|Yes| I["Append a revision with triggering event and previous action"]
 I --> J["Generate a factual operator brief"]
 J --> K["Human reviewer investigates"]
 E --> L["Study only: compare with a forward-only baseline"]
~~~

The [ledger](replay.py) treats the sensor minute as the measurement time and the position in [events.json](events.json) as arrival order. The [viewer generator](study.py) numbers changed assessments per shipment and captures a snapshot after each arrival. The brief uses a fixed template. A language model has no role in deciding which evidence qualifies.

## Why I evaluate the evidence separately from the action

At arrival 7 both implementations request review. The baseline reports minutes **5–25**. Replay reports **15–25**. An evaluator that compares only the action passes both.

I removed the retransmission and enumerated all 7! possible arrival orders for BOX-7. Both methods use the same assessment function. The baseline accepts only timestamps newer than its latest accepted minute. Replay accepts valid older readings too. The expected final window is 15–25 with no missing interval.

| Final assessment across 5,040 orders | Discard older events | Event-time replay |
|---|---:|---:|
| Correct action | 2,466 | 5,040 |
| Exact windows and gaps | 486 | 5,040 |
| Correct action with incorrect evidence | 1,980 | 0 |
| Incorrectly reported a gap | 1,868 | 0 |

[Raw counts](study.json) · [Experiment](study.py) · [Tests](test_study.py)

The 1,980 cases are the reason to check the explanation before presenting a brief. The gap count can overlap other rows. These are exhaustive permutations of one small fixture. They say nothing about how frequently a real gateway reorders data. A deliberately simple baseline isolates the cost of discarding older events. A buffered streaming engine is a different comparison.

## Reproduce the study

Use Python 3.10 or later with the standard library.

```sh
python3 replay.py
python3 -m unittest -v
python3 study.py
```

The last command rebuilds the offline walkthrough and counts. Tests cover duplicates, conflicting payloads, exact threshold boundaries, late gap repair, two shipments, 100 seeded shuffles and every BOX-7 permutation. The [SQL reconciliation](reconcile.sql) independently computes final windows and gaps for the fixed fixture. Tests run it in SQLite. It is a read-only worksheet candidate for Snowflake, where compute may incur charges. No live warehouse run is claimed.

## What changes at production scale?

The in-memory ledger sorts a shipment’s history on every accepted update. That costs O(n log n) per update and retains unbounded history. It cannot detect a silent device until another reading arrives. The [deployment design](ARCHITECTURE.md) describes a proposed Snowflake path, how corrections reach operators, failure recovery, observability and the next experiment.

Independent, AI-assisted prototype by [Umair Moinuddin](https://github.com/umairmoinuddin). [Implementation background](ORIGIN.md)
