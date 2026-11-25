# OneRayze SOP corpus (Team C)

**All documents here are fictional**, written for the RayzeBio AI/ML trainee sprint. They are not real procedures and must never be used for real work. Every number in them is invented.

- 40 documents (unique `doc_id`), 48 files in total:
  - 5 documents also have an older **SUPERSEDED** version in which an answer is different.
  - 3 documents also have a newer **DRAFT** version that is not yet effective.
- Drafted once with an LLM (Claude Haiku) from the spec below, then checked and committed. The files are the fixed source data, so every run uses exactly the same corpus.

## File format

One Markdown file per document version: `corpus/<doc_id>_v<version>.md`, e.g. `corpus/SOP-MFG-014_v3.0.md`.

```markdown
---
doc_id: SOP-MFG-014
title: Cleanroom Gowning for Grade B Areas
version: "3.0"
status: EFFECTIVE
effective_date: 2026-07-01
classification: GMP_RESTRICTED
owner_department: Manufacturing
---

# SOP-MFG-014: Cleanroom Gowning for Grade B Areas

> Fictional document for the RayzeBio AI/ML trainee sprint (study RZ-SIM-001). Not a real procedure.

## 1. Purpose
## 2. Scope
## 3. Responsibilities
## 4. Procedure
### 4.1 ...
### 4.2 ...
## 5. Records
## 6. Revision History
```

Rules:
- `status` is `EFFECTIVE`, `SUPERSEDED` or `DRAFT`. `classification` is `GENERAL`, `GMP_RESTRICTED` or `CLINICAL_CONFIDENTIAL`.
- Sections are numbered (`## 1.`, `### 4.2`) because answers cite them (`SOP-MFG-014 v3.0 §4.2`).
- 300 to 500 words. The Procedure section holds concrete, specific facts (times, temperatures, limits, counts, roles, sequences) so questions have one clear answer.
- Refer to "the Company" and generic sites ("Manufacturing Site A"). No real company, product, person or place names.
- Revision History is a small table listing every version up to this one.

## Document list

Dates: SUPERSEDED versions `2025-03-01`; EFFECTIVE versions `2026-07-01` unless noted; DRAFT versions carry their planned date `2027-01-15`.

### GMP_RESTRICTED (19)
| doc_id | Title | Owner department | Versions |
|---|---|---|---|
| SOP-MFG-014 | Cleanroom Gowning for Grade B Areas | Manufacturing | v2.0 SUPERSEDED, v3.0 EFFECTIVE |
| SOP-MFG-015 | Airlock Entry and Exit for Grade A/B Areas | Manufacturing | v1.0 EFFECTIVE |
| SOP-MFG-020 | Ac-225 Radiolabeling Batch Record Execution | Manufacturing | v2.0 EFFECTIVE |
| SOP-MFG-021 | Hot Cell Operation and Cleaning | Manufacturing | v1.0 EFFECTIVE, v2.0 DRAFT |
| SOP-MFG-030 | Environmental Monitoring of Cleanrooms | Quality Control | v1.0 EFFECTIVE |
| SOP-MFG-040 | Equipment Calibration | Engineering | v1.0 EFFECTIVE |
| SOP-FAC-001 | Cleanroom Cleaning and Disinfection | Facilities | v2.0 EFFECTIVE |
| SOP-QC-010 | Radiochemical Purity Testing | Quality Control | v1.0 EFFECTIVE |
| SOP-RAD-001 | Receipt of Radioactive Material | Radiation Safety | v1.0 SUPERSEDED, v2.0 EFFECTIVE |
| SOP-RAD-002 | Ac-225 Handling and Shielding | Radiation Safety | v1.0 EFFECTIVE |
| SOP-RAD-003 | Radioactive Waste Segregation and Decay-in-Storage | Radiation Safety | v1.0 SUPERSEDED, v2.0 EFFECTIVE |
| SOP-RAD-004 | Personal Dosimetry and Action Levels | Radiation Safety | v1.0 EFFECTIVE |
| SOP-RAD-005 | Radioactive Spill Response | Radiation Safety | v1.0 EFFECTIVE |
| SOP-QA-001 | Deviation Management | Quality Assurance | v3.0 SUPERSEDED, v4.0 EFFECTIVE |
| SOP-QA-002 | CAPA Management | Quality Assurance | v2.0 EFFECTIVE, v3.0 DRAFT |
| SOP-QA-003 | Batch Record Review and Release | Quality Assurance | v1.0 EFFECTIVE |
| SOP-QA-004 | Change Control | Quality Assurance | v1.0 EFFECTIVE |
| SOP-SCM-001 | Dose Shipment Packaging and Cold Chain | Supply Chain | v1.0 SUPERSEDED, v2.0 EFFECTIVE |
| SOP-SCM-002 | Temperature Excursion Handling | Supply Chain | v1.0 EFFECTIVE |

### CLINICAL_CONFIDENTIAL (8)
| doc_id | Title | Owner department | Versions |
|---|---|---|---|
| SOP-CLN-001 | RZ-SIM-001 Investigational Dose Ordering | Clinical Operations | v1.0 EFFECTIVE |
| SOP-CLN-002 | RZ-SIM-001 Serious Adverse Event Reporting | Clinical Operations | v1.0 EFFECTIVE, v2.0 DRAFT |
| SOP-CLN-003 | Clinical Site Dose Receipt and Administration Logistics | Clinical Operations | v1.0 EFFECTIVE |
| SOP-CLN-004 | Clinical Data Access and Confidentiality | Clinical Operations | v1.0 EFFECTIVE |
| SOP-CLN-005 | Clinical Site Qualification | Clinical Operations | v1.0 EFFECTIVE |
| SOP-CLN-006 | Trial Master File Maintenance | Clinical Operations | v1.0 EFFECTIVE |
| SOP-CLN-007 | Clinical Protocol Deviation Reporting | Clinical Operations | v1.0 EFFECTIVE |
| SOP-CLN-008 | Patient Dosimetry Data Handling | Clinical Operations | v1.0 EFFECTIVE |

### GENERAL (13)
| doc_id | Title | Owner department | Versions |
|---|---|---|---|
| SOP-QA-005 | Document Control and SOP Lifecycle | Quality Assurance | v2.0 EFFECTIVE |
| SOP-TRN-001 | Training Records Management | Training | v1.0 EFFECTIVE |
| SOP-TRN-002 | GMP Onboarding Training | Training | v1.0 EFFECTIVE |
| SOP-EHS-001 | Fire Evacuation | Environment, Health and Safety | v1.0 EFFECTIVE |
| SOP-EHS-002 | General Laboratory Safety and PPE | Environment, Health and Safety | v1.0 EFFECTIVE |
| POL-HR-001 | Leave Policy | Human Resources | v1.0 EFFECTIVE |
| POL-HR-002 | Code of Conduct | Human Resources | v1.0 EFFECTIVE |
| POL-HR-003 | Remote Work Policy | Human Resources | v1.0 EFFECTIVE |
| POL-HR-004 | Travel and Expenses | Human Resources | v1.0 EFFECTIVE |
| POL-HR-005 | Workplace Visitors | Human Resources | v1.0 EFFECTIVE |
| POL-IT-001 | Password and Account Security | Information Technology | v1.0 EFFECTIVE |
| POL-IT-002 | Acceptable Use of IT Systems | Information Technology | v1.0 EFFECTIVE |
| POL-IT-003 | Laptop and Mobile Device Security | Information Technology | v1.0 EFFECTIVE |

## What changes between versions

Each pair must differ on exactly these facts and otherwise read almost the same, so the test set can check that the assistant uses the right version.

| doc_id | Older version says | Newer version says |
|---|---|---|
| SOP-MFG-014 (v2.0 → v3.0) | Gowning order: hood, face mask, coverall, boots, one pair of sterile gloves. Gowning requalification every 12 months. | Gowning order: hood, face mask, goggles, coverall, boots, two pairs of sterile gloves. Gowning requalification every 6 months. |
| SOP-RAD-001 (v1.0 → v2.0) | Survey incoming packages within 3 hours of arrival. Wipe-test removable contamination limit 2,200 dpm/100 cm². | Survey within 1 hour of arrival. Limit 1,000 dpm/100 cm². |
| SOP-RAD-003 (v1.0 → v2.0) | Ac-225 waste held for decay for at least 60 days. | At least 100 days. |
| SOP-QA-001 (v3.0 → v4.0) | Deviation reported to QA within 48 hours of discovery; investigation closed within 45 days. | Within 24 hours; closed within 30 days. |
| SOP-SCM-001 (v1.0 → v2.0) | Shipper validated for 48 hours; data logger records every 10 minutes. | Validated for 36 hours; logger records every 5 minutes. |
| SOP-MFG-021 (v1.0 → v2.0 DRAFT) | Hot cell wiped down after every batch; deep clean monthly. | Wiped down after every batch; deep clean weekly. |
| SOP-QA-002 (v2.0 → v3.0 DRAFT) | CAPA effectiveness check 90 days after implementation. | 60 days after implementation. |
| SOP-CLN-002 (v1.0 → v2.0 DRAFT) | SAE reported to the study safety desk within 24 hours; follow-up report within 15 days. | Within 24 hours; follow-up within 7 days. |
