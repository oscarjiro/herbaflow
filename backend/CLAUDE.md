# Backend

FastAPI, SQLAlchemy async, Pydantic v2, Python 3.12+ and uv. See [backend architecture](../docs/backend.md) for a detailed engineering and methodology reference.

## Boundaries

- Routers handle HTTP; services coordinate work; repositories own database access; pipeline stages own scientific computations. Keep DTOs in `app/schemas/` and ORM models in `app/models/`.
- Reuse identity and validation in `app/services/{canonical,structure,input_validation}.py`; external clients in `app/integrations/`; contracts in `app/contracts.py`.
- Use the engine and entry-mode matrix for stage dependencies, approvals, stale results and frozen stages. Do not invent another stage-state system.
- Keep export assembly in `app/services/export.py` and pure artifact generation in `app/pipeline/{results_handoff,report,charts}.py`. Exports read persisted results, not live APIs.

## Scientific invariants

- Resolve human proteins only; normalize canonical identities consistently with ETL. Never invent structures or silently discard failed input.
- Measured compound-target edges and user-provided/predicted relationships are different evidence. Manual/STP additions are run-scoped; do not write them as canonical measured associations.
- Stage 4 reads the ETL-seeded disease-target data; Stage 5 is a raw intersection of effective target sets. Stage 7 ranks by MCC; Stage 8 uses the Stage-3 target universe as the custom background for Stage-5 overlap genes.
- Preserve full result metadata through edits. An edit marks downstream results stale; recomputation is explicit. Keep valid empty results distinct from dependency failures.
- Preserve provider-specific failure semantics, throttling and provenance. See the architecture reference before changing stage behavior.

## Verification

Use the backend commands in [docs/testing.md](../docs/testing.md). Add regression tests for behavior changes, including scientific fixtures when methodology is affected. Keep OpenAPI and generated clients synchronized. Never assume a successful build proves scientific validity.
