-- =============================================================================
-- 03_golden_population.sql  (REAL DATASET)
-- Fixes:
--   G. Denominator manipulation: reconstructs each account's status AS OF
--      each month-end from account_status_history (latest event <= month-end,
--      defaulting to ACTIVE if opened but no history yet). Produces two
--      populations per month:
--        reported_population -- excludes WRITEOFF/CLOSED/PAID accounts
--          (mirrors what a naive "active accounts" dashboard filter would do)
--        true_population -- every account ever opened by that month-end,
--          regardless of resolution status (they were worked, whether or not
--          they've since closed/paid/written off)
--      This is the single biggest lever on the reported-vs-true recovery RATE
--      -- see dq_denominator_comparison and the memo for the quantified gap.
-- =============================================================================

DROP TABLE IF EXISTS golden_population;
DROP TABLE IF EXISTS _months;

CREATE TABLE _months (month TEXT, month_end TEXT);
INSERT INTO _months VALUES
 ('2026-01','2026-01-31 23:59:59'), ('2026-02','2026-02-28 23:59:59'),
 ('2026-03','2026-03-31 23:59:59'), ('2026-04','2026-04-30 23:59:59'),
 ('2026-05','2026-05-31 23:59:59'), ('2026-06','2026-06-30 23:59:59'),
 ('2026-07','2026-07-31 23:59:59'), ('2026-08','2026-08-12 23:59:59');

CREATE TABLE golden_population AS
WITH latest_status AS (
  SELECT m.month, m.month_end, h.account_id,
         h.status,
         ROW_NUMBER() OVER (PARTITION BY m.month, h.account_id ORDER BY h.event_at DESC) AS rn
  FROM _months m
  JOIN account_status_history h ON h.event_at <= m.month_end
)
SELECT
  m.month,
  a.account_id,
  a.outstanding_amount,
  a.risk_segment,
  a.loan_type,
  COALESCE(ls.status, 'ACTIVE') AS status_as_of_month,
  CASE WHEN COALESCE(ls.status,'ACTIVE') IN ('WRITEOFF','CLOSED','PAID') THEN 0 ELSE 1 END AS in_reported_population,
  1 AS in_true_population
FROM _months m
JOIN accounts a ON a.opened_at <= m.month_end
LEFT JOIN latest_status ls ON ls.month = m.month AND ls.account_id = a.account_id AND ls.rn = 1;

DROP TABLE IF EXISTS dq_denominator_comparison;
CREATE TABLE dq_denominator_comparison AS
SELECT
  month,
  SUM(in_true_population) AS true_population_n,
  SUM(outstanding_amount) AS true_population_outstanding,
  SUM(in_reported_population) AS reported_population_n,
  SUM(CASE WHEN in_reported_population=1 THEN outstanding_amount ELSE 0 END) AS reported_population_outstanding,
  ROUND(100.0 * (SUM(in_true_population) - SUM(in_reported_population)) / SUM(in_true_population), 2) AS pct_excluded_from_reported
FROM golden_population
GROUP BY month
ORDER BY month;
