"""Stage 4: the RDKit engine and RdkitSimilarityIndex inside the application, through Settings and the composition root.

POST-EVALUATION integration tests. They are not part of the frozen Stage 3 evaluation and say nothing about its numbers
(docs/compound-registrar/evaluation-frozen-snapshot.md). Unlike tests/test_rdkit_*.py, which inject the engine with
create_app(engine=...), these build the app only from Settings, so they exercise the real engine and index selection.

Until Rohan agrees to the change to app/config.py and app/main.py, selecting "rdkit" through Settings is impossible.
The tests that need it are marked xfail (strict) with that reason, so they are visible in every run as "xfailed" and
turn into ordinary tests the moment the wiring exists (the marker is conditional on the wiring, not a skip list).
Likewise the Dockerfile test waits for `ENV REGISTRAR_CHEMISTRY_ENGINE=rdkit`.

Expected values are structures whose results are known chemistry (paracetamol, alanine, but-2-ene, DOTA/DO3A); form IDs are
only checked for equality between submissions, never against a literal (the UUID serialisation is unresolved).
"""

import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, get_args

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import func, select

from app.chemistry.mock_engine import MockChemistryEngine
from app.chemistry.mock_similarity import MockSimilarityIndex
from app.config import Settings
from app.db.models import ParentRow
from app.main import build_engine, build_similarity_index, create_app
from tests.conftest import BASE, REPO_ROOT, TEST_JWT_SECRET, auth, make_token
from tests.test_container import DOCKERFILE, SERVICE, copy_instructions

# ----- what is wired yet ---------------------------------------------------------------------------------

CONFIG_ALLOWS_RDKIT = "rdkit" in get_args(Settings.model_fields["chemistry_engine"].annotation)
DOCKERFILE_SELECTS_RDKIT = bool(re.search(r"^ENV\s+.*REGISTRAR_CHEMISTRY_ENGINE[= ]rdkit", DOCKERFILE.read_text(encoding="utf-8"), flags=re.M))
DEFAULT_ENGINE = "mock"  # flips to "rdkit" together with the default switch (after integration and Docker verification)

needs_wiring = pytest.mark.xfail(
    not CONFIG_ALLOWS_RDKIT,
    reason="waiting for Rohan's change to app/config.py and app/main.py (select 'rdkit' through Settings)",
    strict=True,
)
needs_docker_change = pytest.mark.xfail(
    not DOCKERFILE_SELECTS_RDKIT, reason="waiting for Rohan's Dockerfile change (ENV REGISTRAR_CHEMISTRY_ENGINE=rdkit)", strict=True
)

PARACETAMOL = "CC(=O)Nc1ccc(O)cc1"
PARACETAMOL_REDRAWN = "Oc1ccc(NC(C)=O)cc1"
ALANINE_L, ALANINE_D, ALANINE_FLAT = "C[C@H](N)C(=O)O", "C[C@@H](N)C(=O)O", "CC(N)C(=O)O"
DOTA = "O=C(O)CN1CCN(CC(=O)O)CCN(CC(=O)O)CCN(CC(=O)O)CC1"
DO3A = "O=C(O)CN1CCN(CC(=O)O)CCN(CC(=O)O)CC1"


# ----- helpers --------------------------------------------------------------------------------------------


def settings_for(tmp_path: Path, engine: str, name: str = "registry.db") -> Settings:
    return Settings(_env_file=None, chemistry_engine=engine, database_url=f"sqlite:///{tmp_path / name}")


def client_for(settings: Settings) -> TestClient:
    return TestClient(create_app(settings=settings))


@pytest.fixture
def rdkit_settings(tmp_path: Path) -> Settings:
    return settings_for(tmp_path, "rdkit")


@pytest.fixture
def rdkit_app(rdkit_settings: Settings) -> FastAPI:
    return create_app(settings=rdkit_settings)


@pytest.fixture
def rdkit_client(rdkit_app: FastAPI) -> TestClient:
    return TestClient(rdkit_app)


def post(client: TestClient, path: str, role: str = "CHEMIST", **body: Any):
    return client.post(f"{BASE}/{path}", json=body, headers=auth(role))


def register(client: TestClient, smiles: str, role: str = "CHEMIST") -> dict[str, Any]:
    response = post(client, "register", role, smiles=smiles)
    assert response.status_code == 200, response.text
    return response.json()["data"]


def search(client: TestClient, smiles: str, **extra: Any):
    return post(client, "search/similarity", "VIEWER", smiles=smiles, **extra)


# ===== 1. selection through Settings and the composition root =============================================


def test_default_engine_setting(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("REGISTRAR_CHEMISTRY_ENGINE", raising=False)
    assert Settings(_env_file=None).chemistry_engine == DEFAULT_ENGINE


def test_unknown_engine_value_is_refused_by_settings() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, chemistry_engine="bogus")


def test_mock_is_selectable_and_builds_the_mock_pair(tmp_path: Path) -> None:
    settings = settings_for(tmp_path, "mock")
    assert isinstance(build_engine(settings), MockChemistryEngine)
    assert isinstance(build_similarity_index(settings), MockSimilarityIndex)
    app = create_app(settings=settings)
    assert isinstance(app.state.engine, MockChemistryEngine) and isinstance(app.state.index, MockSimilarityIndex)


def test_mock_is_selectable_through_the_environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("REGISTRAR_CHEMISTRY_ENGINE", "mock")
    settings = Settings(_env_file=None, database_url=f"sqlite:///{tmp_path / 'x.db'}")
    assert settings.chemistry_engine == "mock"
    assert isinstance(create_app(settings=settings).state.engine, MockChemistryEngine)


def test_mock_mode_keeps_its_fixture_only_behaviour(tmp_path: Path) -> None:
    """Under the mock, a structure that is in no fixture is refused: the mock does no chemistry."""
    client = client_for(settings_for(tmp_path, "mock"))
    assert post(client, "validate", smiles=PARACETAMOL).json()["data"]["valid"] is False


def test_injected_objects_still_take_precedence_over_settings(tmp_path: Path) -> None:
    from app.chemistry.rdkit_engine.engine import RdkitChemistryEngine
    from app.chemistry.rdkit_engine.similarity import RdkitSimilarityIndex

    app = create_app(settings=settings_for(tmp_path, "mock"), engine=RdkitChemistryEngine(), index=RdkitSimilarityIndex())
    assert isinstance(app.state.engine, RdkitChemistryEngine) and isinstance(app.state.index, RdkitSimilarityIndex)


@needs_wiring
def test_rdkit_engine_and_index_are_selected_through_settings(rdkit_settings: Settings, rdkit_app: FastAPI) -> None:
    from app.chemistry.rdkit_engine.engine import RdkitChemistryEngine
    from app.chemistry.rdkit_engine.similarity import RdkitSimilarityIndex

    assert isinstance(build_engine(rdkit_settings), RdkitChemistryEngine)
    assert isinstance(build_similarity_index(rdkit_settings), RdkitSimilarityIndex)
    assert isinstance(rdkit_app.state.engine, RdkitChemistryEngine)
    assert isinstance(rdkit_app.state.index, RdkitSimilarityIndex)
    assert rdkit_app.state.model_version.endswith("+rdkit-2025.09.2")


@needs_wiring
def test_rdkit_is_selectable_through_the_environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    from app.chemistry.rdkit_engine.engine import RdkitChemistryEngine

    monkeypatch.setenv("REGISTRAR_CHEMISTRY_ENGINE", "rdkit")
    settings = Settings(_env_file=None, database_url=f"sqlite:///{tmp_path / 'x.db'}")
    assert settings.chemistry_engine == "rdkit"
    assert isinstance(create_app(settings=settings).state.engine, RdkitChemistryEngine)


def test_mock_mode_does_not_import_rdkit(tmp_path: Path) -> None:
    """Mock mode must work without RDKit loaded: the RDKit modules are imported only when 'rdkit' is selected."""
    probe = (
        "import sys; from app.config import Settings; from app.main import create_app; "
        f"create_app(settings=Settings(_env_file=None, chemistry_engine='mock', database_url='sqlite:///{(tmp_path / 'm.db').as_posix()}')); "
        "print('PROBE', 'rdkit' in sys.modules)"
    )
    env = {**os.environ, "REGISTRAR_JWT_SECRET": TEST_JWT_SECRET}
    result = subprocess.run([sys.executable, "-c", probe], cwd=SERVICE, env=env, capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, result.stderr[-1500:]
    assert next(ln for ln in result.stdout.splitlines() if ln.startswith("PROBE ")) == "PROBE False"


def test_service_layers_never_import_rdkit() -> None:
    """Design note: the service never imports RDKit. Only the engine package and the composition root may."""
    offenders = []
    for folder in ("services", "api", "db", "auth", "schemas"):
        for path in (SERVICE / "app" / folder).rglob("*.py"):
            if re.search(r"^\s*(from|import)\s+rdkit", path.read_text(encoding="utf-8"), flags=re.M):
                offenders.append(path.relative_to(SERVICE).as_posix())
    assert offenders == []


# ===== 2. RDKit availability and container layout ===================================================================


def test_rdkit_is_installed_and_pinned_not_skipped() -> None:
    """A hard failure (not importorskip), so a missing RDKit can never make the RDKit tests vanish silently."""
    import rdkit

    assert rdkit.__version__ == "2025.09.2"
    pins = (SERVICE / "requirements.txt").read_text(encoding="utf-8")
    assert re.search(r"^rdkit==2025\.09\.2\s*$", pins, flags=re.M)


@needs_docker_change
def test_dockerfile_selects_the_rdkit_engine() -> None:
    assert DOCKERFILE_SELECTS_RDKIT


@needs_wiring
def test_app_starts_with_rdkit_in_the_container_file_layout(tmp_path: Path) -> None:
    """Recreate /app as the Dockerfile builds it, select RDKit by environment, and start the app from there."""
    image_root = tmp_path / "app"
    for source, destination in copy_instructions():
        if source.endswith("requirements.txt"):
            continue
        shutil.copytree(REPO_ROOT / source, image_root / destination, ignore=shutil.ignore_patterns("__pycache__"))
    (tmp_path / "data").mkdir()
    env = {
        **os.environ,
        "REGISTRAR_JWT_SECRET": "container-layout-test-secret-0123456789",
        "REGISTRAR_DATABASE_URL": f"sqlite:///{(tmp_path / 'data' / 'registrar.db').as_posix()}",
        "REGISTRAR_CHEMISTRY_ENGINE": "rdkit",
    }
    probe = (
        "from fastapi.testclient import TestClient; from app.main import app; c = TestClient(app); "
        "import jwt, datetime as d, os; "
        "t = jwt.encode({'sub': 'x', 'role': 'CHEMIST', 'exp': d.datetime.now(d.timezone.utc) + d.timedelta(minutes=5)}, os.environ['REGISTRAR_JWT_SECRET'], algorithm='HS256'); "
        "h = c.get('/api/v1/ai/compound-registrar/health').status_code; "
        "v = c.post('/api/v1/ai/compound-registrar/validate', json={'smiles': 'CC(=O)Nc1ccc(O)cc1'}, headers={'Authorization': 'Bearer ' + t}).json(); "
        "print('PROBE', app.state.engine.version, type(app.state.index).__name__, h, v['data']['valid'])"
    )
    result = subprocess.run([sys.executable, "-c", probe], cwd=image_root, env=env, capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, result.stderr[-2000:]
    line = next(ln for ln in result.stdout.splitlines() if ln.startswith("PROBE "))
    assert line == "PROBE rdkit-2025.09.2 RdkitSimilarityIndex 200 True"


# ===== 3. authentication and RBAC with the RDKit composition ============================================================

ENDPOINTS = [
    ("GET", "health", None, {"CHEMIST", "REGISTRAR_ADMIN", "VIEWER"}, True),
    ("POST", "validate", {"smiles": PARACETAMOL}, {"CHEMIST", "REGISTRAR_ADMIN"}, False),
    ("POST", "register", {"smiles": PARACETAMOL}, {"CHEMIST", "REGISTRAR_ADMIN"}, False),
    ("GET", "compounds", None, {"CHEMIST", "REGISTRAR_ADMIN", "VIEWER"}, False),
    ("GET", "compounds/RZ-000001", None, {"CHEMIST", "REGISTRAR_ADMIN", "VIEWER"}, False),
    ("POST", "search/similarity", {"smiles": PARACETAMOL}, {"CHEMIST", "REGISTRAR_ADMIN", "VIEWER"}, False),
]


@needs_wiring
@pytest.mark.parametrize(("method", "path", "body", "allowed", "open_access"), ENDPOINTS, ids=[e[1] for e in ENDPOINTS])
def test_authentication_and_roles(rdkit_client: TestClient, method: str, path: str, body: Any, allowed: set[str], open_access: bool) -> None:
    def call(headers: dict[str, str]):
        return rdkit_client.request(method, f"{BASE}/{path}", json=body, headers=headers)

    assert call({}).status_code == (200 if open_access else 401)
    assert call({"Authorization": "Bearer not-a-token"}).status_code == (200 if open_access else 401)
    wrong_secret = make_token(secret="a-different-secret-that-is-long-enough-0123456789-0123456789")
    assert call({"Authorization": f"Bearer {wrong_secret}"}).status_code == (200 if open_access else 401)
    for role in ("CHEMIST", "REGISTRAR_ADMIN", "VIEWER"):
        status = call(auth(role)).status_code
        if role in allowed:
            assert status not in (401, 403), (role, status)
        else:
            assert status == 403, (role, status)
    assert call({"Authorization": f"Bearer {make_token(role='SUPERUSER')}"}).status_code == (200 if open_access else 403)


@needs_wiring
def test_override_needs_the_admin_role_with_rdkit(rdkit_client: TestClient) -> None:
    register(rdkit_client, PARACETAMOL)
    body = {"smiles": PARACETAMOL_REDRAWN, "override": {"reason": "chemist confirms this is a different batch"}}
    assert rdkit_client.post(f"{BASE}/register", json=body, headers=auth("CHEMIST")).status_code == 403
    admin = rdkit_client.post(f"{BASE}/register", json=body, headers=auth("REGISTRAR_ADMIN"))
    assert admin.status_code == 200 and admin.json()["data"]["decision"] == "DUPLICATE"
    assert admin.json()["data"]["override"] is not None


# ===== 4. validation API ==============================================================================================


@needs_wiring
def test_validate_a_plain_structure(rdkit_client: TestClient, assert_envelope, assert_matches_def) -> None:
    response = rdkit_client.post(f"{BASE}/validate", json={"smiles": PARACETAMOL}, headers={**auth("CHEMIST"), "X-Request-ID": "integ-1"})
    body = response.json()
    assert response.status_code == 200
    assert_envelope(body)
    assert_matches_def(body["data"], "ValidationResult")
    assert body["meta"]["request_id"] == "integ-1" and body["meta"]["model_version"].endswith("+rdkit-2025.09.2")
    data = body["data"]
    assert data["valid"] is True and data["errors"] == []
    assert (data["parent"]["molecular_formula"], data["parent"]["heavy_atom_count"]) == ("C8H9NO2", 11)
    assert data["form_components"] == {"metal": None, "counterions": {}, "isotope_labels": []}


@needs_wiring
def test_validate_salt_metal_and_isotope_forms(rdkit_client: TestClient, assert_matches_def) -> None:
    salt = post(rdkit_client, "validate", smiles=PARACETAMOL + ".Cl").json()["data"]
    assert salt["form_components"]["counterions"] == {"CHLORIDE": 1} and salt["parent"]["canonical_smiles"] == post(rdkit_client, "validate", smiles=PARACETAMOL).json()["data"]["parent"]["canonical_smiles"]
    lu = post(rdkit_client, "validate", smiles=PARACETAMOL + ".[177Lu+3]").json()["data"]
    assert lu["form_components"]["metal"] == {"element": "Lu", "mass_number": 177} and any("Radiometal" in w for w in lu["warnings"])
    iso = post(rdkit_client, "validate", smiles="[13CH3]C(=O)Nc1ccc(O)cc1").json()["data"]
    assert iso["form_components"]["isotope_labels"][0]["mass_number"] == 13 and any("Isotope label 13C" in w for w in iso["warnings"])
    for data in (salt, lu, iso):
        assert_matches_def(data, "ValidationResult")


@needs_wiring
@pytest.mark.parametrize(
    ("smiles", "code"),
    [("CC(", "INVALID_STRUCTURE"), (PARACETAMOL + ".[Cu+2]", "UNSUPPORTED_METAL"), (PARACETAMOL + ".CCO", "UNKNOWN_FRAGMENT"), ("C(C)(C)(C)(C)C", "INVALID_STRUCTURE")],
)
def test_validate_rejects_invalid_structures_with_a_reason(rdkit_client: TestClient, assert_matches_def, smiles: str, code: str) -> None:
    data = post(rdkit_client, "validate", smiles=smiles).json()["data"]
    assert data["valid"] is False and data["parent"] is None and data["errors"][0]["code"] == code and data["errors"][0]["message"]
    assert_matches_def(data, "ValidationResult")


@needs_wiring
@pytest.mark.parametrize("body", [{"smiles": ""}, {}, {"smiles": 5}])
def test_validate_422_for_malformed_requests(rdkit_client: TestClient, assert_envelope, body: dict) -> None:
    response = rdkit_client.post(f"{BASE}/validate", json=body, headers=auth("CHEMIST"))
    assert response.status_code == 422
    assert_envelope(response.json())
    assert "Traceback" not in response.text


# ===== 5. registration API: duplicate, salt, isotope and stereoisomer scenarios ===============================================


@needs_wiring
def test_duplicate_and_salt_story(rdkit_client: TestClient, assert_matches_def) -> None:
    first = register(rdkit_client, PARACETAMOL)
    assert (first["decision"], first["registration_id"]) == ("NEW_PARENT", "RZ-000001")
    assert_matches_def(first, "RegistrationResult")
    redrawn = register(rdkit_client, PARACETAMOL_REDRAWN)
    assert (redrawn["decision"], redrawn["registration_id"], redrawn["form_id"]) == ("DUPLICATE", "RZ-000001", first["form_id"])
    hcl = register(rdkit_client, PARACETAMOL + ".Cl")
    assert (hcl["decision"], hcl["registration_id"]) == ("NEW_SALT_FORM", "RZ-000001")
    tfa = register(rdkit_client, "OC(=O)C(F)(F)F." + PARACETAMOL)
    assert tfa["decision"] == "NEW_SALT_FORM" and tfa["form_id"] not in (first["form_id"], hcl["form_id"])
    again = register(rdkit_client, "Cl." + PARACETAMOL_REDRAWN)  # the HCl salt, drawn differently
    assert (again["decision"], again["form_id"]) == ("DUPLICATE", hcl["form_id"])
    assert [f["form_type"] for f in again["compound"]["forms"]].count("BASE") == 1
    rejected = register(rdkit_client, PARACETAMOL + ".CCO")
    assert (rejected["decision"], rejected["registration_id"], rejected["reason_code"]) == ("REJECTED", None, "UNKNOWN_FRAGMENT")


@needs_wiring
def test_isotope_forms_belong_to_the_unlabelled_parent(rdkit_client: TestClient) -> None:
    base = register(rdkit_client, PARACETAMOL)
    methyl = register(rdkit_client, "[13CH3]C(=O)Nc1ccc(O)cc1")
    ring_a = register(rdkit_client, "CC(=O)Nc1[13cH]cc(O)cc1")
    ring_b = register(rdkit_client, "CC(=O)Nc1ccc(O)c[13cH]1")  # the other, symmetric ortho carbon
    meta = register(rdkit_client, "CC(=O)Nc1c[13cH]c(O)cc1")
    assert methyl["decision"] == ring_a["decision"] == meta["decision"] == "NEW_LABELLED_FORM"
    assert {methyl["registration_id"], ring_a["registration_id"], meta["registration_id"]} == {base["registration_id"]}
    assert (ring_b["decision"], ring_b["form_id"]) == ("DUPLICATE", ring_a["form_id"])
    assert len({methyl["form_id"], ring_a["form_id"], meta["form_id"]}) == 3
    lu = register(rdkit_client, PARACETAMOL + ".[177Lu+3]")
    assert lu["decision"] == "NEW_LABELLED_FORM" and lu["registration_id"] == base["registration_id"]


@needs_wiring
def test_stereoisomers_are_separate_parents_that_know_each_other(rdkit_client: TestClient) -> None:
    left = register(rdkit_client, ALANINE_L)
    right = register(rdkit_client, ALANINE_D)
    flat = register(rdkit_client, ALANINE_FLAT)
    assert [r["decision"] for r in (left, right, flat)] == ["NEW_PARENT"] * 3
    assert len({r["registration_id"] for r in (left, right, flat)}) == 3
    assert right["compound"]["stereo_relative_of"] == [left["registration_id"]]
    assert flat["compound"]["stereo_relative_of"] == [left["registration_id"], right["registration_id"]]
    e = register(rdkit_client, "C/C=C/C")
    z = register(rdkit_client, r"C/C=C\C")
    assert (e["decision"], z["decision"]) == ("NEW_PARENT", "NEW_PARENT")
    assert z["compound"]["stereo_relative_of"] == [e["registration_id"]]


@needs_wiring
def test_compound_read_endpoints_show_what_was_registered(rdkit_client: TestClient, assert_matches_def) -> None:
    register(rdkit_client, PARACETAMOL)
    register(rdkit_client, PARACETAMOL + ".Cl")
    register(rdkit_client, ALANINE_L)
    one = rdkit_client.get(f"{BASE}/compounds/RZ-000001", headers=auth("VIEWER"))
    assert one.status_code == 200 and one.json()["data"]["molecular_formula"] == "C8H9NO2"
    assert sorted(f["form_type"] for f in one.json()["data"]["forms"]) == ["BASE", "SALT"]
    assert_matches_def(one.json()["data"], "Compound")
    listing = rdkit_client.get(f"{BASE}/compounds?sort=-molecular_weight", headers=auth("VIEWER")).json()["data"]
    assert listing["total_items"] == 2 and [c["registration_id"] for c in listing["items"]] == ["RZ-000001", "RZ-000002"]
    assert rdkit_client.get(f"{BASE}/compounds/RZ-000099", headers=auth("VIEWER")).status_code == 404


# ===== 6. similarity search and ranking ====================================================================================


@needs_wiring
def test_similarity_search_ranks_the_exact_parent_first(rdkit_client: TestClient, assert_envelope, assert_matches_def) -> None:
    register(rdkit_client, PARACETAMOL)
    register(rdkit_client, "CC(=O)Nc1ccc(OC)cc1")  # methacetin
    register(rdkit_client, "CCCCCCCC")
    for query in (PARACETAMOL_REDRAWN, PARACETAMOL + ".Cl", PARACETAMOL + ".[177Lu+3]", "[13CH3]C(=O)Nc1ccc(O)cc1"):
        response = search(rdkit_client, query)
        body = response.json()
        assert response.status_code == 200
        assert_envelope(body)
        assert_matches_def(body["data"], "SimilarityResult")
        hits = body["data"]["hits"]
        assert (hits[0]["rank"], hits[0]["registration_id"], hits[0]["tanimoto"]) == (1, "RZ-000001", 1.0), query
        assert [h["rank"] for h in hits] == [1, 2, 3]
        assert hits[1]["registration_id"] == "RZ-000002" and 0 < hits[1]["tanimoto"] < 1
        scores = [h["tanimoto"] for h in hits]
        assert scores == sorted(scores, reverse=True) and all(s == round(s, 4) for s in scores)
    assert len(search(rdkit_client, PARACETAMOL, top_k=2).json()["data"]["hits"]) == 2


@needs_wiring
def test_similarity_separates_a_stereoisomer_from_its_parent(rdkit_client: TestClient) -> None:
    left = register(rdkit_client, ALANINE_L)
    right = register(rdkit_client, ALANINE_D)
    hits = search(rdkit_client, ALANINE_D).json()["data"]["hits"]
    assert (hits[0]["registration_id"], hits[0]["tanimoto"]) == (right["registration_id"], 1.0)
    assert hits[1]["registration_id"] == left["registration_id"] and hits[1]["tanimoto"] < 1.0


@needs_wiring
def test_tanimoto_one_is_not_identity_and_ties_follow_registration_id(rdkit_client: TestClient) -> None:
    """docs/compound-registrar/decisions.md #16: DOTA and DO3A have identical fingerprints, so both score 1.0 and the earlier ID is listed first."""
    dota = register(rdkit_client, DOTA)
    do3a = register(rdkit_client, DO3A)
    assert dota["registration_id"] != do3a["registration_id"]  # different parents; similarity never merges
    hits = search(rdkit_client, DO3A).json()["data"]["hits"]
    assert [(h["registration_id"], h["tanimoto"]) for h in hits[:2]] == [(dota["registration_id"], 1.0), (do3a["registration_id"], 1.0)]


@needs_wiring
def test_similarity_search_with_an_invalid_query_is_422(rdkit_client: TestClient, assert_envelope) -> None:
    response = search(rdkit_client, PARACETAMOL + ".[Cu+2]")
    assert response.status_code == 422
    assert_envelope(response.json())
    assert response.json()["error"]["code"] == "INVALID_STRUCTURE"


@needs_wiring
def test_empty_registry_gives_no_hits(rdkit_client: TestClient) -> None:
    assert search(rdkit_client, PARACETAMOL).json()["data"]["hits"] == []


# ===== 7. idempotency ========================================================================================================


@needs_wiring
@pytest.mark.parametrize("smiles", [PARACETAMOL, PARACETAMOL + ".Cl", "[13CH3]C(=O)Nc1ccc(O)cc1", PARACETAMOL + ".[177Lu+3]", ALANINE_L])
def test_same_submission_twice_gives_the_same_ids(rdkit_client: TestClient, smiles: str) -> None:
    register(rdkit_client, PARACETAMOL)  # so salt, label and metal submissions are forms of a known parent
    first, second = register(rdkit_client, smiles), register(rdkit_client, smiles)
    assert (second["registration_id"], second["form_id"]) == (first["registration_id"], first["form_id"])
    assert second["decision"] == "DUPLICATE"
    total = rdkit_client.get(f"{BASE}/compounds", headers=auth("VIEWER")).json()["data"]["total_items"]
    register(rdkit_client, smiles)
    assert rdkit_client.get(f"{BASE}/compounds", headers=auth("VIEWER")).json()["data"]["total_items"] == total


@needs_wiring
def test_rejected_submissions_use_no_id(rdkit_client: TestClient) -> None:
    assert register(rdkit_client, "CC(")["registration_id"] is None
    assert register(rdkit_client, PARACETAMOL)["registration_id"] == "RZ-000001"


# ===== 8. persistence and index rebuilding after a restart =====================================================================


@needs_wiring
def test_registry_and_index_survive_a_restart(rdkit_settings: Settings) -> None:
    first = client_for(rdkit_settings)
    registered = {s: register(first, s) for s in (PARACETAMOL, ALANINE_L, "CCCCCCCC")}
    register(first, PARACETAMOL + ".Cl")
    first.app.state.db_engine.dispose()

    second_app = create_app(settings=rdkit_settings)  # a fresh process would do the same: new objects, same database file
    second = TestClient(second_app)
    assert len(second_app.state.index) == 3  # rebuilt from the persisted parents; the salt form added none
    assert second.get(f"{BASE}/compounds", headers=auth("VIEWER")).json()["data"]["total_items"] == 3
    for smiles, result in registered.items():
        hits = search(second, smiles).json()["data"]["hits"]
        assert (hits[0]["registration_id"], hits[0]["tanimoto"]) == (result["registration_id"], 1.0)
    again = register(second, PARACETAMOL + ".Cl")
    assert (again["decision"], again["registration_id"]) == ("DUPLICATE", registered[PARACETAMOL]["registration_id"])
    fresh = register(second, "c1ccccc1O")
    assert (fresh["decision"], fresh["registration_id"]) == ("NEW_PARENT", "RZ-000004")  # the counter continues
    assert search(second, "c1ccccc1O").json()["data"]["hits"][0]["registration_id"] == "RZ-000004"
    assert len(second_app.state.index) == 4


@needs_wiring
def test_index_holds_exactly_the_persisted_parents(rdkit_app: FastAPI, rdkit_client: TestClient) -> None:
    for smiles in (PARACETAMOL, ALANINE_L, ALANINE_D, PARACETAMOL + ".Cl", PARACETAMOL + ".CCO"):
        register(rdkit_client, smiles)
    with rdkit_app.state.session_factory() as session:
        persisted = session.scalar(select(func.count()).select_from(ParentRow))
    assert persisted == len(rdkit_app.state.index) == 3  # the rejected structure and the salt added no parents


# ===== 9. concurrency ===============================================================================================================


def fresh_client(app: FastAPI) -> TestClient:
    return TestClient(app)  # one client per request: no shared client state between threads


@needs_wiring
def test_concurrent_validation_matches_sequential_results(rdkit_app: FastAPI) -> None:
    structures = [PARACETAMOL, PARACETAMOL + ".Cl", "[13CH3]C(=O)Nc1ccc(O)cc1", ALANINE_L, ALANINE_D, "C/C=C/C", DOTA, "CC(", PARACETAMOL + ".[Cu+2]", PARACETAMOL + ".[177Lu+3]"]

    def run(smiles: str) -> dict[str, Any]:
        return post(fresh_client(rdkit_app), "validate", smiles=smiles).json()["data"]

    expected = {s: run(s) for s in structures}
    jobs = structures * 6
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(run, jobs))
    assert all(result == expected[smiles] for smiles, result in zip(jobs, results))


@needs_wiring
def test_concurrent_registration_of_the_same_new_structure_makes_one_parent(rdkit_app: FastAPI) -> None:
    def run(smiles: str) -> dict[str, Any]:
        return register(fresh_client(rdkit_app), smiles)

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(run, [PARACETAMOL, PARACETAMOL_REDRAWN] * 8))
    assert sorted(r["decision"] for r in results).count("NEW_PARENT") == 1
    assert {r["registration_id"] for r in results} == {"RZ-000001"} and {r["form_id"] for r in results} == {results[0]["form_id"]}
    assert len(rdkit_app.state.index) == 1


@needs_wiring
def test_concurrent_registration_of_distinct_structures_and_searches(rdkit_app: FastAPI) -> None:
    # Twelve structurally different molecules. Long chains (CCCCO, CCCCCO, ...) would NOT do: Morgan radius 2 gives them
    # identical fingerprints, so their searches tie at 1.0 and the earlier ID comes first (docs/compound-registrar/decisions.md #16).
    structures = ["CCN", "c1ccccc1O", "CC(C)C", "C1CCCCC1", "CCOC(C)=O", "Cn1cnc2c1c(=O)n(C)c(=O)n2C", "c1ccncc1", "CC(C)Cc1ccc(cc1)C(C)C(=O)O", "OC1CCCCC1", "c1ccc2ccccc2c1", "C1CCNCC1", "CC#N"]

    def run(smiles: str) -> tuple[str, str]:
        client = fresh_client(rdkit_app)
        result = register(client, smiles)
        hits = search(client, smiles).json()["data"]["hits"]
        assert hits and hits[0]["tanimoto"] <= 1.0
        return smiles, result["registration_id"]

    with ThreadPoolExecutor(max_workers=6) as pool:
        outcomes = list(pool.map(run, structures))
    ids = [rid for _, rid in outcomes]
    assert sorted(ids) == [f"RZ-{n:06d}" for n in range(1, 13)]  # unique and gap-free
    assert len(rdkit_app.state.index) == 12
    listing = fresh_client(rdkit_app).get(f"{BASE}/compounds?page_size=100", headers=auth("VIEWER")).json()["data"]
    assert listing["total_items"] == 12
    for smiles, rid in outcomes:
        assert search(fresh_client(rdkit_app), smiles).json()["data"]["hits"][0]["registration_id"] == rid
