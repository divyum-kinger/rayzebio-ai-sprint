"""Print a short-lived dev JWT for manual testing (Swagger UI, curl). Development only.

Signs with the same secret the service uses (ONERAYZE_JWT_SECRET or .env). The token carries
BOTH a `roles` list and a `role` claim (the first role), so the same token also works with
services that read only a single `role` (Team A's Compound Registrar does).

    python -m scripts.make_dev_token --roles QA
    python -m scripts.make_dev_token --roles MANUFACTURING CLINICAL --sub dev-user-2
    python -m scripts.make_dev_token --roles INTERN        # unknown role: every endpoint gives 403
"""

import argparse
import sys
from datetime import datetime, timedelta, timezone

import jwt

from app.config import Settings


def main() -> None:
    parser = argparse.ArgumentParser(description="Make a dev JWT for the OneRayze assistant.")
    parser.add_argument("--roles", nargs="+", required=True, help="EMPLOYEE, MANUFACTURING, CLINICAL, QA (anything else tests 403)")
    parser.add_argument("--sub", default="dev-user", help="who the token identifies (the 'sub' claim)")
    parser.add_argument("--minutes", type=int, default=60, help="minutes until the token expires")
    args = parser.parse_args()

    settings = Settings()
    if settings.jwt_secret is None:
        raise SystemExit("ONERAYZE_JWT_SECRET is not set (environment variable or .env file).")

    now = datetime.now(timezone.utc)
    claims = {
        "sub": args.sub,
        "roles": args.roles,
        "role": args.roles[0],
        "iat": now,
        "exp": now + timedelta(minutes=args.minutes),
    }
    token = jwt.encode(claims, settings.jwt_secret.get_secret_value(), algorithm=settings.jwt_algorithm)
    sys.stdout.write(token + "\n")  # the token is this script's output (not a log line)


if __name__ == "__main__":
    main()
