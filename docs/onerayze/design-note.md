# Design note: OneRayze knowledge assistant (Team C)

Status: DRAFT, 25 Nov 2026. Items marked (A) are assumptions waiting on the developers' answers.
Guiding rule: the simplest design that meets the brief.

## 1. Business objective
Staff must follow the **current effective** version of each SOP. Today they search several systems or use old printouts. The assistant answers questions from controlled documents, cites where each answer comes from, and never shows anyone a document they may not see.

All data is fictional (study ID `RZ-SIM-001`).

## 2. User story
As a manufacturing technician, I want to ask "what is the gowning sequence for the Grade B area?" and get the answer from the current effective SOP, with SOP number and section, so I don't search five systems or use an outdated printout.

## 3. Actors
| Role | Can read | Can also |
|---|---|---|
| EMPLOYEE | GENERAL | |
| MANUFACTURING | GENERAL, GMP_RESTRICTED | |
| CLINICAL | GENERAL, CLINICAL_CONFIDENTIAL | |
| QA | everything, incl. SUPERSEDED and DRAFT on request | ingest and retire documents |

The OneRayze backend calls our API with the user's JWT.

## 4. Assumptions
- A user can have several roles (PM, 25 Nov). The JWT carries a `roles` list; a single `role` claim counts as a list of one. The user may read the union of their roles' classifications; an unknown role grants nothing.
- A question about a document the user can't open gets the same "not found" as an unanswerable one, so nothing leaks (A).
- QA sees superseded and draft versions only with `include_history: true` (A).
- An LLM may write the answers; external API or local model is still open (A).

## 5. Approach
1. **Store:** each document is one Markdown file in `data/onerayze/` with its metadata at the top (doc_id, version, status, effective_date, classification, owner_department). Loaded into memory at start-up.
2. **Chunk:** one chunk per numbered section, so every chunk already carries its citation (`SOP-MFG-014 v3.0 §5.2`). The `Revision History` section is not indexed: it lists old values (e.g. "48 hours") that the document no longer uses, and searching it could cite an outdated answer from an EFFECTIVE document.
3. **Filter, then search:** drop every chunk the caller may not see (classification not in the union of the caller's roles, and anything not EFFECTIVE unless QA asked for history). Search the rest with keyword (BM25) plus embedding scores added together. Hidden chunks are never searched, so they can't leak.
4. **Answer:** if the best score is too low, say "not found". Otherwise:
   - **Baseline:** return the top sections with their citations. No LLM.
   - **Final:** an LLM writes the answer from the top sections only, citing each claim.
5. **Audit:** every ingest or retire appends one line to an audit file (who, what, when, old, new, reason). Never edited.
6. **API:** the four endpoints in the brief, plus `/health`, using the shared envelope, JWT and JSON logs.
7. **Evaluate:** run the 60-question set on baseline and final; report both against the brief's targets.

## 6. Alternatives considered
| Option | Why not |
|---|---|
| Vector database | Not needed for ~500 chunks; memory is enough. |
| Filter after search | One bug leaks restricted text. Filtering first is safer and simpler. |
| Keyword or embeddings alone | Keyword misses synonyms; embeddings miss exact IDs like "SOP-MFG-014". |

## 7. Trade-offs
- In-memory search is simple but only suits a small corpus and one instance.
- Documents are Markdown because we write them ourselves; real SOPs are usually PDF or Word, which our ingest does not read.
- LLM answers read better but can invent things; it only sees the filtered top sections and must cite them.
- A strict "not found" threshold may refuse some answerable questions; we tune it on the test set.
