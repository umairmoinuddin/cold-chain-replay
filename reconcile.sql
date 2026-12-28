-- Read-only batch reconciliation for the ten synthetic arrivals in events.json.
-- Preconditions: globally consistent event IDs and one value per shipment/minute.
WITH arrivals (event_id, shipment, event_minute, reading) AS (
  SELECT 'a','BOX-7',0,5
  UNION ALL SELECT 'b','BOX-7',5,11
  UNION ALL SELECT 'c','BOX-7',15,12
  UNION ALL SELECT 'c','BOX-7',15,12
  UNION ALL SELECT 'late','BOX-7',10,6
  UNION ALL SELECT 'd','BOX-7',20,13
  UNION ALL SELECT 'e','BOX-7',25,11
  UNION ALL SELECT 'f','BOX-7',30,5
  UNION ALL SELECT 'g','BOX-8',0,6
  UNION ALL SELECT 'h','BOX-8',30,6
), samples AS (
  SELECT DISTINCT shipment, event_minute, reading FROM arrivals
), ordered AS (
  SELECT samples.*,
    LAG(event_minute) OVER (PARTITION BY shipment ORDER BY event_minute) AS previous_minute
  FROM samples
), segments AS (
  SELECT ordered.*,
    SUM(CASE WHEN reading <= 8 OR event_minute - previous_minute > 10 THEN 1 ELSE 0 END)
    OVER (PARTITION BY shipment ORDER BY event_minute ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS segment_id
  FROM ordered
)
SELECT shipment, 'observed_window' AS reason, MIN(event_minute) AS start_minute,
       MAX(event_minute) AS end_minute
FROM segments WHERE reading > 8
GROUP BY shipment, segment_id HAVING MAX(event_minute) - MIN(event_minute) >= 10
UNION ALL
SELECT shipment, 'missing_interval', previous_minute, event_minute
FROM ordered WHERE event_minute - previous_minute > 10
ORDER BY 1, 3;
