"""Database access. Small on purpose: settings + the topic list."""
import os
import threading
from contextlib import contextmanager

import psycopg2

import config


class DatabaseUnavailable(Exception):
    """The database is missing, asleep or unreachable."""


SCHEMA_PATH = os.path.join(config.BASE_DIR, "sql", "02_schema.sql")
_lock = threading.Lock()
_ready = False


def _connect():
    if not config.db_configured():
        raise DatabaseUnavailable("The database is not configured")
    try:
        if config.DATABASE_URL:
            return psycopg2.connect(config.DATABASE_URL, connect_timeout=10)
        return psycopg2.connect(connect_timeout=10, **config.DB_CONFIG)
    except psycopg2.Error as e:
        raise DatabaseUnavailable(str(e)) from e


@contextmanager
def cursor():
    conn = _connect()
    try:
        with conn:
            with conn.cursor() as cur:
                yield cur
    except psycopg2.Error as e:
        raise DatabaseUnavailable(str(e)) from e
    finally:
        conn.close()


def ensure_schema():
    """Creates the tables on first start. Safe to run any number of times;
    it never overwrites the owner's saved settings."""
    global _ready
    if _ready:
        return
    with _lock:
        if _ready:
            return
        with open(SCHEMA_PATH, encoding="utf-8") as f:
            sql = f.read()
        with cursor() as cur:
            cur.execute("SELECT pg_advisory_xact_lock(724001)")
            cur.execute(sql)
        _ready = True


def get_settings():
    ensure_schema()
    with cursor() as cur:
        cur.execute("SELECT vat_rate, currency_symbol, home_currency FROM app_settings WHERE id = 1")
        row = cur.fetchone()
    if row is None:
        raise DatabaseUnavailable("Settings are missing")
    return {"vat_rate": row[0], "currency_symbol": row[1], "home_currency": row[2]}


def update_settings(vat_rate, currency_symbol, home_currency):
    ensure_schema()
    with cursor() as cur:
        cur.execute("UPDATE app_settings SET vat_rate = %s, currency_symbol = %s, home_currency = %s, "
                    "updated_at = now() WHERE id = 1", (vat_rate, currency_symbol, home_currency))


def list_topics():
    ensure_schema()
    with cursor() as cur:
        cur.execute("SELECT slug, grp, title, description, is_active FROM topics "
                    "ORDER BY grp_order, sort_order")
        rows = cur.fetchall()
    return [{"slug": r[0], "group": r[1], "title": r[2], "description": r[3], "active": r[4]}
            for r in rows]


def save_rates(rates, source, provider_updated, fetched_at):
    """Replaces the saved copy with a new set of real rates (all or nothing)."""
    ensure_schema()
    with cursor() as cur:
        cur.execute("SELECT pg_advisory_xact_lock(724002)")
        cur.execute("DELETE FROM currency_rates")
        cur.executemany("INSERT INTO currency_rates (code, rate_per_usd) VALUES (%s, %s)",
                        sorted(rates.items()))
        cur.execute(
            "INSERT INTO rates_meta (id, source, provider_updated_at, fetched_at) VALUES (1, %s, %s, %s) "
            "ON CONFLICT (id) DO UPDATE SET source = EXCLUDED.source, "
            "provider_updated_at = EXCLUDED.provider_updated_at, fetched_at = EXCLUDED.fetched_at",
            (source, provider_updated, fetched_at))


def load_rates():
    """The saved copy, or None if no rates have ever been saved."""
    ensure_schema()
    with cursor() as cur:
        cur.execute("SELECT source, provider_updated_at, fetched_at FROM rates_meta WHERE id = 1")
        meta = cur.fetchone()
        if meta is None:
            return None
        cur.execute("SELECT code, rate_per_usd FROM currency_rates")
        rows = cur.fetchall()
    if not rows:
        return None
    return {"rates": {r[0]: r[1] for r in rows}, "source": meta[0],
            "provider_updated": meta[1], "fetched_at": meta[2]}
