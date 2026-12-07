"""Create (or reset) an admin account. Admins cannot sign up through the app.

    python scripts/create_admin.py --username jessica --name "Jessica" --email you@example.edu
You will be asked for the password; it is stored only as a bcrypt hash.
"""
import argparse
import getpass
import os

import _bootstrap  # noqa: F401
import streamlit_authenticator as stauth
from pony import db


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--username", required=True)
    p.add_argument("--name", required=True)
    p.add_argument("--email", required=True)
    a = p.parse_args()
    pw = os.environ.get("PONY_ADMIN_PASSWORD") or getpass.getpass("New admin password: ")
    if len(pw) < 10:
        raise SystemExit("Use at least 10 characters for an admin password.")
    hashed = stauth.Hasher.hash(pw)
    with db.transaction() as conn, conn.cursor() as cur:
        cur.execute("""INSERT INTO users (username, email, display_name, password_hash, role)
                       VALUES (%s, %s, %s, %s, 'admin')
                       ON DUPLICATE KEY UPDATE password_hash = VALUES(password_hash),
                                               display_name = VALUES(display_name), role = 'admin'""",
                    (a.username, a.email, a.name, hashed))
    print(f"Admin account '{a.username}' is ready.")


if __name__ == "__main__":
    main()
