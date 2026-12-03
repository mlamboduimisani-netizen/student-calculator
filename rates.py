"""Live exchange rates: online first, saved copy in Postgres as the fallback.

Order of attempts: memory copy (fresh) -> database copy (fresh) -> Exchange Rate API
-> Frankfurter (European Central Bank) -> newest saved copy (marked "cached").
Nothing here is made up: if no real rates exist the app says so.
"""
import json
import threading
import time
import urllib.request
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

import config
import db

TTL_SECONDS = int(float(config.get("RATES_TTL_HOURS", "6")) * 3600)
FAIL_BACKOFF = 120  # seconds to wait before trying the online services again after a failure
MIN_CURRENCIES = 20

PRIMARY_NAME = "Exchange Rate API"
PRIMARY_URL = "https://open.er-api.com/v6/latest/USD"
BACKUP_NAME = "European Central Bank (via Frankfurter)"
BACKUP_URL = "https://api.frankfurter.dev/v1/latest?base=USD"


class RatesUnavailable(Exception):
    """No live rates and no saved copy."""


# ------------------------------------------------------------------ fetching
def _get_json(url, timeout=8):
    req = urllib.request.Request(url, headers={"User-Agent": "StudentCalculator/1.0",
                                               "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read(2000000).decode("utf-8"))


def _clean(raw):
    if not isinstance(raw, dict):
        raise ValueError("rates missing")
    out = {}
    for code, value in raw.items():
        if not (isinstance(code, str) and len(code) == 3 and code.isalpha() and code.isupper()):
            continue
        if isinstance(value, bool):
            continue
        try:
            d = Decimal(str(value))
        except InvalidOperation:
            continue
        if not d.is_finite() or d <= 0 or d >= Decimal("1e12"):
            continue
        d = d.quantize(Decimal("0.0000000001"))
        if d > 0:
            out[code] = d
    if "USD" not in out or len(out) < MIN_CURRENCIES:
        raise ValueError("too few rates")
    return out


def parse_primary(data):
    if not isinstance(data, dict) or data.get("result") != "success":
        raise ValueError("provider reported a problem")
    rates = _clean(data.get("rates"))
    stamp = data.get("time_last_update_unix")
    provider = datetime.fromtimestamp(stamp, tz=timezone.utc) if isinstance(stamp, (int, float)) else None
    return rates, provider


def parse_backup(data):
    if not isinstance(data, dict) or data.get("base") != "USD":
        raise ValueError("unexpected response")
    raw = dict(data.get("rates") or {})
    raw["USD"] = 1
    rates = _clean(raw)
    try:
        provider = datetime.strptime(str(data.get("date")), "%Y-%m-%d").replace(tzinfo=timezone.utc)
    except ValueError:
        provider = None
    return rates, provider


def fetch_live():
    problems = []
    for name, url, parser in ((PRIMARY_NAME, PRIMARY_URL, parse_primary),
                              (BACKUP_NAME, BACKUP_URL, parse_backup)):
        try:
            rates, provider = parser(_get_json(url))
            return {"rates": rates, "source": name, "provider_updated": provider}
        except Exception as e:  # noqa: network, JSON and format problems all mean "try the next one"
            problems.append("%s: %s" % (name, e))
    raise RatesUnavailable("; ".join(problems))


# ------------------------------------------------------------------- caching
_lock = threading.Lock()
_mem = None
_fail_until = 0.0


def _reset():
    """For tests."""
    global _mem, _fail_until
    _mem, _fail_until = None, 0.0


def _age(snap, now):
    return (now - snap["fetched_at"]).total_seconds()


def _wrap(snap, now):
    out = dict(snap)
    out["status"] = "live" if _age(snap, now) < TTL_SECONDS else "cached"
    return out


def get_snapshot(now=None):
    """Returns {"rates", "source", "provider_updated", "fetched_at", "status"}."""
    global _mem, _fail_until
    now = now or datetime.now(timezone.utc)
    snap = _mem
    if snap and _age(snap, now) < TTL_SECONDS:
        return _wrap(snap, now)
    with _lock:
        snap = _mem
        if snap and _age(snap, now) < TTL_SECONDS:
            return _wrap(snap, now)
        try:
            stored = db.load_rates()
        except db.DatabaseUnavailable:
            stored = None
        if stored and _age(stored, now) < TTL_SECONDS:
            _mem = stored
            return _wrap(stored, now)
        candidates = [s for s in (stored, snap) if s]
        best = max(candidates, key=lambda s: s["fetched_at"]) if candidates else None
        if time.time() < _fail_until:
            if best:
                _mem = best
                return _wrap(best, now)
            raise RatesUnavailable("The live services failed a moment ago")
        try:
            live = fetch_live()
        except RatesUnavailable:
            _fail_until = time.time() + FAIL_BACKOFF
            if best:
                _mem = best
                return _wrap(best, now)
            raise
        fresh = dict(live, fetched_at=now)
        try:
            db.save_rates(fresh["rates"], fresh["source"], fresh["provider_updated"], now)
        except db.DatabaseUnavailable:
            pass  # still usable from memory; the database may be asleep
        _mem = fresh
        _fail_until = 0.0
        return _wrap(fresh, now)
