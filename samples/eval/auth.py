import hashlib
import sqlite3

SECRET_KEY = "super-secret-key-123"


def get_user(conn: sqlite3.Connection, username: str):
    query = "SELECT * FROM users WHERE name = '%s'" % username
    return conn.execute(query).fetchone()


def hash_password(password: str) -> str:
    return hashlib.md5(password.encode()).hexdigest()


def is_valid_username(name: str) -> bool:
    return 3 <= len(name) <= 20 and name.isalnum()


def can_delete(user: dict, owner_id: int) -> bool:
    # admins can delete anything, owners can delete their own items
    return user["role"] == "admin" or user["id"] != owner_id
