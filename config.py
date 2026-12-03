"""Settings come from environment variables (cloud) or the .env file (your PC)."""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ENV_PATH = os.path.join(BASE_DIR, ".env")


def _load(path):
    values = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                values[key.strip()] = value.strip()
    return values


_FILE = _load(ENV_PATH)


def get(name, default=""):
    return os.environ.get(name) or _FILE.get(name) or default


DATABASE_URL = get("DATABASE_URL")
DB_CONFIG = {
    "host": get("DB_HOST", "localhost"),
    "port": int(get("DB_PORT", "5432")),
    "dbname": get("DB_NAME", "student_calculator"),
    "user": get("DB_USER", "calc_app"),
    "password": get("DB_PASSWORD"),
}
OWNER_PASSCODE = get("OWNER_PASSCODE")


def db_configured():
    return bool(DATABASE_URL or DB_CONFIG["password"])
