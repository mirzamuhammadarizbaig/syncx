"""Create an administrator, or reset an existing one's password.

    python -m scripts.create_admin --institute demo-coaching --email you@example.com --name "Your Name"

The password is prompted for (or read from ADMIN_PASSWORD for automated deploys).
"""
from __future__ import annotations

import argparse
import getpass
import os
import sys

from pydantic import EmailStr, TypeAdapter, ValidationError
from sqlalchemy import select

from app.core.security import hash_password
from app.database.connection import get_session_factory
from app.models import Admin, AdminRole, Institute


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--institute", required=True, help="institute slug")
    parser.add_argument("--email", required=True)
    parser.add_argument("--name", required=True)
    parser.add_argument("--role", choices=[r.value for r in AdminRole], default=AdminRole.ADMIN.value)
    args = parser.parse_args()
    try:
        email = TypeAdapter(EmailStr).validate_python(args.email).lower()
    except ValidationError:
        sys.exit("Invalid email address")
    password = os.environ.get("ADMIN_PASSWORD") or getpass.getpass("Password (min 10 characters): ")
    if not 10 <= len(password) <= 128:
        sys.exit("Password must be 10-128 characters")
    with get_session_factory()() as db:
        institute = db.scalar(select(Institute).where(Institute.slug == args.institute))
        if institute is None:
            sys.exit("Unknown institute slug. Run the import first.")
        admin = db.scalar(select(Admin).where(Admin.email == email))
        if admin and admin.institute_id != institute.id:
            sys.exit("That email already belongs to another institute")
        if admin is None:
            admin = Admin(institute_id=institute.id, email=email, name=args.name, hashed_password="")
            db.add(admin)
        admin.name, admin.role, admin.hashed_password = args.name, AdminRole(args.role), hash_password(password)
        db.commit()
    print(f"Admin ready: {email} ({args.role}) for {args.institute}")


if __name__ == "__main__":
    main()
