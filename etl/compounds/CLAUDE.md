# Compounds ETL

Read [README.md](README.md) for the seven stages, scientific identity rules, outputs and run instructions.

- Preserve formula-corroborated identity acceptance. Prefer KNApSAcK's supported source structure; use PubChem/ChEMBL fallback only with corroboration. Never promote a name-only/formula-only guess or silently override the source structure.
- Preserve the distinction between standard InChIKey (identity) and tautomer-canonical connectivity key (cross-database matching only). The source anchor recomputes the standard key from SMILES where possible; retain discrepancy provenance.
- Compute molecular properties in `04_enrich/properties.py` during enrichment, not in separate post-patch scripts.
- Keep accepted, provisional and unresolved identities distinguishable. Rejected structural matches use the raw identity fallback; preserve the matching strategy, evidence and confidence through canonicalization and export.
- Keep raw HTTP and candidate caches separate. Increment `ENRICH_LOGIC_VERSION` when acceptance logic changes; preserve request budgets, throttling and retry behavior.
- Preserve the formula-consistency validation warning and deterministic UUID rules. Review identity and loader parity before changing structure matching or canonicalization.
- Keep curator inputs, current exports and validation artifacts intact. Never edit generated output manually or clear caches/backups merely to tidy the repository.

Use a limited Stage-4 run only in a safe working copy: it can change generated outputs. Run relevant tests and review validation manifests before accepting methodology changes.
