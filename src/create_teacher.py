import getpass
import json
import os
import secrets
from pathlib import Path

from app import PBKDF2_ITERATIONS, TEACHERS_FILE, hash_password


def main() -> None:
    username = input("Teacher username: ").strip()
    if not username:
        raise SystemExit("Username cannot be empty.")

    password = getpass.getpass("Teacher password: ")
    confirmation = getpass.getpass("Confirm password: ")
    if not password:
        raise SystemExit("Password cannot be empty.")
    if password != confirmation:
        raise SystemExit("Passwords do not match.")

    if TEACHERS_FILE.exists():
        credentials = json.loads(TEACHERS_FILE.read_text(encoding="utf-8"))
        if not isinstance(credentials, dict) or not isinstance(credentials.get("teachers"), list):
            raise SystemExit("Teacher credentials configuration is invalid.")
    else:
        credentials = {"teachers": []}

    salt = secrets.token_bytes(16)
    teacher = {
        "username": username,
        "salt": salt.hex(),
        "password_hash": hash_password(password, salt),
        "iterations": PBKDF2_ITERATIONS
    }
    credentials["teachers"] = [
        existing for existing in credentials["teachers"] if existing.get("username") != username
    ]
    credentials["teachers"].append(teacher)

    TEACHERS_FILE.parent.mkdir(parents=True, exist_ok=True)
    TEACHERS_FILE.write_text(json.dumps(credentials, indent=2) + "\n", encoding="utf-8")
    if os.name == "posix":
        TEACHERS_FILE.chmod(0o600)
    print(f"Teacher '{username}' saved to {TEACHERS_FILE}.")


if __name__ == "__main__":
    main()
