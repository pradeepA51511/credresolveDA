-- =============================================================================
-- 01_golden_payments.sql  (REAL DATASET)
-- Fixes:
--   A. Duplicate payments: two distinct patterns found on inspection.
--      (i) Exact duplicate rows (same payment_id, same everything) -- literal
--          ingestion duplicates. ~limited count, dropped outright.
--      (ii) Same payment_reference (TXN...) reused across DIFFERENT payment_id,
--          account_id, amount, status combinations. On inspection this is NOT
--          a retry pattern (retries would share account/amount) -- it looks
--          like reference-ID collision/reuse in the source system, which is a
--          referential-integrity problem, not a double-counted payment. We do
--          NOT drop these (dropping would incorrectly remove real distinct
--          payments), but flag them, since payment_reference cannot be trusted
--          as a dedup or join key without further system investigation.
-- =============================================================================

DROP TABLE IF EXISTS golden_payments;

CREATE TABLE golden_payments AS
WITH exact_dupes AS (
  SELECT payment_id, account_id, borrower_id, event_at, payment_reference, amount,
         payment_status, payment_method, provider_id,
         ROW_NUMBER() OVER (PARTITION BY payment_id, account_id, event_at, amount
                             ORDER BY event_at) AS rn
  FROM payments
),
ref_reuse_flag AS (
  SELECT payment_reference, COUNT(DISTINCT account_id) AS n_distinct_accounts
  FROM payments
  WHERE payment_reference IS NOT NULL
  GROUP BY payment_reference
  HAVING COUNT(DISTINCT account_id) > 1
)
SELECT
  e.payment_id, e.account_id, e.borrower_id, e.event_at, e.payment_reference,
  e.amount, e.payment_status, e.payment_method, e.provider_id,
  CASE WHEN r.payment_reference IS NOT NULL THEN 1 ELSE 0 END AS reference_reuse_flag
FROM exact_dupes e
LEFT JOIN ref_reuse_flag r ON r.payment_reference = e.payment_reference
WHERE e.rn = 1;

-- Quantify impact
DROP TABLE IF EXISTS dq_payment_issue_impact;
CREATE TABLE dq_payment_issue_impact AS
SELECT
  (SELECT COUNT(*) FROM payments) AS raw_rows,
  (SELECT COUNT(*) FROM golden_payments) AS golden_rows,
  (SELECT COUNT(*) FROM payments) - (SELECT COUNT(*) FROM golden_payments) AS exact_duplicate_rows_dropped,
  (SELECT COUNT(*) FROM golden_payments WHERE reference_reuse_flag=1) AS rows_with_reused_reference;
