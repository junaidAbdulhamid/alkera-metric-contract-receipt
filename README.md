# Metric Contract Receipt

Independent, offline portfolio prototype inspired by [Alkera AI](https://www.ycombinator.com/companies/alkera-ai), which already describes column-level lineage and a semantic layer. This explores a possible **explicit contract receipt** for supplied declarations, not a claim about missing product functionality.

A synthetic bookstore proposes a new metric revision. Unchanged column names alone do not establish compatible units, time grains or aggregation semantics. This tool checks each declared consumer/metric requirement against the proposed declarations and makes missing evidence visible.

## Demo

Python 3.10+, standard library only, no install, credentials or networking.

```sh
python main.py demo.json
python -B -m unittest -v
```

The demo returns HOLD (exit 1): daily summary is compatible; monthly sales expects cents but receives dollars; stock snapshot expects last-value but receives sum; returns metric is absent; weekly report has no declared requirements. 4 of 5 consumers have evidence, 1/4 supplied requirements matches. The four non-compatible consumers are listed separately.

Exit 0 = PASS, 1 = HOLD, 2 = malformed input or unreadable file. A report is JSON; the expected-consumer manifest must be nonempty, consumer IDs and metric IDs are case-sensitive trimmed nonempty strings, and each consumer/metric pair must be unique. Comparisons are exact string equality, not automatic conversion or SQL parsing. Unknown consumer requirements are malformed; a known consumer with no requirements is held. Empty metric arrays are valid and create missing-metric results for declared requirements. Unexpected fields and duplicate JSON keys are rejected. Results are sorted by consumer and metric, independent of input row order.

## Scope

No warehouse connection, live dashboard, discovery of consumers, lineage extraction, change application, or SQL analysis. The receipt only verifies the provided declarations; matching strings do not establish correct underlying values or complete lineage. Require a separately maintained manifest and independent data tests before treating a real change as safe.
