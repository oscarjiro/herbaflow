# Testing and validation

Herbaflow has ordinary engineering regression tests and separate scientific acceptance tests. Passing one does not prove the other. Commands below reflect the checked-in tooling, not a claim that the latest run passed.

| Scope | Tool and location |
| --- | --- |
| Backend unit/regression | pytest, `backend/tests/` and `backend/tests/unit/` |
| Backend integration | pytest + PostgreSQL 16 testcontainers, `backend/tests/integration/` |
| Scientific replay | opt-in pytest tests, `backend/tests/scientific/` |
| Frontend | Vitest, React Testing Library, MSW, colocated tests and `frontend/tests/` |
| ETL | pytest, `etl/tests/` |
| API contract | `scripts/check_codegen_drift.py` |

## Commands

Backend (from `backend/`, with uv and Python 3.12+):

```bash
uv sync
uv run ruff check .
uv run black --check .
uv run mypy app
uv run pytest
uv run pytest --ignore=tests/integration --ignore=tests/scientific
```

The default pytest configuration excludes scientific tests. Integration tests need Docker; they apply selected migrations to temporary PostgreSQL, not the live Supabase project. The migration-list regression test requires every migration to be accounted for in the integration fixture's apply/skip lists. The path-based exclusions above avoid relying on every integration test having a marker. For a focused unit run, pass the relevant test file or directory; tests are not all under `tests/unit/`.

Frontend (from `frontend/`, with pnpm):

```bash
pnpm install --frozen-lockfile
pnpm lint
pnpm format:check
pnpm typecheck
pnpm test
pnpm build
```

ETL (from root, after activating the ETL virtual environment):

```bash
python -m pytest etl/tests/
```

The root `ruff.toml` provides a narrower Python 3.11 F/I ruleset for repository-level Python checks, distinct from the backend's Python 3.12 Ruff/Black configuration in `backend/pyproject.toml`. With Ruff installed, use `ruff check --config ruff.toml etl/` for a focused ETL lint check. Neither this ETL lint command nor the ETL pytest suite is currently an explicit CI/pre-commit gate. Do not assume these checks pass without running them.

Shared (from root, after installing backend and frontend dependencies):

```bash
python scripts/check_codegen_drift.py
```

The drift script regenerates `backend/openapi.json` and the frontend API client, then checks their Git diff. The script also checks that the packaged backend analysis contract matches `shared/contracts/analysis.json` byte for byte. Commit generator outputs together when the contract changes. The CI workflow runs backend and frontend checks plus codegen drift; it does not run the ETL suite or opt-in scientific tests. Coverage reporting requires additional coverage tooling; the current manifests do not declare pytest-cov or a Vitest coverage provider.

## Test design

- Keep unit tests focused on pure stage math, validation, state transitions and edge cases; use injected doubles for external services.
- Integration fixtures use real PostgreSQL. Do not rely on a production database or assume an in-memory SQLite fixture.
- Frontend tests use TanStack Router; reuse `frontend/tests/renderWithRouter.tsx`, MSW handlers, and the existing test setup. Mock Cytoscape where jsdom lacks canvas rendering.
- Test valid, rejected, empty, degraded and stale states separately. For scientific code, protect identity, provenance, target-set semantics and numerical results.
- No automated browser E2E suite is committed. Exercise the running frontend/backend manually for complete user journeys, export delivery and chart appearance. The production build command is separate from the current frontend CI steps.

## Scientific regression

From `backend/`:

```bash
uv run pytest tests/scientific/ -m scientific -v
```

These tests seed a disposable PostgreSQL database using captured data and replay recorded external responses. The GD-1 Curcumin/colorectal-cancer test exercises the pipeline with captured fixtures; its guards prevent live Stage-3 client use. GD-2 tests replay unpublished reference data and skip when their intentionally untracked fixtures are absent. See the fixture support and replay modules for the exact assertions and substitutions.

This is deterministic regression against captured data, not a fresh live-provider validation. Use separate controlled live runs when checking provider changes or reproducing published studies. Preserve fixture provenance and compare the documented research results in [validation](validation/); don't regenerate expected values just to make a test pass.

## Current limitations

The most recent recorded CI jobs failed before executing test steps (account-wide GitHub Actions problem, deferred; [issue #15](https://github.com/oscarjiro/herbaflow/issues/15)); Supabase Preview also reported migration history drift ([#16](https://github.com/oscarjiro/herbaflow/issues/16)). Verify a fresh run before calling the gates green. Scientific behavior is summarized in [backend architecture](backend.md); this guide owns test execution and verification, not a duplicate specification of each stage.
