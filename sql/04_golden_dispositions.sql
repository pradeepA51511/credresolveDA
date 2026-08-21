-- =============================================================================
-- 04_golden_dispositions.sql  (REAL DATASET)
-- Fixes:
--   D. Vendor/disposition mapping change: every disposition_version (legacy,
--      v1, v2) carries BOTH "PTP" and "PROMISE_TO_PAY" as separate codes --
--      these clearly mean the same underlying event (a promise was made) but
--      were never consolidated into one code across versions. Left un-fixed,
--      any query counting only "PTP" undercounts true promise volume by
--      roughly half. Consolidated into a single promise_made flag here.
-- =============================================================================

DROP TABLE IF EXISTS golden_dispositions;

CREATE TABLE golden_dispositions AS
SELECT
  disposition_id, account_id, borrower_id, event_at, call_id, agent_id,
  disposition_code, disposition_version,
  CASE WHEN disposition_code IN ('PTP','PROMISE_TO_PAY') THEN 1 ELSE 0 END AS promise_made,
  CASE WHEN disposition_code = 'PAID' THEN 1 ELSE 0 END AS paid_flag,
  CASE WHEN disposition_code = 'PTP_BROKEN' THEN 1 ELSE 0 END AS promise_broken
FROM call_dispositions;

-- E. Agent identity: employee_code maps to many agent_id AND inconsistent
-- agent_name under the same employee_code (see finding in quality report --
-- this makes employee_code untrustworthy as a stable person key too, not a
-- clean fix). Surfacing the raw fan-out for the report rather than forcing a
-- resolution that isn't supportable from this data.
DROP TABLE IF EXISTS dq_agent_identity_fanout;
CREATE TABLE dq_agent_identity_fanout AS
SELECT
  employee_code,
  COUNT(DISTINCT agent_id) AS n_agent_ids,
  COUNT(DISTINCT agent_name) AS n_distinct_names
FROM agents
GROUP BY employee_code
HAVING COUNT(DISTINCT agent_id) > 1
ORDER BY n_agent_ids DESC;
