# Analysis contract

[`analysis.json`](analysis.json) is the canonical language-neutral JSON Schema for the pipeline's modes, stage states, parameter definitions, limits and display/source metadata.

- The backend reads it through [app/contracts.py](../../backend/app/contracts.py). The checked-in [packaged copy](../../backend/app/generated/analysis_contract.json) is the fallback when the monorepo path is unavailable (for example, an isolated service deployment). Keep the copy identical to the canonical file.
- The frontend imports the canonical file in [src/contract/index.ts](../../frontend/src/contract/index.ts) and uses the label helpers in the same directory.
- The database mode constraint is checked against the contract by [test_contract_agreement.py](../../backend/tests/test_contract_agreement.py). Contract tests also check schema validity and selected defaults/bounds.

When changing the contract, review both readers, any matching database constraints and the scientific meaning of the change. Update the packaged copy, regenerate OpenAPI and frontend API artifacts as needed, and run the gates in [testing](../../docs/testing.md). The current OpenAPI drift script checks the generated OpenAPI/client output, not the packaged JSON copy directly.
