# Disease ETL

See [README.md](README.md) for the method and operations.

- Treat the curated seed CSV as source data. Prefer its ontology IDs; use optional OLS4 lookup only according to settings.
- Preserve nested source provenance, configured validation thresholds and deterministic disease IDs.
- Check downstream disease-target mappings after changes to canonical keys, disease IDs or ontology mappings. Do not regenerate data just to edit documentation.
