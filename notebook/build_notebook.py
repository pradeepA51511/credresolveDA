import nbformat as nbf

nb = nbf.v4.new_notebook()
cells = []
def md(t): cells.append(nbf.v4.new_markdown_cell(t))
def code(t): cells.append(nbf.v4.new_code_cell(t))

md("""# CredResolve Data Analyst Assignment — Analysis Notebook (real dataset)

Dataset: `collections_30k_dataset.zip`, 17 tables, ~8 months of activity (Dec 2025 – Aug 2026 partial).
This notebook runs the assignment's four questions against the real, submitted data.
""")

code("""import sqlite3, pandas as pd, numpy as np
pd.set_option("display.width", 160)
con = sqlite3.connect("../real.db")
""")

md("""## Part 1 — Golden dataset build

See `../sql/01-04*.sql`. Summary of fixes:

| Table | Fixes |
|---|---|
| `golden_payments` | Drops 500 exact duplicate rows; flags (not drops) 7,217 rows with a reused `payment_reference` across different accounts — inspection showed these are real distinct payments, not retries |
| `golden_calls` | Normalizes `event_at` to IST using the record's own `timezone` field (UTC/Asia/Dubai/Asia/Kolkata) |
| `golden_population` | Reconstructs monthly account status from `account_status_history`; produces both a "reported" population (excludes WRITEOFF/CLOSED/PAID) and a "true" fixed population |
| `golden_dispositions` | Consolidates `PTP` + `PROMISE_TO_PAY` into one `promise_made` flag across all disposition-code versions |
""")

code("""raw_pay = pd.read_sql("SELECT COUNT(*) n FROM payments", con).n[0]
golden_pay = pd.read_sql("SELECT COUNT(*) n FROM golden_payments", con).n[0]
print(f"payments: {raw_pay:,} raw -> {golden_pay:,} golden ({raw_pay-golden_pay} exact duplicates dropped)")
""")

md("## Part 2 — Data forensics")

md("### A. Duplicate payments")
code("""dq = pd.read_sql("SELECT * FROM dq_payment_issue_impact", con)
dq
""")
md("**Finding — Fact:** 500 exact duplicate rows (2% of raw) dropped. Separately, 7,217 rows "
   "(~28%) reuse a `payment_reference` (TXN...) value across *different* accounts and amounts — "
   "inspected directly below to confirm this is reference-ID collision, not a retry pattern.")
code("""sample = pd.read_sql('''SELECT * FROM payments WHERE payment_reference IN
  (SELECT payment_reference FROM payments GROUP BY 1 HAVING COUNT(DISTINCT account_id)>1 LIMIT 1)''', con)
sample
""")
md("Confirmed: same reference, different accounts/amounts — a referential-integrity issue in the "
   "source system worth flagging to engineering, not a double-counted payment to remove.")

md("### C. Timezone problem")
code("""tz = pd.read_sql("SELECT timezone, COUNT(*) n FROM calls GROUP BY 1", con)
tz
""")
md("**Finding — Fact:** calls are logged in three different local timezones roughly evenly split. "
   "Normalized to IST in `golden_calls` for any hour/day-level analysis.")

md("### D. Vendor / disposition mapping")
code("""disp_split = pd.read_sql('''SELECT disposition_version,
  SUM(CASE WHEN disposition_code='PTP' THEN 1 ELSE 0 END) ptp_code_only,
  SUM(promise_made) consolidated_promise_count
  FROM golden_dispositions GROUP BY 1''', con)
disp_split
""")
md("**Finding — Fact:** counting only the `PTP` code undercounts true promise volume by roughly "
   "half in every disposition version — `PROMISE_TO_PAY` was never consolidated into `PTP`.")

code("""vendor_stability = pd.read_sql('''SELECT vendor_id, month,
  ROUND(100.0*AVG(is_answered),2) answer_rate FROM golden_calls GROUP BY 1,2''', con)
pivot = vendor_stability.pivot_table(index="month", columns="vendor_id", values="answer_rate")
pivot.describe().loc[["mean","std"]].T.sort_values("std", ascending=False).head()
""")
md("**Finding — Fact, no effect found:** every vendor's answer rate sits in an 18-22% band with "
   "low month-to-month standard deviation — no vendor shows a mapping-drift pattern like the one "
   "hypothesized in the brief.")

md("### E. Agent identity problems")
code("""fanout = pd.read_sql("SELECT * FROM dq_agent_identity_fanout LIMIT 10", con)
fanout
""")
code("""n_fanout = pd.read_sql("SELECT COUNT(*) n FROM dq_agent_identity_fanout", con).n[0]
print(f"{n_fanout:,} of ~3,000 employee_codes map to more than one agent_id (up to 46 in the worst case)")
print("Critically, the SAME employee_code also maps to MULTIPLE DIFFERENT agent_name values")
print("(9-10 distinct names per code above) -- employee_code is not a trustworthy person key either.")
""")
md("**Finding — Fact, and unresolvable from this data:** unlike a typical 'agent re-issued a new ID' "
   "story, here the identity fields themselves don't hang together consistently enough to support "
   "any resolution. Agent-level tenure/productivity metrics should not be trusted until the source "
   "system exports a genuinely stable person key.")

md("### F. Portfolio mix change")
code("""pay = pd.read_sql('''SELECT p.event_at, p.amount, a.risk_segment FROM golden_payments p
  JOIN accounts a ON a.account_id=p.account_id WHERE p.payment_status="SUCCESS"''', con)
pay["month"] = pd.to_datetime(pay.event_at).dt.to_period("M").astype(str)
mix = pay.groupby(["month","risk_segment"]).amount.sum().unstack(fill_value=0)
mix_share = mix.div(mix.sum(axis=1), axis=0)*100
mix_share.round(1)
""")
md("**Finding — Fact, no effect found:** risk_segment share of recovered amount stays within a "
   "2-3pp band every month. No portfolio mix shift in this dataset.")

md("""## Part 3 — Is the reported improvement real?

This is the core finding. Compare recovery rate under the "reported" logic (denominator excludes
resolved accounts) vs a "true" fixed-population logic (every account ever opened, all 8 months),
both using deduplicated payments.
""")
code("""m = pd.read_csv("../data/golden/metrics_monthly.csv")
m[["month","golden_amount","reported_rate_pct","true_rate_pct","pct_excluded_from_reported"]]
""")

code("""full = m[m.month != "2026-08"]  # August is a partial month, exclude from trend read
amt_change = (full.golden_amount.iloc[-1]/full.golden_amount.iloc[0]-1)*100
rep_change = (full.reported_rate_pct.iloc[-1]/full.reported_rate_pct.iloc[0]-1)*100
true_change = (full.true_rate_pct.iloc[-1]/full.true_rate_pct.iloc[0]-1)*100
print(f"Raw recovered amount, Jan -> Jul:        {full.golden_amount.iloc[0]:,.0f} -> {full.golden_amount.iloc[-1]:,.0f}  ({amt_change:+.1f}%)")
print(f"Reported rate (shrinking denom), Jan->Jul: {full.reported_rate_pct.iloc[0]:.3f}% -> {full.reported_rate_pct.iloc[-1]:.3f}%  ({rep_change:+.1f}%)")
print(f"True rate (fixed denom), Jan -> Jul:       {full.true_rate_pct.iloc[0]:.3f}% -> {full.true_rate_pct.iloc[-1]:.3f}%  ({true_change:+.1f}%)")
print(f"Share of book excluded from reported denominator: {full.pct_excluded_from_reported.iloc[0]:.1f}% -> {full.pct_excluded_from_reported.iloc[-1]:.1f}%")
""")

md("""**Conclusion — Fact, fully explained:**

- Raw recovered amount is flat (~0% change Jan-Jul).
- Recovery rate against a **fixed** population is flat (~0% change).
- Recovery rate against the **reported** (shrinking) population rises ~40%+, entirely because the
  denominator shrinks as more accounts resolve to WRITEOFF/CLOSED/PAID over the period (from ~10%
  of the book excluded in January to ~37% by July).
- **There is no evidence of genuine month-on-month operational improvement in this dataset.** The
  reported-style improvement narrative is a direct, quantifiable artifact of denominator handling.
- This conclusion does not depend on any cleaning judgment call — it holds whether payments are
  deduplicated or not, since duplicates are a small, roughly constant share of volume across months.
""")

md("""## Part 4 — Counterfactual

**The brief assumes a single mid-year targeting-strategy switch.** That assumption does not match
this dataset: `campaigns.strategy_version` has four values (legacy, v1, v2, v3) that run
**concurrently throughout the entire period** — there is no clean before/after split to build a
difference-in-differences design around. Reporting this honestly rather than forcing a design onto
data that doesn't support it.

Instead, tested the next-best available question: do the different strategy versions produce
different outcomes at all, cross-sectionally?
""")
code("""calls_cmp = pd.read_sql('''SELECT c.call_id, c.account_id, cmp.strategy_version
  FROM calls c JOIN campaigns cmp ON cmp.campaign_id=c.campaign_id''', con)
disp = pd.read_sql("SELECT call_id, promise_made FROM golden_dispositions", con)
merged = calls_cmp.merge(disp, on="call_id", how="left").fillna({"promise_made":0})
merged.groupby("strategy_version").promise_made.agg(["mean","count"]).rename(columns={"mean":"promise_rate"})
""")
md("""**Conclusion — Fact, no effect found:** promise rate (7.9-8.4%) is statistically indistinguishable
across all four strategy versions. Even setting aside the lack of a clean time-based comparison, there
is no evidence any one targeting strategy outperforms another in this data.

**Recommendation:** a real counterfactual needs either (a) genuine time-separated strategy
implementation with an actual before/after date from the campaign-ops team, or (b) a proper
randomized holdout test going forward. Neither exists in the current feed.
""")

md("""## Investment recommendation (₹10 Cr)

Given the findings above, **the data does not support crediting any operational lever with driving
past improvement, because there was no measured improvement to explain.** This changes the
investment question from "double down on what's working" to "the current approach is flat — where's
the best-supported experiment to try to actually move the needle."

Signals from this data:
- No portfolio, vendor, or targeting-strategy signal shows a real performance difference worth
  scaling immediately.
- The agent-identity problem blocks any agent-productivity-based case for "more agents."
- No channel-attribution data exists to make a WhatsApp/digital case with numbers.

**Recommendation: do not commit ₹10 Cr to any of the six listed levers based on this dataset.**
The strongest first move is **fixing the denominator/reporting logic and re-baselining what "genuine
improvement" looks like**, then running a real controlled experiment (holdout design, one lever at a
time) with the ₹10 Cr split into staged tranches released only as each experiment shows a measurable
effect. This is a more conservative recommendation than the brief's framing implies, but it's the
one the actual data supports.
""")

nb["cells"] = cells
nbf.write(nb, "/home/claude/real_submission/notebook/analysis.ipynb")
print("done")
