import hmac
import threading
import time
from collections import deque

from flask import Flask, jsonify, redirect, request, send_from_directory

import calc_engine
import config
import db
import explain
import maths1
import algebra
import maths2
import maths3
import rates

app = Flask(__name__, static_folder="static")

# ----------------------------------------------------------- abuse protection
_hits = {}
_hits_lock = threading.Lock()


def _client_ip():
    forwarded = request.headers.get("X-Forwarded-For", "")
    return (forwarded.split(",")[0].strip() if forwarded else request.remote_addr) or "unknown"


def _too_many(bucket, limit, window=60):
    key = (_client_ip(), bucket)
    now = time.time()
    with _hits_lock:
        q = _hits.setdefault(key, deque())
        while q and now - q[0] > window:
            q.popleft()
        if len(q) >= limit:
            return True
        q.append(now)
        if len(_hits) > 5000:
            for k in [k for k, v in _hits.items() if not v]:
                del _hits[k]
    return False


@app.before_request
def limit_requests():
    if request.path.startswith("/api/") and _too_many("api", 240):
        return jsonify({"error": "Too many requests. Please wait a minute and try again."}), 429
    return None


@app.after_request
def security_headers(resp):
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["Referrer-Policy"] = "no-referrer"
    resp.headers["Content-Security-Policy"] = (
        "default-src 'self'; img-src 'self' data:; base-uri 'self'; frame-ancestors 'none'")
    resp.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    if request.is_secure or request.headers.get("X-Forwarded-Proto", "") == "https":
        resp.headers["Strict-Transport-Security"] = "max-age=31536000"
    if request.path.startswith("/api/"):
        resp.headers["Cache-Control"] = "no-store"
    return resp


@app.errorhandler(db.DatabaseUnavailable)
def database_down(e):
    app.logger.warning("Database unavailable: %s", e)
    return jsonify({"error": "The database is waking up. Please try again in a moment."}), 503


@app.errorhandler(rates.RatesUnavailable)
def rates_down(e):
    app.logger.warning("Rates unavailable: %s", e)
    return jsonify({"error": "Live exchange rates are not available right now and no saved rates exist yet. "
                             "Please try again in a few minutes."}), 503


@app.errorhandler(404)
def not_found(e):
    last = request.path.rsplit("/", 1)[-1]
    if request.path.startswith("/api/") or "." in last:
        return jsonify({"error": "Not found"}), 404
    return redirect("/")


@app.errorhandler(Exception)
def unexpected(e):
    from werkzeug.exceptions import HTTPException
    if isinstance(e, HTTPException):
        return e
    app.logger.exception("Unexpected error")
    return jsonify({"error": "Something went wrong. Please try again."}), 500


# ------------------------------------------------------------------ pages
@app.route("/healthz")
def healthz():
    return "ok"


@app.route("/")
def home():
    return send_from_directory("static", "index.html")


@app.route("/manifest.webmanifest")
def manifest():
    resp = send_from_directory("static", "manifest.webmanifest", mimetype="application/manifest+json")
    resp.headers["Cache-Control"] = "no-cache"
    return resp


@app.route("/sw.js")
def service_worker():
    resp = send_from_directory("static", "sw.js", mimetype="application/javascript")
    resp.headers["Service-Worker-Allowed"] = "/"
    resp.headers["Cache-Control"] = "no-cache"
    return resp


@app.route("/owner")
def owner_page():
    return send_from_directory("static", "owner.html")


# ----------------------------------------------------------- topics, settings
@app.route("/api/topics")
def topics():
    return jsonify(db.list_topics())


@app.route("/api/settings")
def settings():
    s = db.get_settings()
    return jsonify({"vat_rate": float(s["vat_rate"]), "currency_symbol": s["currency_symbol"],
                    "home_currency": s["home_currency"]})


@app.route("/api/owner/settings", methods=["PUT"])
def owner_settings():
    if not config.OWNER_PASSCODE:
        return jsonify({"error": "Owner settings are switched off. Set OWNER_PASSCODE to turn them on."}), 403
    if _too_many("owner", 10):
        return jsonify({"error": "Too many attempts. Please wait a minute."}), 429
    supplied = request.headers.get("X-Owner-Passcode", "")
    if not hmac.compare_digest(supplied.encode("utf-8"), config.OWNER_PASSCODE.encode("utf-8")):
        time.sleep(1)
        return jsonify({"error": "Wrong passcode"}), 401
    data = request.get_json(silent=True) or {}
    try:
        rate = calc_engine.validate_rate(data.get("vat_rate"))
    except calc_engine.CalcError as e:
        return jsonify({"error": str(e)}), 400
    symbol = str(data.get("currency_symbol", "")).strip()
    if not 1 <= len(symbol) <= 5 or not symbol.isprintable():
        return jsonify({"error": "Currency symbol must be 1 to 5 characters"}), 400
    home = str(data.get("home_currency", "")).strip().upper()
    if not (len(home) == 3 and home.isalpha()):
        return jsonify({"error": "Home currency must be a 3-letter code such as ZAR"}), 400
    db.update_settings(rate, symbol, home)
    return jsonify({"vat_rate": float(rate), "currency_symbol": symbol, "home_currency": home})


def _symbol():
    """Currency symbol for display; empty if the database is asleep (the maths still works)."""
    try:
        return db.get_settings()["currency_symbol"]
    except db.DatabaseUnavailable:
        return ""


# -------------------------------------------------------------- calculators
@app.route("/api/calculate", methods=["POST"])
def calculate():
    data = request.get_json(silent=True) or {}
    try:
        result = calc_engine.basic_calculate(data.get("num1"), data.get("operator"), data.get("num2"))
    except calc_engine.CalcError as e:
        return jsonify({"error": str(e)}), 400
    out = explain.basic(data.get("num1"), data.get("operator"), data.get("num2"), result)
    return jsonify(dict(out, result=result))


@app.route("/api/evaluate", methods=["POST"])
def evaluate():
    data = request.get_json(silent=True) or {}
    angle = data.get("angle", "deg")
    try:
        result = calc_engine.scientific_evaluate(data.get("expression"), angle)
    except calc_engine.CalcError as e:
        return jsonify({"error": str(e)}), 400
    out = explain.scientific(str(data.get("expression")), angle, result)
    return jsonify(dict(out, result=result))


@app.route("/api/vat", methods=["POST"])
def vat():
    data = request.get_json(silent=True) or {}
    try:
        out = calc_engine.vat_calculate(data.get("amount"), data.get("rate"), data.get("mode"))
    except calc_engine.CalcError as e:
        return jsonify({"error": str(e)}), 400
    explained = explain.vat(out, _symbol())
    return jsonify(dict(explained, net=out["net"], vat=out["vat"], total=out["total"],
                        rate=out["rate"], mode=out["mode"]))


@app.route("/api/currencies")
def currencies():
    snap = rates.get_snapshot()
    stamp = snap.get("provider_updated") or snap["fetched_at"]
    return jsonify({"currencies": sorted(snap["rates"].keys()), "status": snap["status"],
                    "source": snap["source"], "updated": stamp.strftime("%Y-%m-%d")})


@app.route("/api/currency/convert", methods=["POST"])
def currency_convert():
    data = request.get_json(silent=True) or {}
    snap = rates.get_snapshot()
    try:
        out = calc_engine.convert_currency(data.get("amount"), data.get("from"), data.get("to"), snap["rates"])
    except calc_engine.CalcError as e:
        return jsonify({"error": str(e)}), 400
    explained = explain.currency(data.get("amount"), out["from"], out["to"], snap["rates"], out, snap)
    return jsonify(dict(explained, result=out["result"], rate=out["rate"], status=snap["status"]))


@app.route("/api/discount", methods=["POST"])
def discount():
    data = request.get_json(silent=True) or {}
    try:
        r = calc_engine.discount_calculate(data)
    except calc_engine.CalcError as e:
        return jsonify({"error": str(e)}), 400
    return jsonify(explain.discount(r, _symbol()))


@app.route("/api/markup", methods=["POST"])
def markup():
    data = request.get_json(silent=True) or {}
    try:
        r = calc_engine.markup_margin_calculate(data)
    except calc_engine.CalcError as e:
        return jsonify({"error": str(e)}), 400
    return jsonify(explain.markup_margin(r, _symbol()))


@app.route("/api/profit", methods=["POST"])
def profit():
    data = request.get_json(silent=True) or {}
    try:
        r = calc_engine.profit_calculate(data)
    except calc_engine.CalcError as e:
        return jsonify({"error": str(e)}), 400
    return jsonify(explain.profit(r, _symbol()))


@app.route("/api/cost-of-sales", methods=["POST"])
def cost_of_sales():
    data = request.get_json(silent=True) or {}
    try:
        r = calc_engine.cost_of_sales_calculate(data)
    except calc_engine.CalcError as e:
        return jsonify({"error": str(e)}), 400
    return jsonify(explain.cost_of_sales(r, _symbol()))


def _accounting(calc, explainer):
    data = request.get_json(silent=True) or {}
    try:
        r = calc(data)
    except calc_engine.CalcError as e:
        return jsonify({"error": str(e)}), 400
    return jsonify(explainer(r, _symbol()))


@app.route("/api/depreciation", methods=["POST"])
def depreciation():
    return _accounting(calc_engine.depreciation_calculate, explain.depreciation)


@app.route("/api/ratio", methods=["POST"])
def ratio():
    return _accounting(calc_engine.ratio_calculate, explain.ratio)


@app.route("/api/breakeven", methods=["POST"])
def breakeven():
    return _accounting(calc_engine.breakeven_calculate, explain.breakeven)


@app.route("/api/inventory", methods=["POST"])
def inventory():
    return _accounting(calc_engine.inventory_calculate, explain.inventory)


@app.route("/api/simple-interest", methods=["POST"])
def simple_interest():
    return _accounting(calc_engine.simple_interest_calculate, explain.simple_interest)


@app.route("/api/compound-interest", methods=["POST"])
def compound_interest():
    return _accounting(calc_engine.compound_interest_calculate, explain.compound_interest)


@app.route("/api/loan", methods=["POST"])
def loan():
    return _accounting(calc_engine.loan_calculate, explain.loan)


def _maths(fn):
    data = request.get_json(silent=True) or {}
    try:
        return jsonify(fn(data))
    except calc_engine.CalcError as e:
        return jsonify({"error": str(e)}), 400


@app.route("/api/fractions", methods=["POST"])
def fractions():
    return _maths(maths1.fractions_calc)


@app.route("/api/powers", methods=["POST"])
def powers():
    return _maths(maths1.powers_calc)


@app.route("/api/logs", methods=["POST"])
def logs():
    return _maths(maths1.logs_calc)


@app.route("/api/trig", methods=["POST"])
def trig():
    return _maths(maths1.trig_calc)


@app.route("/api/linear", methods=["POST"])
def linear():
    return _maths(maths2.linear_calc)


@app.route("/api/quadratic", methods=["POST"])
def quadratic():
    return _maths(maths2.quadratic_calc)


@app.route("/api/simultaneous", methods=["POST"])
def simultaneous():
    return _maths(maths2.simultaneous_calc)


@app.route("/api/statistics", methods=["POST"])
def statistics():
    return _maths(maths2.statistics_calc)


@app.route("/api/complex", methods=["POST"])
def complex_numbers():
    return _maths(maths2.complex_calc)


@app.route("/api/algebra", methods=["POST"])
def algebra_route():
    return _maths(algebra.algebra_calc)


@app.route("/api/functions", methods=["POST"])
def functions_route():
    return _maths(maths3.functions_calc)


@app.route("/api/coordinate", methods=["POST"])
def coordinate_route():
    return _maths(maths3.coordinate_calc)


@app.route("/api/graph", methods=["POST"])
def graph_route():
    return _maths(maths3.graph_calc)


@app.route("/api/units")
def units():
    return jsonify(calc_engine.units_catalog())


@app.route("/api/unit/convert", methods=["POST"])
def unit_convert():
    data = request.get_json(silent=True) or {}
    try:
        out = calc_engine.unit_convert(data.get("category"), data.get("amount"),
                                       data.get("from"), data.get("to"))
    except calc_engine.CalcError as e:
        return jsonify({"error": str(e)}), 400
    explained = explain.unit(data.get("category"), data.get("amount"), data.get("from"), data.get("to"),
                             out["result"])
    return jsonify(dict(explained, result=out["result"]))


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
