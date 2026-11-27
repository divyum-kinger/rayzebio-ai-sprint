# Compound Registrar: audit-entry requirements

**Status: DRAFT for the contract freeze.** The service runs in a regulated (GxP) environment, so it must keep an audit trail. Audit records are **internal**: they are not part of `contracts/compound.schema.json`. This page records the requirement so the contract, the API tests and the service implementation agree.

| Label | Meaning |
|---|---|
| **Confirmed** | Stated by the PM sprint brief. |
| **Proposed** | Team A choice that needs Kauseyo's approval. |
| **Open** | Not defined by the brief; needs a decision. |

## 1. Confirmed requirements

| # | Requirement | Source |
|---|---|---|
| 1 | Any action that creates or changes a record writes an audit entry containing **who, what, when, old value, new value and reason**. | Brief, shared standards (Audit trail) |
| 2 | Audit entries are **never updated or deleted**. | Brief, shared standards |
| 3 | Write an audit entry for **every registration**. | Brief, Team A scope 6 |
| 4 | Write an audit entry for **every admin override** of a duplicate decision. | Brief, Team A scope 6 |
| 5 | Only `REGISTRAR_ADMIN` can override, and the override needs a **reason**. | Brief, Team A roles |

## 2. Position in the contract (proposed)

- Audit records are not returned by any endpoint, and the brief defines no audit endpoint. The contract adds none.
- What the API does return is enough to correlate an entry with a request: `meta.request_id`, `registration_id`, `form_id`, `decision`, and `override.reason` when an override was applied.
- Storage, table layout, retention and any audit query interface are outside this contract.

## 3. What an entry should contain (proposed)

The brief names the six content items. How each is filled for Team A is proposed.

| Item | Registration (`NEW_PARENT`, `NEW_SALT_FORM`, `NEW_LABELLED_FORM`) | Admin override |
|---|---|---|
| **Who** | Authenticated user and role from the JWT | Authenticated user (`REGISTRAR_ADMIN`) |
| **What** | Action (registration or override), decision, `registration_id`, `form_id` | Action (override), the decision that was overridden, `registration_id`, `form_id` |
| **When** | UTC timestamp of the write | UTC timestamp of the write |
| **Old value** | None: a new record is created | The result the registrar would have returned without the override |
| **New value** | The new record: identity components and the submitted structure | The record the override produced |
| **Reason** | The `reason` text of the decision | The mandatory `override.reason` |
| **Request ID** | `X-Request-ID` echoed in `meta.request_id` | Same |

The build plan also lists actor, timestamp, request ID, decision, target record and override reason. Which JWT claim identifies the user is not specified yet.

## 4. Behaviour

Proposed:

1. The audit entry is written together with the record, so a registration or override cannot succeed without its audit entry. If the audit write fails, the request fails and no record is created.
2. The service offers no way to update or delete an audit entry.
3. `POST /validate` changes nothing and writes no audit entry.
4. Audit content follows the shared logging rule: no secrets and no unnecessary payloads in logs.

## 5. Open points for Kauseyo

| # | Question | Proposed answer |
|---|---|---|
| 1 | Are `DUPLICATE` and `REJECTED` results audited? The brief says "every registration", and neither creates a record. | Not audited by this requirement. Revisit if the platform wants an attempt log. |
| 2 | What does an admin override produce, and what are its old and new values? The brief does not define the override beyond "override a duplicate decision with a reason". | **Implemented as a proposal, pending lead confirmation:** an override of a `DUPLICATE` is an acknowledgement. Same IDs, no new record, action `OVERRIDE`; old value = the result without the override, new value = the acknowledged result with the override echoed, reason = the admin's reason. An override on any other decision returns 422 and writes nothing. |
| 3 | Is a refused override (403) audited? | Not by this requirement. Security logging is separate. |
| 4 | Which JWT claim identifies "who"? | To be agreed with the platform and the other teams. |
| 5 | Is the audit store shared platform infrastructure or local to the service? | Local for the sprint (SQLite, as in the build plan). |

## 6. Test expectations (proposed)

- After each `NEW_PARENT`, `NEW_SALT_FORM` and `NEW_LABELLED_FORM` registration, exactly one audit entry exists with the six content items filled.
- After an override by `REGISTRAR_ADMIN`, an audit entry exists and carries the reason. An override without a reason returns 422 and writes nothing. An override attempt by `CHEMIST` or `VIEWER` returns 403 and writes no override entry.
- `POST /validate` writes none.
- Audit entries cannot be changed or removed through the service.
