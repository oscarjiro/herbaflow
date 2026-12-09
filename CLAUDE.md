# Herbaflow

Completed undergraduate thesis project: an eight-stage network-pharmacology platform for Indonesian medicinal plants. Read [README.md](README.md) for setup and repository layout.

## Working rules

- Prefer small, conventional changes. Reuse existing code before creating abstractions; don't refactor unrelated code.
- Preserve scientific semantics, provenance, deterministic entity identity and validated results. Treat changes to thresholds, algorithms, source precedence or dataset contents as methodology changes requiring explicit review.
- Use the live database to inspect deployed data, migrations/models for the intended schema, and [analysis.json](shared/contracts/analysis.json) for shared pipeline vocabulary and parameters. Reconcile disagreements rather than silently choosing one.
- Keep backend wire schemas and generated frontend API types synchronized; do not edit generated artifacts by hand.
- Use timezone-aware UTC, RFC 9457 problem responses, and explicit rejection/failure reasons. Human targets only (taxon 9606).
- Do not run destructive database/ETL operations, expose credentials or unpublished fixtures, or rewrite history without authorization.
- Update relevant documentation when behavior changes. Don't duplicate implementation details across instruction files.

## Where to work

- [backend/CLAUDE.md](backend/CLAUDE.md): backend boundaries and scientific invariants.
- [frontend/CLAUDE.md](frontend/CLAUDE.md): frontend conventions.
- [etl/CLAUDE.md](etl/CLAUDE.md): data pipeline conventions; consult module-specific instructions when relevant.
- [docs/backend.md](docs/backend.md), [docs/database.md](docs/database.md), [docs/frontend.md](docs/frontend.md): engineering reference.
- [docs/testing.md](docs/testing.md), [docs/validation/](docs/validation/): verification and scientific evidence.
- [docs/design-system/](docs/design-system/): visual conventions, not scientific authority.

## Verification and Git

Run the relevant gates in [docs/testing.md](docs/testing.md). Report what actually ran and what could not run. Use Conventional Commits; confirm scope and message before committing or pushing.
