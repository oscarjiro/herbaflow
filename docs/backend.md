# Backend architecture and scientific workflow

This reference describes the checked-in application. Production configuration and live datasets may differ; verify them separately. The implementation, shared contract and tests are the authority for exact fields, parameters and edge cases.

## Structure

| Location (under `backend/`) | Responsibility |
| --- | --- |
| `app/main.py`, `config.py`, `db.py` (under `app/`) | FastAPI lifecycle, settings, connection pool, health |
| `app/routers/` | HTTP endpoints and request/response coordination |
| `app/schemas/`, `app/models/` | Pydantic DTOs and SQLAlchemy persistence |
| `app/repositories/` | Database access, catalog searches, run and progress persistence |
| `app/services/` | Analysis lifecycle, entity resolution, validation and exports |
| `app/integrations/` | Scientific API clients and retry logic |
| `app/pipeline/` | Stage execution, entry modes, edits, progress and results |
| `tests/` | Unit, integration and scientific regression tests |

The backend reads `DATABASE_URL` from the repository-root `.env` or environment, normalizing PostgreSQL URLs to asyncpg. Configuration also controls CORS, pool settings, request size and rate limits. See [security](security.md), [observability](observability.md) and [database](database.md).

## Input identity and validation

`app/services/canonical.py` shares deterministic identity conventions with ETL. `structure.py` and `descriptors.py` use RDKit for structural identity and descriptors. `input_validation.py` resolves manual compound and target inputs, deduplicates them, checks existing records before remote lookups, and reports rejected input with its reason. UniProt resolution uses the human primary accession; ambiguous gene symbols must not be silently mapped to an arbitrary protein. Offline gene-symbol normalization lives in `gene_symbols.py`.

A molecule's complete structure identity and its connectivity key are distinct; do not collapse stereochemical/structural distinctions inadvertently. Read the identity implementation and parity tests before changing matching or persistence.

## Run lifecycle and entry modes

`app/services/analysis.py` handles creation, edits, advancement, reset and deletion. `app/pipeline/entry_modes.py` is the canonical mode-to-stage matrix:

| Plant-side input | Stage 1 | Stage 2 | Stage 3 |
| --- | --- | --- | --- |
| Catalog selection | Computed | Computed | Computed |
| Manual compounds | User-provided | Computed | Computed |
| Manual targets | Not applicable | Not applicable | User-provided |

Stage 4 is computed for a selected disease, or user-provided for manual disease targets. Stages 5–8 are computed in all modes. The engine skips frozen stages on initial execution and reset, using the input-mode matrix rather than the display state of an edited stage.

`engine.py` manages guided checkpoints and automatic execution. Stage results and running status are committed at stage boundaries. Edits to the effective sets at stages 1, 3 and 4 preserve the existing row fields, mark produced downstream results stale, and require an explicit rerun. The shared stage and parameter vocabulary comes from `shared/contracts/analysis.json`.

An empty entity/gate result at stages 1–4 blocks guided advancement or fails an automatic run. Zero overlap at stage 5 is a terminal stop in either mode. A sparse PPI graph or no significant enrichment terms is not by itself a failure. Deletion halts the run at cooperative engine boundaries. `progress.py` reports throttled progress through a separate persistence path. See the engine tests for precise transition semantics.

## Eight-stage scientific methodology

| Stage | Implementation in `app/pipeline/stages/` | Meaning |
| --- | --- | --- |
| 1. Compound collection | `stage1.py` | Retrieve the ETL-seeded plant–compound associations; retain compound identity/provenance. |
| 2. ADME screening | `stage2.py` | Evaluate drug-likeness rules using stored or RDKit-derived descriptors; preserve the natural-product exception and PAINS alert behavior defined by the contract and implementation. |
| 3. Compound targets | `stage3.py` | Combine measured ChEMBL bioactivity and PubChem BioAssay evidence; resolve human proteins through UniProt. |
| 4. Disease targets | `stage4.py` | Filter stored Open Targets associations by the selected disease and score. This is a database read, not a live Open Targets query. |
| 5. Overlap | `stage5.py` | Intersect the effective S3 and S4 target sets by target ID, excluding user-removed rows. No statistical test or external API. |
| 6. PPI | `stage6.py` | Send distinct mappable overlap gene symbols to STRING (human); store network data and, where available, its rendered image. |
| 7. Hub ranking | `stage7.py` | Rank the undirected PPI network using Maximal Clique Centrality (MCC); report degree, betweenness, closeness and eigenvector centrality alongside it. |
| 8. Enrichment | `stage8.py` | Query g:Profiler with overlap genes against the compound-target universe, apply the configured significance/correction and minimum term size, and report terms and contributing genes. |

### Evidence and reuse

Stage 3 distinguishes measured edges from manual or SwissTargetPrediction-derived evidence. Measured ChEMBL edges take precedence over PubChem BioAssay for the same pair. Existing edges are reused only when assay-confidence settings match and the stored pChEMBL threshold is compatible with the requested threshold; otherwise measured discovery is repeated. See `stage3._reuse_edges` for the exact test. User-added targets can be canonical Target entities, but user assertions are not persisted as canonical compound–target or disease–target associations. STP import uses the existing stage-edit path, not a separate inference service.

ChEMBL and STRING are load-bearing integrations: outages fail the relevant stage. PubChem BioAssay is supplementary and can return no results on failure. STRING image retrieval is optional. g:Profiler failures produce a degraded enrichment result rather than falsely reporting a successful significant pathway search. Preserve these distinctions and the corresponding failure indicators.

### Ranking and enrichment

MCC is the sum of `(|C| - 1)!` over maximal cliques C containing a node (Chin et al., 2014, cytoHubba); the implementation assigns isolated nodes zero. Ties are broken deterministically by degree, gene symbol and target ID. Other centralities are descriptive, not combined into the ranking.

Stage 8 uses distinct non-null gene symbols from S5 as the query and S3 as the custom statistical background. The correction and source options are contract-controlled. This is not a genome-wide enrichment background by default. Report predictions as hypotheses, not clinical efficacy or experimental proof.

## Results and exports

`app/services/export.py` assembles persisted complete-run results and entity lookups. `app/pipeline/results_handoff.py` builds graph and CSV artifacts; `report.py` owns the report model and Markdown renderer; `charts.py` owns publication figures. `app/routers/export.py` provides HTTP responses and filename allow-listing.

Completed runs expose the Markdown report, stage ZIP, network ZIP where applicable, and all-results ZIP, plus individual CSV/PNG artifacts. The C-T-P graph also has a JSON endpoint. Compound-free entry modes do not produce a compound-target-pathway graph. Not-applicable stages are omitted from stage CSV bundles. Exports do not repeat external calls: the stored STRING image is preferred and a local renderer is the fallback. Graph CSVs preserve the full graph even when a figure shows a smaller readable subset. See [C-T-P network](ctp-network.md) for the graph contract.

## Verification and constraints

See [testing](testing.md) for the actual test commands and fixtures. The startup reaper assumes exclusive ownership of in-flight runs; concurrent processes sharing the database need a safer recovery strategy (see [observability](observability.md)). Do not assume any hosting provider guarantees that topology.

The underlying research datasets and historical validation artifacts must be preserved independently of code cleanup. See [validation](validation/) and [open issues](https://github.com/oscarjiro/herbaflow/issues) for known limitations.
