# Data Quality Report — CredResolve Collections Dataset (real submitted dataset, `collections_30k_dataset.zip`)

## Headline finding

**The reported recovery improvement is not supported by this data — and the mechanism is now
fully explained.** Genuine recovered amount (deduplicated) is essentially **flat month to month**
(₹187.2M in January vs ₹187.2M in July, a 0.0% change) and recovery rate against a **fixed**
population (every account ever opened, regardless of later resolution) is also flat (1.79% → 1.79%,
0.0%). The only metric that shows a large increase is recovery rate calculated against a
**shrinking** population — one that excludes accounts already marked WRITEOFF, CLOSED, or PAID.
That excluded share grows from 10.5% of the book in January to 37.4% by July/August, purely because
more accounts resolve (successfully or not) as the book ages. Measuring a rate against a
denominator that quietly shrinks every month manufactures the appearance of improvement even when
the numerator hasn't moved. **This fully explains a reported-style "improving MoM" narrative without
requiring any real operational change.**

## Summary of findings

| # | Issue | Present? | Impact |
|---|---|---|---|
| A | Duplicate payments | **Yes, two distinct patterns** | 500 exact duplicate rows (2% of raw payments) dropped outright. Separately, 7,217 rows (~28%) reuse a `payment_reference` value across different accounts/amounts — not a retry pattern, more likely reference-ID collision in the source system. Flagged, not deduplicated (dropping these would wrongly delete real distinct payments) |
| B | Attribution errors | **Not directly testable** | No field in this feed records which touch generated a payment; "channel" isn't attached to payments at all. Flagged as a data gap, not confirmed |
| C | Timezone problems | **Yes** | `calls.timezone` (and `accounts.timezone`) is split roughly evenly across UTC / Asia/Kolkata / Asia/Dubai — timestamps are logged in local system time, not one consistent clock. Normalized to IST in `golden_calls` |
| D | Vendor/disposition mapping change | **Partially yes** | Every `disposition_version` (legacy, v1, v2) carries both `PTP` and `PROMISE_TO_PAY` as separate, never-consolidated codes for the same event — counting only `PTP` undercounts true promise volume by roughly half. Vendor-level answer rates themselves are stable over time (18–22% for all 15 vendors, no drift) |
| E | Agent identity problems | **Yes, and worse than expected** | 1,099 of ~3,000 `employee_code` values map to more than one `agent_id` (up to 46 IDs for a single code), **and** the same `employee_code` frequently maps to multiple different `agent_name` values (9-10 distinct names under one code in the worst cases). This means `employee_code` is not a trustworthy stable person key either — agent-level tenure/productivity analysis is **not reliably possible** from this feed as-is |
| F | Portfolio mix changes | **No** | `risk_segment` share of recovered amount is stable (23-27%) across every month; `loan_type` mix and average DPD/outstanding are flat across all 5 loan types |
| G | Denominator manipulation | **Yes — this is the main finding** | See headline above. Quantified precisely in `dq_denominator_comparison` |

## Methodology

### golden_payments (`sql/01_golden_payments.sql`)
- Exact duplicate rows (identical payment_id/account/timestamp/amount) collapsed to one.
- `payment_reference` reuse across different accounts is flagged (`reference_reuse_flag`) rather
  than deduplicated — inspection showed these are different real payments that happen to share a
  reference string, not the same payment recorded twice. Treating it as a dedup key would have
  silently deleted ~7,000 legitimate payments.

### golden_calls (`sql/02_golden_calls.sql`)
- Every call's `event_at` normalized to IST using the record's own explicit `timezone` field
  (UTC +5:30, Asia/Dubai +1:30, Asia/Kolkata unchanged).

### golden_population (`sql/03_golden_population.sql`)
- Reconstructs each account's status as of every month-end from `account_status_history`
  (latest event on or before month-end; defaults to ACTIVE if not yet opened into history).
- Produces both the "reported" population (excludes WRITEOFF/CLOSED/PAID) and the "true" population
  (every account ever opened, 30,000 throughout) so the denominator effect is directly comparable.

### golden_dispositions (`sql/04_golden_dispositions.sql`)
- Consolidates `PTP` and `PROMISE_TO_PAY` into a single `promise_made` flag across all three
  disposition-code versions.
- Surfaces the agent-identity fan-out (`dq_agent_identity_fanout`) without attempting a forced
  resolution, since the underlying key isn't reliable enough to support one.

## Driver checklist (Part 2 of the mission)

| Driver | Classification | Verdict |
|---|---|---|
| Denominator handling | **Fact** | Confirmed root cause of the apparent improvement — quantified precisely |
| Duplicate payments | **Fact** | 2% exact duplicates confirmed and removed; reference reuse flagged as a separate, unresolved data-integrity issue |
| Disposition code fragmentation | **Fact** | PTP/PROMISE_TO_PAY split confirmed across all disposition versions |
| Agent identity | **Fact, but unresolvable** | Confirmed severe fan-out; `employee_code` itself proven unreliable (multiple names per code) |
| Portfolio mix (risk_segment, loan_type) | **Fact — no effect found** | Stable throughout the period, ruled out as a driver |
| Telephony vendor | **Fact — no effect found** | Answer rate stable 18-22% across all 15 vendors and all 8 months, no drift detected |
| Campaign / targeting strategy version | **Fact — no effect found** | All 4 strategy versions (legacy/v1/v2/v3) run concurrently throughout the period (not a clean before/after split as the brief's framing assumes); promise rate (7.9-8.4%) and average payment size are statistically indistinguishable across versions |
| Timezone | **Fact, fixed, no material effect on the headline number** | Real and fixed in `golden_calls`; does not itself explain the reported-improvement claim |
| Attribution | **Insufficient data** | No channel-to-payment linkage field exists in this feed |

## What we could NOT verify from this feed alone

- **True attribution** (which channel/touch drove a given payment) — no linking field exists between
  `payments` and any interaction table.
- **Real agent-level productivity or tenure** — blocked by the `employee_code`/`agent_id` identity
  problem described above. Recommend the source system export a genuinely stable person ID
  (national ID hash, verified phone/email) before this kind of analysis is attempted again.
- **Whether "legacy/v1/v2/v3" strategy versions represent a real chronological targeting-strategy
  evolution** — the brief's framing (a single mid-year switch) does not match what the data shows
  (four versions coexisting throughout); worth a direct conversation with whoever owns campaign
  configuration about what these versions actually represent operationally.
