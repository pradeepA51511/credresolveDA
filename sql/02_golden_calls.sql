-- =============================================================================
-- 02_golden_calls.sql  (REAL DATASET)
-- Fixes:
--   C. Timezone problem: calls.timezone is explicit (UTC / Asia/Kolkata /
--      Asia/Dubai) and near-evenly split across the book -- events are
--      logged in local system time per record, not UTC or IST uniformly.
--      Normalized to IST (Asia/Kolkata, the operating market) using the
--      explicit timezone column, so all downstream day/hour analysis uses a
--      single consistent clock. (Asia/Kolkata = UTC+5:30, Asia/Dubai = UTC+4)
-- =============================================================================

DROP TABLE IF EXISTS golden_calls;

CREATE TABLE golden_calls AS
SELECT
  call_id, account_id, borrower_id, agent_id, campaign_id, direction, vendor_id,
  call_status, duration_sec, timezone AS source_timezone,
  CASE
    WHEN timezone = 'UTC'          THEN datetime(event_at, '+5 hours', '+30 minutes')
    WHEN timezone = 'Asia/Kolkata' THEN event_at
    WHEN timezone = 'Asia/Dubai'   THEN datetime(event_at, '+1 hours', '+30 minutes')
    ELSE event_at
  END AS event_at_ist,
  strftime('%Y-%m', CASE
    WHEN timezone = 'UTC'          THEN datetime(event_at, '+5 hours', '+30 minutes')
    WHEN timezone = 'Asia/Dubai'   THEN datetime(event_at, '+1 hours', '+30 minutes')
    ELSE event_at
  END) AS month,
  CASE WHEN call_status = 'ANSWERED' THEN 1 ELSE 0 END AS is_answered
FROM calls;
