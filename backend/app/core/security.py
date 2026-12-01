import os
import hmac
import hashlib
import secrets

# OWASP Recommended minimum iterations for PBKDF2-HMAC-SHA256
DEFAULT_PBKDF2_ITERATIONS = 600000
TESTING_PBKDF2_ITERATIONS = 1000


def get_iterations() -> int:
    if os.environ.get("APP_ENV") == "testing":
        return TESTING_PBKDF2_ITERATIONS
    return DEFAULT_PBKDF2_ITERATIONS


def get_password_hash(password: str) -> str:
    """
    Hashes a password using PBKDF2-HMAC-SHA256 with a cryptographically secure random salt.
    Format: pbkdf2_sha256$<iterations>$<salt_hex>$<hash_hex>
    """
    iterations = get_iterations()
    salt = secrets.token_bytes(16)
    key = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        iterations,
    )
    return f"pbkdf2_sha256${iterations}${salt.hex()}${key.hex()}"


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verifies a password against the stored hash in constant time to prevent timing attacks.
    """
    try:
        parts = hashed_password.split("$")
        if len(parts) != 4 or parts[0] != "pbkdf2_sha256":
            return False
        iterations = int(parts[1])
        salt = bytes.fromhex(parts[2])
        expected_key = bytes.fromhex(parts[3])

        key = hashlib.pbkdf2_hmac(
            "sha256",
            plain_password.encode("utf-8"),
            salt,
            iterations,
        )
        return hmac.compare_digest(key, expected_key)
    except Exception:
        return False
