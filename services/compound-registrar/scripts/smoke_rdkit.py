"""Smoke test of a RUNNING service that uses the RDKit engine (for the CI docker job, or any local run).

Uses only the standard library, so CI can run it on the runner with plain python3. It needs a CHEMIST (or
REGISTRAR_ADMIN) token, for example from `python -m scripts.make_dev_token --role CHEMIST`.

    python scripts/smoke_rdkit.py --base http://127.0.0.1:8001/api/v1/ai/compound-registrar --token <jwt>
    python scripts/smoke_rdkit.py --base ... --token <jwt> --after-restart     # after restarting the service

The first run expects an EMPTY registry (a fresh volume). The --after-restart run checks that the registry survived
and that the similarity index was rebuilt from it. This is a post-evaluation integration check, not part of the
frozen Stage 3 evaluation.
"""

import argparse
import json
import sys
import urllib.error
import urllib.request

PARACETAMOL = "CC(=O)Nc1ccc(O)cc1"
REDRAWN = "Oc1ccc(NC(C)=O)cc1"
ALANINE_L, ALANINE_D = "C[C@H](N)C(=O)O", "C[C@@H](N)C(=O)O"


def call(base: str, token: str, method: str, path: str, body: dict | None = None) -> tuple[int, dict]:
    request = urllib.request.Request(
        f"{base}/{path}",
        method=method,
        data=None if body is None else json.dumps(body).encode(),
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, json.load(response)
    except urllib.error.HTTPError as err:
        return err.code, json.load(err)


def check(condition: bool, message: str) -> None:
    if not condition:
        sys.exit(f"SMOKE TEST FAILED: {message}")
    print(f"ok: {message}")


def register(base: str, token: str, smiles: str) -> dict:
    status, body = call(base, token, "POST", "register", {"smiles": smiles})
    check(status == 200 and body["success"], f"POST /register {smiles} -> 200")
    return body["data"]


def top_hit(base: str, token: str, smiles: str) -> dict:
    status, body = call(base, token, "POST", "search/similarity", {"smiles": smiles})
    check(status == 200, f"POST /search/similarity {smiles} -> 200")
    return body["data"]["hits"][0]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base", required=True, help="API base URL, up to and including /api/v1/ai/compound-registrar")
    parser.add_argument("--token", required=True)
    parser.add_argument("--after-restart", action="store_true")
    args = parser.parse_args()
    base, token = args.base.rstrip("/"), args.token

    status, body = call(base, token, "POST", "validate", {"smiles": PARACETAMOL})
    check(status == 200 and body["data"]["valid"] is True, "validate accepts a structure that is in no fixture")
    check("rdkit-" in body["meta"]["model_version"], f"the RDKit engine is serving ({body['meta']['model_version']})")

    if args.after_restart:
        hit = top_hit(base, token, PARACETAMOL)
        check(hit["registration_id"] == "RZ-000001" and hit["tanimoto"] == 1.0, "after the restart the index finds the stored parent at rank 1")
        again = register(base, token, REDRAWN)
        check((again["decision"], again["registration_id"]) == ("DUPLICATE", "RZ-000001"), "after the restart a redrawn structure is still a DUPLICATE with the same ID")
        status, body = call(base, token, "GET", "compounds?page_size=100")
        check(status == 200 and body["data"]["total_items"] == 3, "after the restart the registry still holds its 3 parents")
        print("\nRDKIT SMOKE TEST (after restart) PASSED")
        return

    first = register(base, token, PARACETAMOL)
    check((first["decision"], first["registration_id"]) == ("NEW_PARENT", "RZ-000001"), "first structure is NEW_PARENT RZ-000001 (empty registry)")
    redrawn = register(base, token, REDRAWN)
    check((redrawn["decision"], redrawn["form_id"]) == ("DUPLICATE", first["form_id"]), "the same molecule drawn differently is a DUPLICATE")
    salt = register(base, token, PARACETAMOL + ".Cl")
    check((salt["decision"], salt["registration_id"]) == ("NEW_SALT_FORM", "RZ-000001"), "its hydrochloride is a NEW_SALT_FORM of the same parent")
    left, right = register(base, token, ALANINE_L), register(base, token, ALANINE_D)
    check(left["decision"] == right["decision"] == "NEW_PARENT" and left["registration_id"] != right["registration_id"], "two enantiomers are two parents")
    hit = top_hit(base, token, PARACETAMOL + ".Cl")
    check(hit["registration_id"] == "RZ-000001" and hit["tanimoto"] == 1.0, "a salt query finds its parent at rank 1 with Tanimoto 1.0")
    hit = top_hit(base, token, ALANINE_D)
    check(hit["registration_id"] == right["registration_id"] and hit["tanimoto"] == 1.0, "an enantiomer query ranks its own parent first")
    status, body = call(base, token, "POST", "register", {"smiles": PARACETAMOL + ".CCO"})
    check(status == 200 and body["data"]["decision"] == "REJECTED" and body["data"]["reason_code"] == "UNKNOWN_FRAGMENT", "an unknown fragment is REJECTED with a reason code")
    print("\nRDKIT SMOKE TEST PASSED")


if __name__ == "__main__":
    main()
