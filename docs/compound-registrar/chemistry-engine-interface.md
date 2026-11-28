# Compound Registrar: chemistry engine ↔ API interface

**Status: PROPOSED by Rohan, for Ansh to confirm.** Code: `services/compound-registrar/app/chemistry/interface.py`.

## Why

The API (Rohan) and the chemistry engine (Ansh) are built in parallel. This page fixes what the engine gives the API, so neither side reimplements the other's logic. The API never imports RDKit; the engine never touches the database.

## Part 1: `analyse` (needed now, used by `POST /validate` and `POST /register`)

```python
class ChemistryEngine(Protocol):
    version: str                                   # e.g. "rdkit-2025.09.2"
    def analyse(self, smiles: str) -> ChemistryAnalysis: ...
```

`ChemistryAnalysis` (Pydantic, built from the contract models in `app/schemas/`):

| Field | Type | Meaning |
|---|---|---|
| `submitted_smiles` | str | Exactly as received. The API never trims or edits it. |
| `valid` | bool | False for any chemically unacceptable input. |
| `parent` | `ParentStructure` or None | Neutral parent: canonical isomeric SMILES, stereochemistry, formula, MW (3 dp), heavy-atom count. |
| `form_components` | `FormComponents` or None | Metal, counterions (code → count), isotope labels. |
| `form_type` | `BASE` / `SALT` / `LABELLED` or None | Follows the per-type rules in the schema. |
| `stereo_key` | str or None | Parent key **without** stereochemistry. Same `stereo_key` + different `canonical_smiles` ⇒ stereo relatives (separate parents, flagged). |
| `warnings` | list[str] | Every removal made to derive the parent (metal, counterion, isotope). Never silent. |
| `errors` | list[`ValidationIssue`] | Rejection reasons with `RejectionReasonCode` and offending fragments. |

`valid=True` ⇒ `parent`, `form_components`, `form_type`, `stereo_key` set and `errors` empty. `valid=False` ⇒ those four are `None` and at least one error. The model enforces this.

### Rules

1. **Pure.** Same input ⇒ same output. No database, no IDs, no registry lookups.
2. **Invalid chemistry is a result, not an exception.** Return `valid=False`. An exception is treated as a bug (HTTP 500).
3. **No structure in logs.**
4. **`version`** appears in every response as `meta.model_version = compound-registrar-<service version>+<engine version>`.

## Part 1b: `SimilarityIndex` (built, used by `POST /search/similarity`)

```python
class SimilarityIndex(Protocol):
    version: str                                              # e.g. "morgan-r2-2048"
    def rebuild(self, entries: Iterable[tuple[str, str]]) -> None   # (registration_id, canonical_smiles)
    def add(self, registration_id: str, canonical_smiles: str) -> None
    def search(self, canonical_smiles: str, top_k: int) -> list[Neighbour]   # Neighbour(registration_id, canonical_smiles, tanimoto)
    def __len__(self) -> int
```

- The API fills the index from the database at startup and calls `add()` after each new parent's transaction commits. Rolled-back parents are never added.
- The API standardises the query with `analyse()` first and searches on the **parent** canonical SMILES, so a salt or labelled query finds its parent.
- `search` returns the highest Tanimoto first, ties by `registration_id`, Tanimoto rounded to 4 dp. It must be thread-safe.
- An invalid query returns 422 `INVALID_STRUCTURE`. This is the contract's similarity-only API error.
- **Mock until then:** `MockSimilarityIndex` compares SMILES text as character trigrams. It is **not** a chemical fingerprint. Its p95 is about 50 ms on 10,000 entries; Ansh's index needs to stay under 500 ms (`tests/test_similarity.py` has the latency test).

## Part 2: registry-aware pieces (to agree before Friday)

These need registry data, which the API owns. Proposal: the API looks the data up and passes it to pure functions in Ansh's code, so the decision logic stays his.

| Piece | Proposed shape | Open question |
|---|---|---|
| Decision | `decide(analysis, parent_match, stereo_relatives, existing_forms) -> Decision + reason` | Or does the API derive it directly (parent exists? identity exists? → form_type)? |
| `form_id` | UUIDv5 of the identity, as in the fixtures | Which namespace and which serialisation, so the service reproduces the fixture IDs? |
| Similarity | Built as Part 1b | Fingerprint type, radius and size (Ansh) |

## Plugging in the real engine

1. Implement a class with `version` and `analyse()` (for example in `app/chemistry/rdkit_engine/`).
2. Add `"rdkit"` to `Settings.chemistry_engine` and to `build_engine()` in `app/main.py`.
3. Run `pytest`: `tests/test_mock_engine.py` describes what the fixtures expect, so the same checks can run against the real engine.

## Mock engine (until then)

`MockChemistryEngine` replays the results recorded in the contract fixtures for the 7 structures they contain. Any other structure returns `valid=False` with a message saying the mock does not know it. It performs no chemistry and makes no chemistry decisions.
