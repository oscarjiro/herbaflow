# Security

Herbaflow is a public, account-free research application. This guide describes the checked-in controls and the remaining design limitations. It is not a certification, penetration-test report or verification of the current deployment.

## Threat model and limits

There are no accounts, sessions or per-user ownership of analysis runs. Reachable API endpoints allow callers to create, list, inspect, edit and delete runs. A cached browser run ID is a navigation convenience, not an authorization credential. Do not submit private research, personal information or confidential labels.

The design trades authentication complexity for public access with request limits, input validation, error handling and a separate database boundary. Reassess that trade-off before opening the tool to sensitive or high-volume research.

## Implemented controls

| Control | Implementation | Scope and limitations |
| --- | --- | --- |
| CORS | `backend/app/main.py`, `config.py` | Explicit allowed origins; methods and headers are allowed for those origins. CORS restricts browser access to responses, not direct API clients. |
| Response headers | `app/security.py`, `SecurityHeadersMiddleware` | nosniff, no-referrer, DENY and CSP frame-ancestors none on responses passing through the middleware. The document-level frontend CSP is a separate serving-layer concern. |
| Body size | `PayloadSizeLimitMiddleware` | Rejects declared Content-Length above the configured cap (413). Does not count streamed bytes; missing or malformed length needs a host/proxy guard. |
| Rate limits | SlowAPI in `app/security.py` and route decorators | Per-IP budgets and 429 problem response with Retry-After. Default in-process storage does not guarantee a global budget across instances. Trust forwarded IPs only from known proxies. |
| Database queries | SQLAlchemy repositories and parameter binding | Values are bound rather than interpolated into application queries. The ETL loader is a separate, privileged write path. |
| Input validation | Pydantic, shared contract and service/engine validators | Types, allowed values, applicable modes, caps, identity resolution and run-state checks. See coverage below. |
| Error responses | `app/errors.py` | RFC 9457 problem responses; sanitized unexpected 500 response and mapped database 503 errors. Host-level errors are outside this mapping. |
| Artifact filenames | `app/routers/export.py`, `app/services/export.py` | The filename selects an assembled artifact, not a filesystem path. Unknown or absent artifacts return 404. |
| Browser output | React escaping and `frontend/eslint.config.js` | Lint prohibits dangerouslySetInnerHTML in application JSX. Generated/vendored files are excluded from lint; this is not a guarantee against all XSS. |
| Database access | Migrations and platform configuration | Intended RLS posture is deny-by-default for anonymous access. Verify the actual roles, RLS policies and Data API setting; RLS does not provide ownership checks for the privileged backend API. |
| Logging | `app/logging_config.py` and error handlers | Single application logger hierarchy; operational events and failures. Rejected input values and exception details can appear in server logs, so restrict access and retention. |

### Configuration

The environment-backed `backend/app/config.py` is authoritative for defaults. Key settings:

| Setting | Checked-in default |
| --- | --- |
| `MAX_REQUEST_BYTES` | 1,048,576 bytes |
| `RATE_LIMIT_ENABLED` | true |
| `RATE_LIMIT_DEFAULT` | 120/minute |
| `RATE_LIMIT_CREATE` | 5/minute |
| `RATE_LIMIT_VALIDATE` | 20/minute |
| `CORS_ORIGINS` | Local development and the configured Herbaflow Vercel origin |

Credentials belong in environment variables or a local ignored `.env`, not in source or frontend configuration. The backend uses a PostgreSQL connection; the browser should not receive its database credentials.

## Input-validation coverage

The shared analysis contract defines pipeline parameter bounds and entity limits; Python schemas and services apply them. The following is a source-level map, not a claim that every malformed-input case has been tested.

| Surface | Main checks | Source |
| --- | --- | --- |
| `POST /analyses` | UUID types, closed mode vocabularies, applicable inputs, entity existence and caps, manual labels (200 chars), validated parameter overrides | `app/schemas/analysis.py`, `app/services/analysis.py` |
| `POST /compounds/validate` | SMILES/InChIKey classification, structural parsing, deterministic deduplication, database/PubChem resolution and failure reasons | `app/schemas/compound.py`, `app/services/input_validation.py` |
| `POST /targets/validate` | Gene-symbol/accession classification, human UniProt resolution, ambiguity handling and failure reasons | `app/schemas/target.py`, `app/services/input_validation.py` |
| `POST /analyses/{id}/reset-from/{stage}` | Run/stage applicability, type checks, bounds and enums, explicit reset semantics | `app/pipeline/engine.py`, `app/routers/analyses.py` |
| `POST /analyses/{id}/stages/{stage}/edit` | Stages 1/3/4 only, settled run, existing IDs, cap and nonempty result checks; Stage-3-only STP compound/target link requirements | `app/services/analysis.py` |
| `GET /analyses/{id}/export/{filename}` | UUID, completed-run requirement, assembled artifact allow-list | `app/routers/export.py`, `app/services/export.py` |

Create-time and redo-time overrides share `engine.validate_overrides`. The validator distinguishes hard limits from advisory recommendations; it checks unknown keys, boolean/string/numeric/array types, numeric bounds, and both string and numeric enums (including STRING confidence tiers). Array item types, allowed values and minimum size are checked where declared.

Manual validation deduplicates distinct identities and returns resolved records alongside failed-input information. Empty tokens can be skipped. Identity resolution is not a claim of biological efficacy. The unresolved connectivity-aware lookup limitation is tracked in [issue #11](https://github.com/oscarjiro/herbaflow/issues/11).

STP imports are run-scoped edits, not new measured canonical associations. See [backend architecture](backend.md) for provenance and stage dependencies.

## OWASP review

This is a compact engineering reference to the original thesis-era OWASP Top 10:2025 design review. The actual deployment requires independent verification.

| Risk | Current mitigation or limitation |
| --- | --- |
| A01 Broken Access Control | No account-level ownership by design; database RLS is a separate boundary. Do not use for private inputs. |
| A02 Security Misconfiguration | Environment configuration, CORS, headers and request caps; confirm live proxy, frontend CSP, RLS and Data API settings. |
| A03 Software Supply Chain Failures | Backend/frontend lockfiles and CI; no dedicated dependency vulnerability audit in the checked-in workflow. ETL dependency management is separate. |
| A04 Cryptographic Failures | No application login or password storage; database and hosting transport/credential controls must be verified. |
| A05 Injection | Bound application query values, validated inputs, React escaping, filename allow-list and JSX lint. |
| A06 Insecure Design | Known scientific-provider integrations and explicit state transitions; public access, request budgets and deployment concurrency remain design considerations. |
| A07 Authentication Failures | No login mechanism; conventional account/session bugs are not the main threat, but there is also no authenticated ownership. |
| A08 Software or Data Integrity Failures | Versioned migrations, deterministic identity, lockfiles and contract/codegen tests; no claim of external dataset authenticity or reproducibility from these controls alone. |
| A09 Security Logging and Alerting Failures | Application logs; no checked-in automated alerting. Avoid exposing raw rejected input or credentials through exception/log handling. |
| A10 Mishandling of Exceptional Conditions | Explicit errors and provider-specific degraded/failure behavior. Verify recovery paths and resource limits under actual deployment conditions. |

## Verification and deployment checklist

Run the commands in [testing](testing.md). Relevant tests under `backend/tests/` include:

- `test_security_headers.py`, `test_security_middleware.py`, `test_rate_limit_endpoints.py`, `test_security_settings.py`, `test_security_config.py`.
- `test_security_error_message.py`, `test_errors.py`, `integration/test_sql_injection.py`.
- `test_export.py`, `integration/test_export.py` and `integration/test_export_noncompound.py`.

The frontend has a lint-regression test and component/API-mock tests. No current full security test run is claimed.

Before making the public deployment available, verify the intended database roles and RLS policies, Data API setting, trusted proxy handling, request-size enforcement for all transfer modes, TLS, document-level CSP, dependency risks, log access/retention, and resource consumption during large analyses and exports. See [observability](observability.md) for the startup-recovery assumption. Do not perform destructive tests against production.

## Standards and references

- OWASP Top 10:2025 and OWASP Cheat Sheet Series (Input Validation, SQL Injection Prevention, XSS Prevention, Denial of Service, Logging, Content Security Policy and Secure Headers).
- RFC 9457, Problem Details for HTTP APIs.
- SlowAPI documentation.
- Supabase Row Level Security and Securing Your API documentation.

The original thesis reference list and validation artifacts remain separate from this maintenance guide.
