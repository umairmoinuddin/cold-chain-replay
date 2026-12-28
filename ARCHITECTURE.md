# Designing for late evidence on Snowflake

This is a proposed deployment. The runnable prototype uses Python, a local browser and SQLite. It does not provision services, contact devices or notify operators.

## Separate facts from interpretations

~~~mermaid
flowchart LR
 G[Authenticated gateways] --> R[(Append-only raw arrivals)]
 R --> S[Stream on raw table]
 S --> T[Triggered task]
 T --> Q[(Conflicts and invalid rows)]
 T --> V[(Canonical observations)]
 V --> A[Recompute affected shipments]
 P[Versioned policy] --> A
 A --> H[(Assessment history)]
 H --> O[(Notification outbox)]
 O --> W[Operator work queue]
 H --> B[Read-only brief service]
 W --> D[(Review decisions)]
 C[Scheduled heartbeat check] --> W
 V --> C
~~~

1. **Receive.** Preserve event timestamp, ingestion timestamp, device, tenant, shipment, event ID, value, unit and source revision. Bind the device to its authorized shipment. Normalize timestamps and units before comparing readings. Retain the original record for review.
2. **Validate.** A [Snowflake stream](https://docs.snowflake.com/en/user-guide/streams-intro) exposes changes to a consumer. A [triggered task](https://docs.snowflake.com/en/user-guide/tasks-triggered) can start processing when changes appear. Stage the affected keys durably before acknowledging work. The stream is not the historical record. Monitor consumer progress and retention.
3. **Reconcile.** Scope event identity by tenant and source device. Treat repeated identical payloads as retries. Quarantine conflicting IDs and hold dependent decisions for review. The demonstration assumes one sensor per shipment and globally unique event IDs. Multiple probes require an explicit policy for disagreement and calibration.
4. **Publish.** Serialize updates for the same shipment. Store policy version, source IDs, event range, prior revision and reason for change. Atomically commit the assessment revision and outbox record. Retry delivery using the same decision identifier. A receiver must also deduplicate that identifier.
5. **Correct.** A late reading can split one window, merge two windows or close a gap. Recompute from a known boundary on both sides of the change. If a safe boundary cannot be established, replay the whole affected shipment. Send a correction referencing the original revision. Acknowledge a correction separately from the first alert.
6. **Review.** Before showing a brief, confirm current authorization and the latest revision. If a reviewer has already acted, flag the prior decision for human reconciliation. Never automatically reverse a physical action. Keep operator acknowledgements separate from the sensor ledger.

## Latency versus completeness

Waiting for all readings can delay review indefinitely. Issuing a provisional alert immediately can increase corrections. A [watermark and allowed lateness](https://beam.apache.org/documentation/programming-guide/#watermarks-and-late-data) help decide when to emit results. They cannot establish that an unobserved interval was normal. Use a separate scheduled check against expected device cadence to detect silence.

**Next experiment.** Collect a synthetic workload with independent event and arrival timestamps, including a burst after an outage. Compare immediate replay with two bounded delays and a durable backfill. Use full replay as a reference, plus a separately labeled set for rule correctness. Vary the late fraction, gap length and number of shipments. Measure detection delay, incorrect intervals, corrections per 1,000 alerts, queue age, bytes scanned and cost per resolved shipment. The current fixture records arrival order only, so it cannot establish a latency target.

## Failure drills before a pilot

| Failure | Required behavior | Owner and evidence |
|---|---|---|
| Retry after commit but before notification acknowledgement | One visible revision in the work queue | Platform engineer compares outbox IDs and receipts |
| Reused event ID with different payload | Quarantine and surface the unresolved conflict | Ingestion owner reconciles original and retry |
| Device goes silent | Independent heartbeat alarm even with no new events | Operations records time to alert |
| Two consumers update a shipment | No revision lost or overwritten | Data engineer demonstrates ordered commit or retry |
| Policy changes mid-shipment | Preserve the historical decision and label recomputation with the new version | Policy owner reviews both results |
| Reviewer opens an outdated brief | Block action until the current revision is shown | Application owner tests an interrupted session |

## Where AI could help

A read-only assistant could explain why an assessment changed using a narrow tool that returns approved evidence and revision IDs. Compare generated summaries with the existing deterministic template on the same revisions. Score shipment ID, interval boundaries, gap versus excursion, attribution to the triggering event and prohibited release language separately. Withhold unsupported claims. Keep the template if a model adds no measurable benefit.
