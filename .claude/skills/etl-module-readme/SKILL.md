---
name: etl-module-readme
description: Create or update a Herbaflow ETL module README using verified implementation, configuration, output manifests and scientific constraints.
---

# ETL module documentation

Write practical engineering documentation with enough scientific detail to understand and reproduce the method. Keep the module README as the reference for the module's purpose, workflow and outputs; use scoped CLAUDE.md files for non-obvious working rules.

## Before editing

Inspect the module's orchestrator, stage scripts, settings, relevant tests and checked-in export/validation manifests. Compare them with the downstream loader and schema before claiming an output matches a database table. Do not infer live database contents from CSV files.

## Content

- Purpose and source: explain why the data source is used, including evidence types and limitations.
- Workflow: identify stages, their inputs/outputs, decision rules and review steps. Preserve identity/provenance and scientific acceptance criteria; omit line-by-line code narration.
- Outputs: link to manifests and describe the key fields and their meaning, especially identifiers, evidence, scores and uncertainty. Distinguish audit CSVs from loaded tables.
- Operation: give verified commands for setup, selected stages, validation, cache behavior and recovery. Link to the shared ETL setup rather than repeat it.
- Verification: describe failure/warning behavior, test locations and a useful spot-check when evidence supports one.

Refer to settings and actual column definitions instead of copying every configuration key or intermediate column into prose. Use dated snapshot counts, not fixed promises about future output. Link to the canonical identity and database references.

## Rules

Do not invent flags, external API guarantees, biological thresholds or results. Preserve curator inputs and historical scientific artifacts. Explain destructive actions prominently; do not run them for a documentation edit. Prefer concise tables and stable file links. Remove obsolete examples and historical implementation anecdotes once the current behavior is documented.
