# ETL pipelines

Populate the Herbaflow database from scientific data sources. See [README.md](README.md) for the run order, setup and module links. ETL is manual and separate from application serving.

## Conventions

- Use the shared ETL virtual environment and `requirements.txt`. Run modules through their `main.py`; use stage-range and dry-run options only where implemented.
- Keep numbered stages and their outputs separate. Resolve file paths relative to `ETL_ROOT`; keep settings, thresholds and provenance under the module's `settings.yml`.
- Shared deterministic IDs and canonical keys live in `shared/identity.py`. Never change UUID namespaces or identity rules without reviewing downstream joins, backend parity and existing data.
- Reuse `shared/utils.py` (stdlib I/O), `shared/frames.py` (pandas I/O), and `shared/provenance.py`. Keep generic helpers in shared modules and module-specific logic in the relevant stage.
- Preserve source identifiers, provenance and review status. Keep curator decisions distinct from automated outputs. Do not force uncertain identity matches.
- Treat `out/` as pipeline-owned; never hand-edit generated data. The curator-authored `plants/04_build_canonical/out/manual_review_decisions.csv` is an exception, not disposable output. Curated seed inputs, current exports and research snapshots require preservation.
- Caches and historical backups are distinct from current outputs. Do not remove or re-fetch data without understanding dependencies, costs and reproducibility.

## Module-specific rules

Read the appropriate instructions before changing a module: [compounds](compounds/CLAUDE.md), [diseases](diseases/CLAUDE.md), [disease targets](disease_targets/CLAUDE.md). Other modules describe operations in their READMEs. The ETL README-writing skill should be applied only when updating module documentation, not on every task.

## Validation

Run `python -m pytest etl/tests/` from the repository root with the ETL environment active. Check current validation reports and manifests when regenerating data. Never load into a live database or regenerate scientific outputs merely to tidy files.
