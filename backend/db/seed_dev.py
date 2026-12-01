"""Seed a dev organization and its admin account (B1 bootstrap).

Open signup is retired (DEC-003), so until invitations flow from a real
admin, this script is the only way to get an account. Idempotent: re-running
updates the org name and skips the admin if the email already exists.

Env overrides: SEED_ORG_NAME, SEED_ADMIN_EMAIL, SEED_ADMIN_PASSWORD.
Run inside the compose backend: docker compose exec backend python db/seed_dev.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env"))

import auth_store  # noqa: E402
import db  # noqa: E402

ORG_NAME = os.getenv("SEED_ORG_NAME", "Cookies-n-Cream Dev")
ADMIN_EMAIL = os.getenv("SEED_ADMIN_EMAIL", "admin@dev.local")
ADMIN_PASSWORD = os.getenv("SEED_ADMIN_PASSWORD", "dev-admin-123")


def main() -> None:
    password_hash = auth_store.hash_password(ADMIN_PASSWORD)
    with db.transaction() as cur:
        cur.execute(
            """
            insert into organizations (name)
            values (%s)
            on conflict (name) do update set name = excluded.name
            returning id
            """,
            (ORG_NAME,),
        )
        org_id = cur.fetchone()["id"]

        cur.execute(
            "select id from users where lower(email) = lower(%s)",
            (ADMIN_EMAIL,),
        )
        existing = cur.fetchone()
        if existing is not None:
            print(f"Admin {ADMIN_EMAIL!r} already exists — skipped.")
            print(f"Organization: {ORG_NAME!r} ({org_id})")
            return

        cur.execute(
            """
            insert into users (email, password_hash)
            values (%s, %s)
            returning id
            """,
            (ADMIN_EMAIL, password_hash),
        )
        user_id = cur.fetchone()["id"]
        cur.execute(
            """
            insert into profiles (id, org_id, full_name, role)
            values (%s, %s, %s, 'admin')
            """,
            (user_id, org_id, "Dev Admin"),
        )

    print(f"Organization: {ORG_NAME!r} ({org_id})")
    print(f"Admin account: {ADMIN_EMAIL} (password from SEED_ADMIN_PASSWORD)")


if __name__ == "__main__":
    main()
