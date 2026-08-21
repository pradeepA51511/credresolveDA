const { Document, Packer, Paragraph, TextRun, HeadingLevel, BorderStyle } = require("docx");

const hr = () => new Paragraph({ border: { bottom: { style: BorderStyle.SINGLE, size: 4, color: "999999" } }, spacing: { after: 160 } });
const h2 = (text) => new Paragraph({ text, heading: HeadingLevel.HEADING_2, spacing: { before: 200, after: 80 } });
const p = (runs, opts = {}) => new Paragraph({ children: Array.isArray(runs) ? runs : [new TextRun(runs)], spacing: { after: 100 }, ...opts });
const bullet = (text) => new Paragraph({ text, bullet: { level: 0 }, spacing: { after: 40 } });

const doc = new Document({
  sections: [{
    properties: { page: { size: { width: 12240, height: 15840 }, margin: { top: 900, bottom: 900, left: 1000, right: 1000 } } },
    children: [
      new Paragraph({ children: [new TextRun({ text: "Executive Memo — Recovery Performance: No Evidence of Genuine Improvement", bold: true, size: 30 })], spacing: { after: 40 } }),
      new Paragraph({ children: [new TextRun({ text: "CredResolve Data Analyst Assignment  |  Dataset: collections_30k_dataset  |  Jan-Aug 2026", italics: true, size: 20, color: "666666" })], spacing: { after: 160 } }),
      hr(),

      h2("What happened?"),
      p("The reported month-on-month improvement in recovery does not hold up. Deduplicated recovered amount is flat: ₹187.2M in January vs ₹187.2M in July, a 0.0% change over the full period (August excluded from the trend read as it is a partial month, cut off mid-month in the data). Recovery rate measured against a fixed population — every account ever opened, regardless of what happened to it later — is likewise flat at ~1.8% throughout. The only version of the metric that trends upward is recovery rate measured against a population that excludes accounts once they resolve to written-off, closed, or paid status. That exclusion grows from 10.5% of the book in January to 37.4% by July as the book naturally ages. Dividing a flat numerator by a shrinking denominator manufactures a rate that rises by roughly 40% over the same window — a textbook denominator-manipulation artifact, not a real result."),

      h2("Why did it happen?"),
      bullet("Denominator handling (Fact): confirmed root cause, fully explains the reported trend. Quantified precisely by reconstructing account status as of each month-end from the status history table."),
      bullet("Duplicate payments (Fact, minor): 500 exact duplicate rows (2% of raw payment volume) removed. A separate issue — 7,217 rows (~28%) reusing a payment reference across different accounts — was investigated directly and found to be a reference-ID collision in the source system, not double-counted payments; flagged for engineering, not deduplicated."),
      bullet("Disposition code fragmentation (Fact): every disposition-code version in the data carries both \"PTP\" and \"PROMISE_TO_PAY\" as separate, never-consolidated codes for the same event. Counting only \"PTP\" would undercount true promise volume by roughly half."),
      bullet("Portfolio mix, telephony vendor, targeting strategy (Fact — all ruled out): risk-segment mix, vendor-level answer rates, and campaign strategy-version outcomes are all statistically flat across the period. None of these explain the reported trend, and none show a real effect worth acting on independently."),
      bullet("Agent identity (Fact, and unresolvable from this data): 1,099 of ~3,000 employee codes map to multiple agent IDs — up to 46 in one case — and critically, the same employee code often maps to multiple different agent names. This means agent-level tenure or productivity metrics cannot be trusted from this feed until the source system provides a genuinely stable person key."),
      bullet("Targeting-strategy counterfactual (data does not support the brief's framing): the assignment assumes a single mid-year targeting-strategy switch, but the data shows four strategy versions running concurrently throughout the entire period, with no clean before/after split. A cross-sectional comparison across versions found no measurable difference in outcomes either — 7.9-8.4% promise rate across all four."),

      h2("How confident are we?"),
      p("High confidence in the core finding: the denominator effect is a mechanical, reproducible fact of the data, not a judgment call, and the flat numerator holds under multiple ways of slicing it (with or without deduplication, fixed vs. reported population). Low confidence that any of the individually-checked drivers (mix, vendor, targeting strategy) are hiding a real effect — all were tested and came back flat, but a flat result from a synthetic-generation process is a weaker signal than a flat result from a live production system, so this should be re-confirmed on live data going forward, not treated as final."),

      h2("What should we do?"),
      bullet("Fix the reporting definition immediately: recovery rate should be measured against a fixed, all-accounts-ever-opened population (or an explicitly versioned cohort definition), not one that silently shrinks as accounts resolve. This single change removes the entire illusion of month-on-month improvement."),
      bullet("Re-baseline leadership's expectations: there is currently no dataset-supported evidence of real operational improvement. That is itself a useful, actionable finding — it means whatever initiatives were credited with the reported gain should not automatically get more budget on that basis."),
      bullet("On the ₹10 Cr investment: do not commit to any of the six listed levers based on this data — none showed a real, measurable effect to scale. Recommend fixing the reporting pipeline first, then running a genuine controlled experiment (true randomized holdout, one lever at a time) before committing capital, releasing the ₹10 Cr in staged tranches tied to each experiment's measured result rather than up front."),
      bullet("Fix the agent identity key at the source before attempting any agent-level analysis — the current employee_code/agent_id relationship cannot support it."),

      h2("Expected financial impact"),
      p("No incremental recovery should be assumed from \"continuing what's working,\" because the data does not show anything working better over time. The main financial risk this analysis addresses is negative: avoiding a ₹10 Cr commitment based on a metric artifact. The recommended staged-experiment approach caps downside to the size of each individual pilot rather than the full ₹10 Cr, while preserving the ability to scale quickly if a real experiment does find a genuine lever."),
    ],
  }],
});

Packer.toBuffer(doc).then((buf) => require("fs").writeFileSync("/home/claude/real_submission/memo/Executive_Memo.docx", buf));
