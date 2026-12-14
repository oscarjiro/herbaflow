# Disease-target ETL

See [README.md](README.md) for the method, run order and exports.

- Require an Open Targets cross-reference to the curated seed ontology ID. Never accept a name-only match or suppress an unresolved disease. Preserve coverage validation.
- Prefer reviewed UniProt accessions, then unreviewed accessions; preserve Ensembl fallback identity and deterministic UUID rules.
- Preserve both fetch-time score filtering/page-stop behavior and the normalization hard filter. Cached responses may not contain associations below the threshold used when fetched.
- Do not alter source identifiers or upstream disease paths without reviewing the complete downstream mapping.
