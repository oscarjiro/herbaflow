# ETL database loader

`load.py` inserts final ETL CSV exports into a compatible PostgreSQL database through psycopg2. It consumes canonical IDs generated upstream, rather than resolving new biological entities.

## Prerequisites

- Activate the shared ETL environment (see [setup](../README.md)).
- Apply the intended database migrations and confirm the target schema; see [database reference](../../docs/database.md).
- Check validation results and the six CSV inputs below.
- Set `DATABASE_URL` to the intended database, via environment or the local `.env`. Never commit credentials.

## Inputs and order

Paths below are relative to `etl/`. The current loader inserts six tables in dependency order:

| Table | Primary key | CSV |
| --- | --- | --- |
| plants | plant_id | `plants/06_export/out/plants.csv` |
| compounds | compound_id | `compounds/07_export/out/compounds.csv` |
| plant_compounds | plant_compound_id | `compounds/07_export/out/plant_compounds.csv` |
| diseases | disease_id | `diseases/05_export/out/diseases.csv` |
| targets | target_id | `disease_targets/05_export/out/targets.csv` |
| disease_targets | disease_target_id | `disease_targets/05_export/out/disease_targets.csv` |

The loader projects CSV fields onto the database schema, normalizes missing/numeric values, and maps corroborated compound evidence types to `externally_validated` (other evidence maps to `unvalidated`). The CSV `score` maps to `opentargets_score`. Alias CSVs, candidate maps and audit artifacts remain ETL outputs; they are not inserted by this loader. Runtime `compound_targets` edges come from analysis, not this import.

## Usage

From the repository root with the ETL environment active:

```bash
python etl/load/load.py --help
# Insert missing rows; leave existing primary keys untouched:
python etl/load/load.py
# Selected tables (ensure referenced records already exist):
python etl/load/load.py --tables plants compounds
# Explicitly update existing rows on primary-key conflict:
python etl/load/load.py --upsert
```

These are database write commands, not validation or dry-run commands. Loading uses one transaction and rolls back on exception.

**Destructive option: `--reset`.** This explicitly truncates `analysis_runs` and the six entity/association tables using `TRUNCATE ... CASCADE`, then reloads the six CSVs. It ignores `--tables` and `--upsert`. Dependent tables, including existing analysis progress and compound-target evidence, may also be emptied by cascading truncation. This is not a migration-history repair command. Use only on an explicitly selected disposable or backed-up database, with approval and a recovery plan.

After an intentional import, verify table counts, representative IDs, association links and an appropriate analysis regression. Counts printed by the loader are input rows processed, not necessarily newly inserted records.
