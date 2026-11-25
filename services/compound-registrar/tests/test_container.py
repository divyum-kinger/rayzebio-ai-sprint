"""Checks on the Docker setup that run without Docker.

The image build itself is verified with `docker compose up --build`; these tests
catch the usual mistakes earlier: a COPY of a missing path, a path the
.dockerignore leaves out, an unpinned dependency, or code that only works
in the repository's folder layout.
"""

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from tests.conftest import REPO_ROOT

SERVICE = REPO_ROOT / "services" / "compound-registrar"
DOCKERFILE = SERVICE / "Dockerfile"


def copy_instructions() -> list[tuple[str, str]]:
    """(source, destination) of every COPY in the Dockerfile."""
    return re.findall(r"^COPY\s+(\S+)\s+(\S+)\s*$", DOCKERFILE.read_text(encoding="utf-8"), flags=re.MULTILINE)


def test_every_copy_source_exists_in_the_repo() -> None:
    copies = copy_instructions()
    assert len(copies) == 4
    for source, _ in copies:
        assert (REPO_ROOT / source).exists(), f"COPY source missing: {source}"


def test_dockerignore_lets_every_copy_source_in_and_keeps_secrets_out() -> None:
    lines = [ln.strip() for ln in (SERVICE / "Dockerfile.dockerignore").read_text(encoding="utf-8").splitlines()]
    allowed = {ln[1:].rstrip("/") for ln in lines if ln.startswith("!")}
    assert "*" in lines  # everything excluded by default (.env, .venv, *.db, .git, other services)
    for source, _ in copy_instructions():
        assert source.rstrip("/") in allowed, f"{source} is excluded by Dockerfile.dockerignore"


def test_all_runtime_dependencies_are_pinned() -> None:
    requirements = [
        ln.split("#")[0].strip()
        for ln in (SERVICE / "requirements.txt").read_text(encoding="utf-8").splitlines()
        if ln.split("#")[0].strip()
    ]
    assert requirements and all("==" in r for r in requirements), requirements


def test_base_image_is_pinned_python_3_11() -> None:
    assert re.search(r"^FROM python:3\.11\.\d+-slim-\w+$", DOCKERFILE.read_text(encoding="utf-8"), flags=re.MULTILINE)


def test_app_starts_in_the_container_file_layout(tmp_path: Path) -> None:
    """Recreate /app exactly as the Dockerfile builds it, then start the app from there."""
    image_root = tmp_path / "app"
    for source, destination in copy_instructions():
        if source.endswith("requirements.txt"):
            continue
        shutil.copytree(REPO_ROOT / source, image_root / destination, ignore=shutil.ignore_patterns("__pycache__"))

    env = {
        **os.environ,
        "REGISTRAR_JWT_SECRET": "container-layout-test-secret-0123456789",
        "REGISTRAR_DATABASE_URL": f"sqlite:///{tmp_path / 'data' / 'registrar.db'}".replace("\\", "/"),
    }
    (tmp_path / "data").mkdir()
    probe = (
        "from fastapi.testclient import TestClient; from app.main import app; "
        "status = TestClient(app).get('/api/v1/ai/compound-registrar/health').status_code; "
        "print('PROBE', len(app.state.engine.known_smiles), status)"
    )
    result = subprocess.run(
        [sys.executable, "-c", probe], cwd=image_root, env=env, capture_output=True, text=True, timeout=60
    )

    assert result.returncode == 0, result.stderr[-2000:]
    # The app's JSON logs share stdout, so pick out the tagged result line.
    probe_line = next(ln for ln in result.stdout.splitlines() if ln.startswith("PROBE "))
    _, known, health = probe_line.split()
    assert int(known) >= 7  # mock engine found contracts/fixtures inside /app
    assert health == "200"
