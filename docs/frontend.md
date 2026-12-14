# Frontend architecture

The React application presents Herbaflow's eight-stage network-pharmacology workflow. The backend owns scientific calculations and run transitions; the frontend handles input, interaction, interpretation and visualization.

## Technology and organization

| Technology | Purpose |
| --- | --- |
| React 19, TypeScript, Vite 6 | Application and build tooling |
| TanStack Router | File-based routing |
| TanStack Query | Backend state, polling and mutations |
| TanStack Table | Sortable/filterable result tables |
| React Hook Form, Zod | Setup and input validation |
| Tailwind CSS 4, Radix/shadcn-style primitives | Theme and reusable controls |
| Plotly, Cytoscape/fCoSE | Statistical charts and interactive networks |

All dependency versions are defined in [package.json](../frontend/package.json) and the pnpm lockfile.

| Location under `frontend/src/` | Responsibility |
| --- | --- |
| `main.tsx`, `router.tsx` | Application initialization and router |
| `routes/` | Landing, about, setup and analysis routes |
| `components/SetupView.tsx` | Analysis setup and advanced parameters |
| `components/RunStageContent.tsx` | Selects a stage, inputs or final-results view |
| `components/stages/` | Per-stage results, checkpoints and editing controls |
| `components/charts/`, `components/ui/` | Shared visualizations and UI primitives |
| `hooks/`, `lib/` | Server-state hooks and reusable helpers |
| `api/`, `contract/` | Generated API client and shared contract consumption |
| `features/landing/`, `index.css` | Landing experience, visual tokens and component styles |

The generated API client comes from `backend/openapi.json`. Regenerate with `pnpm gen:api` after changing the backend schema. Stage-specific display structures may refine the backend's generic stage-results object; do not redefine generated transport types unnecessarily.

## Setup and navigation

The setup form selects plant-side and disease-side inputs independently. The supported modes and their limits come from the shared analysis contract.

| Input | Effect |
| --- | --- |
| Catalog plants | Stage 1 collects compounds for selected plant IDs. |
| Manual compounds | Validated compound IDs prefill Stage 1; screening and target collection still run. |
| Manual targets | Validated human target IDs prefill Stage 3; Stages 1 and 2 do not apply. |
| Catalog disease | Stage 4 reads the seeded disease associations. |
| Manual disease targets | Validated target IDs prefill Stage 4 without a catalog disease. |

Manual labels describe the user's input and do not establish canonical plant/disease identity. Manual compound and target validation uses the backend resolution endpoints. The setup page submits through the generated `createAnalysis` client.

`AnalysisGate` is the analysis entry point. The run layout uses a browser-local active run ID (`lib/activeRun.ts`) to resume a run; it is not a server-side per-user lock. Invalid cached IDs are discarded. The run index navigates to the furthest reached stage, while `stageRoutes.ts` maps the stage slugs.

## Execution and editing

- Guided mode pauses at checkpoints; approval uses the generated `advanceAnalysis` client. Auto mode executes the applicable stages without those approvals.
- `useAnalysisStatus` polls once per second until the run is complete or failed. The backend remains the authority on progression and validity.
- `StageView` presents running, failed and stale states. Not-applicable stages are distinct from empty results; user-provided entity stages are labeled as such.
- `ParamPanel` and `useParamRedo` support parameter changes and explicit reset/rerun. The contract distinguishes enforced bounds from recommendations.
- Stages 1, 3 and 4 allow entity editing through `useStageEntityEdit`. Removing a row is optimistic, with rollback on failure; additions use validated entities. Edits mark downstream results stale rather than silently recomputing them. `useResetFrom` performs the explicit rerun.
- Shared entity-add and minimum/cap helpers prevent impossible edits in the interface. Backend validation is still required.

See [backend architecture](backend.md) for the actual entry-mode matrix, scientific algorithms and lifecycle rules.

## Result views

| Stage | Main presentation |
| --- | --- |
| 1 | Compound collection with identity and source information; add/remove controls. |
| 2 | Passed/filtered ADME results, descriptor values and screening outcomes. |
| 3 | Human protein identifiers, measured evidence and per-compound coverage; manual target addition and SwissTargetPrediction import. |
| 4 | Disease-associated targets and available association scores; manual additions remain distinguishable. |
| 5 | Interactive Venn diagram, set sizes and overlapping targets; compound context where applicable. |
| 6 | Interactive Cytoscape PPI graph, network counts and target information. |
| 7 | MCC-ranked hub table and tabbed Plotly centrality charts; other centralities are descriptive, not a new ranking. |
| 8 | Enrichment term table and Plotly dot plots grouped by annotation source. |

The SwissTargetPrediction dialog is a paste/import workflow, not an in-app docking or prediction engine. It parses external results (`lib/stp.ts`), resolves accessions and sends the run-scoped edit through the existing Stage-3 path.

For the Stage-8 interactive plot, `lib/enrichmentBubble.ts` selects up to 20 terms per source by adjusted p-value. Horizontal position and color encode negative log10 p-value, and marker area encodes intersection gene count. A floor of 1e-300 is applied for plotting, not to change statistical results. Interactive and server-rendered figure encodings need not be identical.

`NetworkGraph` is reused for PPI and compound-target-pathway networks. Callers supply the elements, stylesheet and optional layout; the wrapper owns Cytoscape interactions and PNG export. Styles are resolved from theme tokens and reapplied on changes.

## Exports and final results

Individual stage tables provide CSV downloads. The completed-run `FinalView` requests the backend C-T-P graph when the run has compounds, then renders available nodes and edges through Cytoscape. The graph is not independently inferred by the frontend.

`DownloadResults` exposes the report, stage bundle and all-results bundle on completed runs. The network bundle additionally requires compounds, overlap and enriched pathways. `lib/exportUrl.ts` builds artifact URLs from the same backend base URL used by the generated client; `lib/download.ts` handles blob downloads and error feedback. Publication figures and CSV bundles are built by the backend; interactive charts have separate PNG controls.

See [C-T-P network](ctp-network.md) and [backend architecture](backend.md) for scientific interpretation and artifact generation.

## Maintenance

`index.css` owns the actual application theme and component recipes. The [design system](design-system/) is the visual reference, not a second runtime stylesheet. Follow [frontend instructions](../frontend/CLAUDE.md) for token, codegen and component conventions.

Run the frontend gates and manual browser checks in [testing.md](testing.md). Use measured profiling before claiming performance improvements; the code contains deliberate rendering and caching choices, but no universal latency or frame-rate guarantee.
