# ETL

Herbaflow's offline data preparation pipelines ingest, resolve, validate and export source records for PostgreSQL. These scripts are separate from the live analysis API. Re-running a pipeline may change scientific results when upstream data or matching logic changes.

## Modules and dependencies

| Module | Input and purpose | Primary output |
| --- | --- | --- |
| [knapsack](knapsack/) | Scrape KNApSAcK World plant-compound evidence and source structures | Raw plants and plant-compound CSVs |
| [plants](plants/) | Resolve raw plant taxonomy against GBIF, with curator review | Canonical plants and aliases |
| [compounds](compounds/) | Resolve compound identities using KNApSAcK structures first, corroborated PubChem/ChEMBL fallback; derive descriptors | Canonical compounds, plant-compound links and audit records |
| [diseases](diseases/) | Map curated disease seed to DO/MeSH using seed-first ontology resolution | Canonical diseases |
| [disease_targets](disease_targets/) | Resolve diseases by cross-reference and retrieve Open Targets associations | Targets and disease-target links |
| [load](load/) | Load the six supported tables from final exports | PostgreSQL rows |

Plant and compound preparation consume KNApSAcK data, and compound preparation also depends on the canonical plant exports. Disease preparation uses its own curated input; disease-target preparation consumes its outputs.

## Setup and execution

From the repository root, use a dedicated Python virtual environment:

```powershell
python -m venv etl/.venv
etl/.venv/Scripts/python.exe -m pip install -r etl/requirements.txt
etl/.venv/Scripts/Activate.ps1
```

On Unix-like systems, activate with `source etl/.venv/bin/activate`.

Full preparation sequence (only when intentionally rebuilding data):

```bash
python etl/knapsack/main.py
python etl/plants/main.py
python etl/compounds/main.py
python etl/diseases/main.py
python etl/disease_targets/main.py
```

The four multi-stage modules accept `--start N --end N` and `--dry-run`. KNApSAcK is a scraper with a separate `--resume` option. Read each module's instructions before rerunning a stage; the numbered directories do not always correspond one-to-one to orchestrator stage indices (the plant canonicalization step has separate parts and a review step).

Inspect validation reports, exported manifests and unresolved/curator-review inputs before loading. [The loader guide](load/README.md) describes the database write operation, including destructive reset behavior. Do not load or reset a production database merely to test ETL.

## Checked-in export snapshot

These are counts in the tracked export manifests, not live database counts or guarantees for future runs. The alias and audit exports are research artifacts; not all are loaded into the current database schema.

| Export | Rows | Manifest date (UTC) |
| --- | ---: | --- |
| [Plants](plants/06_export/out/export_manifest.json) | 491 | 2026-07-12 |
| Plant aliases | 589 | 2026-07-12 |
| [Compounds](compounds/07_export/out/export_manifest.json) | 12,215 | 2026-07-14 |
| Compound aliases | 38,088 | 2026-07-14 |
| Plant-compound links | 20,351 | 2026-07-14 |
| [Diseases](diseases/05_export/out/run_manifest.json) | 10 | 2026-06-08 |
| Disease aliases | 50 | 2026-06-08 |
| [Targets](disease_targets/05_export/out/export_manifest.json) | 8,389 | 2026-07-12 |
| Target aliases | 25,139 | 2026-07-12 |
| Disease-target associations | 16,726 | 2026-07-12 |

Do not assume independently generated manifests describe the same synchronized database state. For an actual research run, record the selected source snapshot, thresholds and run artifacts.

## Shared conventions

Module settings define paths and thresholds. `shared/identity.py` owns canonical keys and UUID derivation; `shared/utils.py` and `shared/frames.py` provide common I/O; `shared/provenance.py` owns source links. Preserve the distinction between raw source data, curator-authored decisions, generated outputs and disposable caches.

See [ETL instructions](CLAUDE.md) for invariants, [database reference](../docs/database.md) for the deployed schema, and [testing](../docs/testing.md) for checks. Historical backup retention is tracked in [issue #17](https://github.com/oscarjiro/herbaflow/issues/17).
