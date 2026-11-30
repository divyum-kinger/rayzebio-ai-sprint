"""Write the evaluation freeze record, BEFORE any eval-split result is looked at.

No commit exists yet, so "the exact tree" is recorded as: git HEAD, branch, `git status`, a hash of
`git diff HEAD`, and a SHA-256 of every file of the system under test (all of app/, the pins, the contract
schema), plus the configuration, seeds, environment and the PR #8 data commit and file hashes.
The other evaluation scripts refuse to print eval-split results unless the system under test still matches
this record byte for byte.

    python -m scripts.freeze_evaluation --out ../../docs/compound-registrar/evaluation-freeze.json
"""

import argparse
import json
from pathlib import Path

from scripts.eval_common import REPO_ROOT, build_freeze, load_dataset

DEFAULT_OUT = REPO_ROOT / "docs" / "compound-registrar" / "evaluation-freeze.json"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--data-dir", type=Path, help="read PR #8 data from a directory instead of its git branch")
    parser.add_argument("--force", action="store_true", help="overwrite an existing freeze record")
    args = parser.parse_args()
    if args.out.exists() and not args.force:
        raise SystemExit(f"{args.out} already exists; a freeze is written once (use --force to replace it deliberately)")
    record = build_freeze(load_dataset(args.data_dir))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(record, indent=1), encoding="utf-8")
    print(f"freeze written: {args.out}")
    print("system-under-test digest:", record["system_under_test"]["digest"])
    print("git head:", record["git"]["head"], "| uncommitted entries:", len(record["git"]["status"]))


if __name__ == "__main__":
    main()
