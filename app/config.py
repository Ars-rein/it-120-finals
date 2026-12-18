"""All settings come from environment variables. No secrets live in the code."""
import os


def _required(name):
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"Environment variable {name} is not set. See .env.example.")
    return value


def load_config():
    backend = os.environ.get("REPOSITORY_BACKEND", "postgres")
    if backend not in ("postgres", "memory"):
        raise RuntimeError("REPOSITORY_BACKEND must be 'postgres' or 'memory'.")
    config = {
        "SECRET_KEY": _required("SECRET_KEY"),
        "REPOSITORY_BACKEND": backend,
        "UPLOAD_DIR": os.environ.get("UPLOAD_DIR", "/data/uploads"),
        "MAX_CONTENT_LENGTH": int(os.environ.get("MAX_UPLOAD_MB", "25")) * 1024 * 1024,
        "SESSION_COOKIE_SAMESITE": "Lax",
        "WTF_CSRF_TIME_LIMIT": None,  # the token lasts as long as the session
    }
    if backend == "postgres":
        config["DATABASE"] = {
            "host": os.environ.get("DB_HOST", "db"),
            "port": os.environ.get("DB_PORT", "5432"),
            "dbname": _required("DB_NAME"),
            "user": _required("DB_USER"),
            "password": _required("DB_PASSWORD"),
        }
    return config
