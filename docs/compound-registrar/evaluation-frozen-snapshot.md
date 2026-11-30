# Frozen Stage 3 system: snapshot record

Written 2026-11-29, before any Stage 4 integration edit. Nothing is committed, so the code that Stage 3 evaluated exists only as the files below. This record says exactly what was preserved.

## The archive
`docs/compound-registrar/evaluation-frozen-snapshot.zip`

| | |
|---|---|
| Members | 48 files, exactly the `system_under_test.files` list of `evaluation-freeze.json` (all of `services/compound-registrar/app/`, `requirements.txt`, `requirements-dev.txt`, `contracts/compound.schema.json`) |
| Paths | relative to the repository root, same as the freeze record |
| Size | 63,674 bytes |
| SHA-256 | `e3eaaabf4442931c5de1c7b00ba564f12e389bc7d29af57f0448a7ae61e05128` |
| Built | sorted member order, fixed 1980-01-01 timestamps, deflate level 9 |

## Verification done at creation
1. The working tree matched all 48 hashes in the freeze record before archiving.
2. The finished archive was read back: its 48 members equal the freeze manifest (no extras, none missing), the zip passes its own integrity test, and every member's SHA-256 equals the hash recorded in the freeze record.

To check it again, hash each member of the zip and compare with `system_under_test.files` in the freeze record. To reproduce Stage 3, extract the archive over a copy of the repository (the evaluation scripts, tests and data are separate, see below), then run the commands in `evaluation-report.md` (Reproduce).

## Other Stage 3 material preserved unchanged
| Item | Where | SHA-256 or digest |
|---|---|---|
| Freeze record | `docs/compound-registrar/evaluation-freeze.json` | `8210a728aefee82927bf0cf66c3aafd09c5f1de3d8980aaed12c2ab231312cf1` |
| Evaluation report | `docs/compound-registrar/evaluation-report.md` | `7797702ef68a0a293b850917a4848b62490d77e84c19f5a181c829866e2b3c6f` |
| Raw results | `docs/compound-registrar/evaluation-results/` | 50 files (markdown and JSON); digest of the sorted `name:sha256` lines (joined by newlines): `a180ece2e7427fda10caff7b1f05f6f5b9495beb05c3ffc6af1c0f5ea0651f2c` |

The 12 evaluation scripts (`services/compound-registrar/scripts/`) are recorded in the freeze record as informational hashes. They are not in the archive (the archive holds only the system under test, as agreed) and all 12 still match the freeze record.

## What changes after this point
Stage 4 edits to `app/config.py`, `app/main.py` and similar files will change system-under-test hashes. From then on the evaluation scripts will refuse `--split eval` and `--split all` against the live tree, which is the intended behaviour: a rerun would no longer be the frozen system. Results produced after integration are post-evaluation integration results and are never part of the Stage 3 numbers.
