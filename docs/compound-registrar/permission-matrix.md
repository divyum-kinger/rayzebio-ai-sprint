# Compound Registrar: permission matrix

**Status: DRAFT for the contract freeze.** Each row says what is confirmed by the PM sprint brief and what is proposed and waiting for Kauseyo's approval.

| Label | Meaning |
|---|---|
| **Confirmed** | Stated by the PM sprint brief (Team A section and the shared Authentication and RBAC rules). |
| **Proposed** | Team A choice where the brief is silent or ambiguous. Needs Kauseyo's approval. |

Base path: `/api/v1/ai/compound-registrar`. Requests carry a JWT; the `role` claim is enforced on every endpoint.

## 1. Roles (from the brief)

| Role | Brief wording |
|---|---|
| `CHEMIST` | validate, register, search |
| `REGISTRAR_ADMIN` | everything, plus override a duplicate decision with a reason |
| `VIEWER` | search and read only |

## 2. Capabilities by role

Read, search, validation, registration and administrative override are kept separate.

| Capability | Endpoint | `CHEMIST` | `REGISTRAR_ADMIN` | `VIEWER` | Status |
|---|---|:-:|:-:|:-:|---|
| **Validation** (does not register) | `POST /validate` | allowed | allowed | **403** | Confirmed. VIEWER is excluded because it is limited to search and read. |
| **Registration** | `POST /register` | allowed | allowed | **403** | Confirmed |
| **Search** | `POST /search/similarity` | allowed | allowed | allowed | Confirmed |
| **Read** | `GET /compounds/{registration_id}`, `GET /compounds` | allowed | allowed | allowed | VIEWER and REGISTRAR_ADMIN confirmed. **CHEMIST read is proposed**: the brief lists CHEMIST as validate, register and search and does not mention read. |
| **Administrative override** of a duplicate decision, reason mandatory | `POST /register` with an `override` object | **403** | allowed | **403** | The REGISTRAR_ADMIN-only role and the mandatory reason are confirmed. **How the override is requested is proposed**, because the brief defines no endpoint or field for it. |

## 3. Endpoint by role, expected HTTP outcome

This is the table a role-by-endpoint test matrix should assert. "allowed" means the permission check passes; the request can still return 404 or 422 for other reasons.

| Endpoint | No token or bad token | `CHEMIST` | `REGISTRAR_ADMIN` | `VIEWER` | Audit entry | Status |
|---|:-:|:-:|:-:|:-:|---|---|
| `GET /api/v1/ai/compound-registrar/health` | allowed | allowed | allowed | allowed | none | The endpoint is required by the brief. **Open access is proposed.** |
| `POST /api/v1/ai/compound-registrar/validate` | **401** | allowed | allowed | **403** | none (does not change records) | Confirmed |
| `POST /api/v1/ai/compound-registrar/register` | **401** | allowed | allowed | **403** | yes, for every registration | Confirmed |
| `POST /api/v1/ai/compound-registrar/register` with `override` | **401** | **403** | allowed | **403** | yes, for every override, including the reason | Role and audit confirmed. Mechanism proposed. |
| `POST /api/v1/ai/compound-registrar/search/similarity` | **401** | allowed | allowed | allowed | none | Confirmed |
| `GET /api/v1/ai/compound-registrar/compounds/{registration_id}` | **401** | allowed | allowed | allowed | none | VIEWER and REGISTRAR_ADMIN confirmed. CHEMIST proposed. |
| `GET /api/v1/ai/compound-registrar/compounds` | **401** | allowed | allowed | allowed | none | VIEWER and REGISTRAR_ADMIN confirmed. CHEMIST proposed. |

## 4. Rules

Confirmed by the brief:

1. A missing or bad token returns **401**. A valid token with the wrong role returns **403**. The JWT is validated with the dev secret from `.env.example`.
2. Roles are enforced on the server for every endpoint.
3. Every registration and every administrator override writes an audit entry (who, what, when, old value, new value, reason). Audit entries are never updated or deleted. The requirement is detailed in `audit-requirements.md`.
4. An override needs a reason.

Proposed:

5. Checks run in this order: **401, 403, 422, then the chemistry decision**.
6. A `role` claim that is not one of the three roles is treated as the wrong role and returns **403**.
7. A request that carries `override` from a role other than `REGISTRAR_ADMIN` is refused with **403** as a whole. The field is never silently ignored.
8. An `override` without a non-empty `reason` from a `REGISTRAR_ADMIN` returns **422**.
9. A chemically invalid structure on `/validate` or `/register` is **not** a permission or request error. It returns HTTP 200 with a REJECTED decision (or `valid: false`). See `x-error-model` in `contracts/compound.schema.json`.

## 5. Open points for Kauseyo

| # | Question | Proposed answer |
|---|---|---|
| 1 | Does `CHEMIST` get read access to `GET /compounds` and `GET /compounds/{registration_id}`? | Yes |
| 2 | Is `GET /health` open without a token? | Yes |
| 3 | How is the administrative override requested? | An optional `override: {reason}` object on `POST /register` |
| 4 | What does an override produce, and does it need its own audit action? | **Implemented as a proposal, pending lead confirmation:** a `DUPLICATE` stands and is acknowledged (same IDs, `override` echoed) with its own `OVERRIDE` audit action; on any other decision the override is refused with 422 and nothing is stored. See `audit-requirements.md` open point 2. |
| 5 | Are DUPLICATE and REJECTED results audited, or only accepted registrations? | Not defined by the brief; the brief says "every registration" and "every admin override" (see `audit-requirements.md`) |
