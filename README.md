# Herbaflow

Herbaflow is a full-stack network-pharmacology research platform built as an undergraduate thesis.
It automates an eight-stage workflow for Indonesian medicinal plants, connecting their compounds to
protein targets and disease-associated pathways. Researchers can inspect intermediate results and
export reproducible research artifacts without assembling the analysis across separate tools.

[Live application](https://herbaflow-oscarjiro.vercel.app) · [Scientific validation](#scientific-validation) · [Local setup](#running-locally)

## What it does

Network pharmacology asks which proteins a plant's compounds act on, and whether those proteins
overlap with the proteins implicated in a disease. Herbaflow integrates the following eight stages to support hypothesis generation:

1. **Compound collection** gathers the compounds reported for the selected plants.
2. **Drug-likeness screening** computes ADME descriptors and applies Lipinski and Veber rules, with a
   natural-product exception and a PAINS alert reported alongside.
3. **Compound to target identification** finds measured bioactivities from ChEMBL and PubChem BioAssay.
4. **Disease to target collection** reads the Open Targets associations seeded for the disease.
5. **Overlap** intersects the two target sets. This is the raw shared set, with no scoring applied.
6. **Protein interaction network** builds a STRING network over the shared targets.
7. **Hub ranking** ranks proteins by Maximal Clique Centrality (Chin et al., 2014), and reports four
   classic centrality measures alongside it.
8. **Functional enrichment** tests the shared targets against the compound-target universe using
   g:Profiler.

Runs can be driven stage by stage with an approval checkpoint at each step, or executed automatically
to completion. Results download as per-stage CSVs, publication-oriented figures, a Markdown report,
and Cytoscape-importable network files.

You can also skip the earlier stages by entering compounds (as SMILES or InChIKey) or protein targets
(as gene symbols or UniProt accessions) directly.

## Example research output

![Compound-target-pathway network from the preserved curcumin and colorectal cancer validation run](docs/validation/golden-curcumin-crc/artifacts/network-and-docking/ctp-network.png)

*Historical validation artifact, not a live rerun. See the [validation report](docs/validation/golden-curcumin-crc/report.md) and [network export files](docs/validation/golden-curcumin-crc/artifacts/network-and-docking/).*

## Stack

| Layer | Technology | Location |
|---|---|---|
| Backend | FastAPI, SQLAlchemy 2.0 (async), Pydantic v2, run with `uv` | `/backend` |
| Frontend | React 19, TypeScript, Vite, TanStack Router/Query/Table, Tailwind v4 | `/frontend` |
| Database | PostgreSQL on Supabase | `/supabase/migrations` |
| Data pipelines | Python ETL sourcing KNApSAcK, GBIF, PubChem, ChEMBL, DO/MeSH, Open Targets | `/etl` |
| Contract | JSON Schema shared by both sides | `/shared/contracts/analysis.json` |

The frontend API client is generated from the backend OpenAPI schema. The CI/pre-commit drift gate checks that regeneration matches committed artifacts. See [shared contract](shared/contracts/README.md).

## Repository layout

```
backend/    FastAPI service and the 8-stage pipeline
frontend/   React single-page application
etl/        Data pipelines that seed the database (run manually, not part of the service)
shared/     The analysis contract consumed by both sides
supabase/   Database migrations
docs/       Schema, frontend, security, testing, and validation documentation
scripts/    Codegen drift gate and related tooling
```

## Running locally

Requires Python 3.12+ with [uv](https://docs.astral.sh/uv/), Node.js 22 (the CI version) with pnpm, and a compatible, seeded PostgreSQL database. Set `DATABASE_URL` in the repository-root `.env` (never commit credentials). See [ETL setup](etl/README.md) and [database reference](docs/database.md) for data and schema prerequisites. The frontend defaults to `http://localhost:8000`; override with `VITE_API_BASE_URL` if necessary.

```bash
# Backend, serves on http://localhost:8000
cd backend
uv sync
uv run uvicorn app.main:app --reload

# Frontend (in a separate terminal, from the repository root)
cd frontend
pnpm install
pnpm dev
```

## Tests and checks

See [docs/testing.md](docs/testing.md) for the backend, frontend, ETL, contract and scientific regression commands. Backend integration and scientific replay tests use disposable PostgreSQL containers (Docker required).

## Data sources

Plant and compound records come from KNApSAcK, with plant taxonomy resolved against GBIF. Compound structures prioritize corroborated KNApSAcK source evidence, with PubChem/ChEMBL fallback; properties use RDKit and available external descriptors. Bioactivities come from ChEMBL and PubChem
BioAssay. Disease-to-target associations come from Open Targets. Protein interactions come from
STRING, and functional enrichment from g:Profiler. Source and provenance fields are documented in [docs/database.md](docs/database.md). Some source fields may be absent for records without corroborated identity.

## Scientific validation

The repository preserves two complementary evaluations against published research:

- [Kawiswara et al. (2026): medicinal plants and diabetes mellitus](docs/validation/kawiswara/analysis.md). The recorded comparison recovered all 73 reference overlap targets (77 system targets in total) and four of ten reference hub targets. The analysis explains differences in datasets, normalization and hub-ranking methods.
- [Curcumin and colorectal cancer: golden-dataset validation](docs/validation/golden-curcumin-crc/report.md). A deterministic replay of captured data compares the single-compound workflow against a panel of four studies. The report links to the preserved run artifacts.

These are historical, scoped research evaluations, not live reruns, clinical validation or evidence of universal accuracy. See [testing and validation](docs/testing.md) for the distinction between engineering checks and scientific replay.

## Status

Herbaflow was built as an undergraduate thesis project and is now maintained occasionally. The checked-in deployment configuration targets Vercel services and Supabase; the live application is provided as-is, and source data are versioned snapshots rather than a continuously refreshed catalog. Open work is tracked in [GitHub Issues](https://github.com/oscarjiro/herbaflow/issues). Outputs are research hypotheses, not clinical recommendations.

## Documentation

- [`docs/backend.md`](docs/backend.md) — backend architecture and scientific workflow
- [`docs/database.md`](docs/database.md) — schema reference
- [`docs/frontend.md`](docs/frontend.md) — frontend architecture
- [`docs/security.md`](docs/security.md) — security controls and deployment limitations
- [`docs/testing.md`](docs/testing.md) — test strategy
- [`docs/observability.md`](docs/observability.md) — logging and recovery
- [`etl/README.md`](etl/README.md) — data preparation and snapshot manifests
- [`docs/ctp-network.md`](docs/ctp-network.md) — compound-target-pathway network
- [`docs/validation/`](docs/validation) — validation runs against published studies
