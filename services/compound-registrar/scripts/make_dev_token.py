"""Print a short-lived dev JWT for manual testing (Swagger UI, curl). Development only.

Signs with the same secret the service uses (REGISTRAR_JWT_SECRET or .env).

    python -m scripts.make_dev_token --role CHEMIST
    python -m scripts.make_dev_token --role VIEWER --sub viewer-1 --minutes 30
"""

import argparse
from datetime import datetime, timedelta, timezone

import jwt

from app.config import Settings


def main() -> None:
    parser = argparse.ArgumentParser(description="Make a dev JWT for the Compound Registrar.")
    parser.add_argument("--role", required=True, help="CHEMIST, REGISTRAR_ADMIN or VIEWER (anything else tests 403)")
    parser.add_argument("--sub", default="dev-user", help="who the token identifies (the 'sub' claim)")
    parser.add_argument("--minutes", type=int, default=60, help="minutes until the token expires")
    args = parser.parse_args()

    settings = Settings()
    if settings.jwt_secret is None:
        raise SystemExit("REGISTRAR_JWT_SECRET is not set (environment variable or .env file).")

    now = datetime.now(timezone.utc)
    claims = {"sub": args.sub, "role": args.role, "iat": now, "exp": now + timedelta(minutes=args.minutes)}
    print(jwt.encode(claims, settings.jwt_secret.get_secret_value(), algorithm=settings.jwt_algorithm))


if __name__ == "__main__":
    main()
