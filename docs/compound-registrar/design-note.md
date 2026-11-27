# Compound Registrar: design note

Team A, RayzeBio AI/ML sprint (24-30 Nov 2026). Study data and structures are public or synthetic only.

## Business objective

A medicinal chemist submits a new targeting ligand or ligand-chelator conjugate. The registrar must decide whether it is genuinely new or already registered, so that **the same molecule is never tested under two IDs and two different molecules are never merged under one ID**. It also finds the closest registered relatives.

## User story and actors

As a medicinal chemist, I want a submitted structure validated and checked against everything already registered, so that duplicates are found and distinct molecules stay distinct.

| Actor | Can |
|---|---|
| `CHEMIST` | validate, register, search, read |
| `REGISTRAR_ADMIN` | everything a chemist can, plus override a duplicate decision with a reason (acknowledged and audited; the duplicate stands) |
| `VIEWER` | search and read only |

Platform backends call the service over REST (`/api/v1/ai/compound-registrar`) with a JWT.

## Approach

Two halves behind one small interface, so each can be built and tested alone:

1. **Chemistry engine (Ansh)**: parses and standardises a SMILES with RDKit, derives the parent (strip counterions, metals and isotope labels, neutralise, canonicalise, keep stereochemistry), classifies the form (BASE, SALT, LABELLED), and computes the stereo-insensitive key. A chemically invalid structure is a normal result, never an exception. It also provides the Morgan fingerprint + Tanimoto index.
2. **Service (Rohan)**: FastAPI, Pydantic v2 contract models, SQLite via SQLAlchemy, JWT/RBAC, audit and logging. It never imports RDKit; the engine never touches the database.

Decision rules, applied by the service to the engine's output and the registry state, in one database transaction:

| Situation | Decision |
|---|---|
| Invalid structure | `REJECTED` with a reason code and message; no ID issued |
| No registered parent has this structure | `NEW_PARENT` (a stereoisomer is a new parent flagged `stereo_relative_of`) |
| Parent known, same form identity | `DUPLICATE`, existing IDs returned |
| Parent known, new salt identity | `NEW_SALT_FORM` |
| Parent known, new labelled (isotope/metal) identity | `NEW_LABELLED_FORM` |

Identity is made of normalised components (parent ID, metal element and mass number, counterion codes and counts, isotope labels), never of the submitted text. Similarity is only a retrieval signal: it ranks candidates and **never** merges anything.

Records are append-only (database triggers). The `RZ-NNNNNN` ID is issued inside the registration transaction, so a failed registration uses no number. Every accepted registration writes exactly one audit entry (who, what, when, old value, new value, reason, request ID) in the same transaction; if the audit write fails, the registration is rolled back.

**Administrative override.** A `REGISTRAR_ADMIN` can send `override: {reason}` with `/register`. Because a second record for an identical structure would break the one-molecule-one-ID rule, an override of a `DUPLICATE` is an audited acknowledgement: the same IDs are returned with the override echoed, and an `OVERRIDE` audit entry records the result without the override (old value), the acknowledged result (new value) and the admin's reason. An override on any other decision is refused with 422, and the transaction is rolled back so nothing is stored or numbered.

## Assumptions

- The radiometal representation in `radiometal-representation.md` (a separate charged ion with isotope notation, no coordination bonds, only Lu and Ac) is provisional and may change with a schema version bump.
- JWTs are HS256 with `sub`, `role` and `exp` claims, signed with the platform's dev secret.
- SQLite is acceptable for the sprint; the index lives in memory and is rebuilt from the database at startup.
- DUPLICATE and REJECTED results create no record, so they write no audit entry.

## Alternatives considered

| Alternative | Why not |
|---|---|
| Merge when Tanimoto is above a threshold | Stereoisomers and near-misses score very high; the brief requires zero wrongly merged stereoisomers |
| Use the submitted SMILES text as identity | The same molecule has many valid strings |
| One record per submission (no parent/form split) | Salts and labelled forms of one ligand would get separate IDs |
| Decisions inside the chemistry engine | The engine would need registry state; keeping it pure makes chemical rules independently testable |
| Shared database server | More moving parts than the sprint needs; SQLite behind a repository layer can be swapped later |

## Trade-offs

- In-memory index: fast and simple, but rebuilt at every start and not shared between processes.
- Registry-aware decisions live in the service, so they are testable with a fake engine, at the cost of the engine and the service agreeing on `stereo_key` and form identity.
- Strict contract validation (extra fields rejected) catches drift early but makes contract changes cost a version bump.

## Measurement

`scripts/evaluate.py` reports duplicate precision and recall, wrongly merged stereoisomers, invalid structures rejected with a reason and same-submission-same-ID on the labelled set. `scripts/benchmark_similarity.py` reports p50 and p95 latency, dataset size, build time and hardware. Targets: precision >= 0.95, recall >= 0.90, zero merged stereoisomers, 100% invalid rejected, p95 < 500 ms on 10,000 compounds.
