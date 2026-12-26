# Collections Analytics — Data Quality & Recovery Metrics

An educational data-analyst case study using **17 synthetic relational datasets**. The supplied [dataset notes](data/raw/original_dataset_README.md) identify generated data with seed 42 and deliberately injected quality issues. The modeled period is approximately December 2025–August 2026 (August partial).

This is not analysis of verified real borrowers or measured business results. Figures below describe the supplied synthetic case.

## Headline finding

**No genuine month-on-month recovery improvement is present in this dataset.** Deduplicated
recovered amount is flat (₹187.2M Jan vs ₹187.2M Jul, 0.0% change). Recovery rate against a fixed
population is flat. The only version of the metric that trends upward is recovery rate calculated
against a population that shrinks as accounts resolve to written-off/closed/paid — that exclusion
grows from 10.5% of the book in January to 37.4% by July, which alone produces a ~40% "improvement"
in the reported rate with zero real change underneath it.

Full reasoning: `memo/Executive_Memo.docx` and `quality_report/data_quality_report.md`.

## What this demonstrates

SQL deduplication, metric-denominator analysis, data-quality diagnostics and communicating what the available evidence cannot establish.

## Contents

| Path | What it is |
|---|---|
| `data/raw/` | The original 17 CSVs as provided, plus the dataset's own README and data dictionary |
| `sql/01-04*.sql` | Golden dataset build scripts, run against `real.db` (SQLite) |
| `notebook/analysis.ipynb` | Full executed analysis — forensics, denominator decomposition, driver checklist, counterfactual |
| `quality_report/data_quality_report.md` | All findings, methodology, and explicit statements of what could NOT be verified |
| `dashboard/executive_dashboard.html` | One-screen executive dashboard |
| `memo/Executive_Memo.docx` | 2-page executive memo |
| `diagram/architecture.png` | Production analytics architecture |
| `real.db` | SQLite database with all raw + golden tables, for direct querying |

## How to reproduce

```bash
cd sql
for f in 01*.sql 02*.sql 03*.sql 04*.sql; do
  python3 -c "import sqlite3; sqlite3.connect('../real.db').executescript(open('$f').read())"
done
cd ../notebook && jupyter nbconvert --to notebook --execute analysis.ipynb --output analysis.ipynb
```

## Notes on this submission

- **Part 4's counterfactual design (as framed in the brief) doesn't fit this data.** The brief
  assumes a single mid-year targeting-strategy switch; the supplied data shows four strategy versions
  running concurrently across the whole period. This is stated explicitly rather than forcing a
  before/after design onto data that doesn't support one — a cross-sectional comparison was run
  instead and found no measurable difference between strategy versions.
- **Attribution (Part 2, check B) could not be tested** — no field in this feed links a payment to
  the interaction that generated it. Flagged as a data gap rather than guessed at.
- **Agent-level analysis (tenure, productivity) is not reliable in this feed** — `employee_code`,
  the closest thing to a stable person key, itself maps to multiple different agent names in over a
  thousand cases. This is reported as a finding, not glossed over.


## Reproducibility limits

The repository currently includes large raw/golden CSVs and a roughly 103 MB SQLite database. The database is a generated artifact; a future improvement is a deterministic loader that rebuilds it from the CSVs, records row counts and checksums, and runs automated assertions. Do not remove the database until that rebuild path is verified.

The repository documentation and dataset notes were reviewed, but the full 17-table analysis was not rerun in that review. The published numbers remain the original submission's reported results.
