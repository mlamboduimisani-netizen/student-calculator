"""Maths I: fractions, powers and roots, logarithms, trigonometry.

Every function takes the form fields (a dict) and returns
{"answer", "working", "learn", "summary"}, or raises CalcError with a friendly message.
Working is built from the real numbers of the calculation (nothing is pre-written).
"""
import math
import re
from decimal import Decimal, InvalidOperation, localcontext, ROUND_HALF_UP
from fractions import Fraction

import calc_engine as ce
from calc_engine import CalcError
from explain import _result

_SUP = str.maketrans("0123456789-", "\u2070\u00b9\u00b2\u00b3\u2074\u2075\u2076\u2077\u2078\u2079\u207b")
_SUB = str.maketrans("0123456789", "\u2080\u2081\u2082\u2083\u2084\u2085\u2086\u2087\u2088\u2089")


def _sup(n):
    return str(n).translate(_SUP)


def _g(x, places=8):
    """Float -> tidy text: 0.50000000 -> 0.5, -0.0 -> 0"""
    s = ("%." + str(places) + "f") % round(float(x), places)
    if "." in s:
        s = s.rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def _paren(n):
    return "(%s)" % n if n < 0 else str(n)


# =================================================================== FRACTIONS
_MIXED = re.compile(r"^(-?)(\d{1,9})\s+(\d{1,9})\s*/\s*(\d{1,9})$", re.ASCII)
_SIMPLE = re.compile(r"^(-?\d{1,9})\s*/\s*(\d{1,9})$", re.ASCII)
_WHOLE = re.compile(r"^-?\d{1,9}$", re.ASCII)
_DECIMAL = re.compile(r"^-?\d{0,9}\.\d{1,9}$", re.ASCII)


def parse_fraction(text, label="Number"):
    t = "" if text is None else str(text).strip().replace(",", ".")
    m = _MIXED.match(t)
    if m:
        sign = -1 if m.group(1) else 1
        whole, num, den = int(m.group(2)), int(m.group(3)), int(m.group(4))
        if den == 0:
            raise CalcError(label + ": the denominator cannot be zero")
        n = sign * (whole * den + num)
        return {"value": Fraction(n, den), "kind": "mixed", "n": n, "d": den, "text": t,
                "parts": (sign * whole, num, den)}
    m = _SIMPLE.match(t)
    if m:
        n, d = int(m.group(1)), int(m.group(2))
        if d == 0:
            raise CalcError(label + ": the denominator cannot be zero")
        return {"value": Fraction(n, d), "kind": "fraction", "n": n, "d": d, "text": "%d/%d" % (n, d)}
    if _WHOLE.match(t):
        n = int(t)
        return {"value": Fraction(n), "kind": "whole", "n": n, "d": 1, "text": str(n)}
    if _DECIMAL.match(t):
        fr = Fraction(Decimal(t))
        return {"value": fr, "kind": "decimal", "n": fr.numerator, "d": fr.denominator, "text": t}
    raise CalcError("%s: enter a fraction like 3/4, a mixed number like 1 1/2, a whole number or a decimal" % label)


def _fr(f):
    return str(f.numerator) if f.denominator == 1 else "%d/%d" % (f.numerator, f.denominator)


def _mixed(f):
    """Improper fraction as a mixed number, or None."""
    if f.denominator == 1 or abs(f.numerator) < f.denominator:
        return None
    sign = "-" if f < 0 else ""
    whole, rem = divmod(abs(f.numerator), f.denominator)
    return "%s%d %d/%d" % (sign, whole, rem, f.denominator)


def _decimal_text(f, places=8):
    """(text, recurs) - exact when the decimal ends, otherwise rounded."""
    if abs(f.numerator) // f.denominator >= 10 ** 40 or f.denominator >= 10 ** 40:
        with localcontext() as ctx:
            ctx.prec = 12
            return "about " + format(Decimal(f.numerator) / Decimal(f.denominator), ".6E"), True
    d = f.denominator
    for p in (2, 5):
        while d % p == 0:
            d //= p
    with localcontext() as ctx:
        ctx.prec = 80
        val = Decimal(f.numerator) / Decimal(f.denominator)
        if d == 1:
            return format(val.normalize(), "f"), False
        return format(val.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP), "f"), True


def _dec_row(f, places=8):
    text, recurs = _decimal_text(f, places)
    return text + (" (rounded, the decimal recurs)" if recurs else "")


def _operand_lines(p, label):
    lines = []
    if p["kind"] == "mixed":
        whole, num, den = p["parts"]
        lines.append("%s: %s = (%d \u00d7 %d + %d) \u00f7 %d = %d/%d"
                     % (label, p["text"], abs(whole), den, num, den, p["n"], den))
    elif p["kind"] == "decimal":
        digits = p["text"].lstrip("-").replace(".", "")
        k = len(p["text"].split(".")[1])
        lines.append("%s: %s = %s/%d = %s" % (label, p["text"], ("-" if p["text"].startswith("-") else "") + str(int(digits)),
                                              10 ** k, _fr(p["value"])))
    return lines


def _simplify_lines(n, d):
    """Working lines that reduce n/d, and the reduced Fraction."""
    f = Fraction(n, d)
    if n == 0:
        return ["0 divided by %d is 0." % d], f
    g = math.gcd(abs(n), d)
    if g == 1:
        return ["gcd(%d, %d) = 1, so %s is already in its simplest form." % (abs(n), d, _fr(f))], f
    return ["gcd(%d, %d) = %d. Divide the top and the bottom by %d: %d \u00f7 %d = %d and %d \u00f7 %d = %d, so %s."
            % (abs(n), d, g, g, n, g, n // g, d, g, d // g, _fr(f))], f


def _mixed_lines(f):
    m = _mixed(f)
    if not m:
        return []
    whole, rem = divmod(abs(f.numerator), f.denominator)
    return ["%s is an improper fraction. %d \u00f7 %d = %d remainder %d, so it is %s."
            % (_fr(f), abs(f.numerator), f.denominator, whole, rem, m)]


def _fraction_answer(f):
    rows = [["Answer", _fr(f)]]
    if _mixed(f):
        rows.append(["Mixed number", _mixed(f)])
    rows.append(["Decimal", _dec_row(f)])
    return rows


_FRACTION_LEARN = {
    "add": ("Adding and subtracting fractions",
            "Fractions can only be added or subtracted when they have the same denominator, so first find a common denominator.",
            "a/b + c/d = (a\u00d7k + c\u00d7m) \u00f7 LCD, where LCD = lowest common denominator"),
    "multiply": ("Multiplying fractions", "Multiply the tops together and the bottoms together, then simplify.",
                 "a/b \u00d7 c/d = (a \u00d7 c) \u00f7 (b \u00d7 d)"),
    "divide": ("Dividing fractions", "Keep the first fraction, change \u00f7 to \u00d7 and flip the second fraction upside down.",
               "a/b \u00f7 c/d = a/b \u00d7 d/c"),
    "simplify": ("Simplifying fractions", "Divide the top and the bottom by the same number, their greatest common divisor (gcd).",
                 "a/b = (a \u00f7 gcd) \u00f7 (b \u00f7 gcd)"),
    "convert": ("Fractions, decimals and percentages",
                "A fraction is a division. Divide the top by the bottom to get a decimal, and multiply by 100 for a percentage.",
                "decimal = top \u00f7 bottom\npercentage = decimal \u00d7 100"),
}


def fractions_calc(v):
    v = v if isinstance(v, dict) else {}
    mode = v.get("mode")
    if mode not in ("add", "subtract", "multiply", "divide", "simplify", "convert"):
        raise CalcError("Invalid fraction operation")
    a = parse_fraction(v.get("a"), "First fraction")
    working = _operand_lines(a, "First")
    sections = []
    if mode in ("add", "subtract", "multiply", "divide"):
        b = parse_fraction(v.get("b"), "Second fraction")
        working += _operand_lines(b, "Second")
        n1, d1, n2, d2 = a["n"], a["d"], b["n"], b["d"]
        f1, f2 = Fraction(n1, d1), Fraction(n2, d2)
        if mode in ("add", "subtract"):
            sym = "+" if mode == "add" else "\u2212"
            lcd = d1 * d2 // math.gcd(d1, d2)
            k1, k2 = lcd // d1, lcd // d2
            t1, t2 = n1 * k1, n2 * k2
            top = t1 + t2 if mode == "add" else t1 - t2
            working += [
                "Lowest common denominator (LCD) of %d and %d = %d" % (d1, d2, lcd),
                "%d/%d = (%d \u00d7 %d)/(%d \u00d7 %d) = %d/%d" % (n1, d1, n1, k1, d1, k1, t1, lcd),
                "%d/%d = (%d \u00d7 %d)/(%d \u00d7 %d) = %d/%d" % (n2, d2, n2, k2, d2, k2, t2, lcd),
                "Now the denominators are equal, so work with the tops: %d/%d %s %d/%d = (%d %s %s)/%d = %d/%d"
                % (t1, lcd, sym, t2, lcd, t1, sym, _paren(t2), lcd, top, lcd),
            ]
            result = Fraction(top, lcd)
            lines, result = _simplify_lines(top, lcd)
            working += lines
            title = "%s %s %s" % (_fr(f1), sym, _fr(f2))
        elif mode == "multiply":
            top, bottom = n1 * n2, d1 * d2
            working.append("Multiply the tops and the bottoms: (%s \u00d7 %s)/(%d \u00d7 %d) = %d/%d"
                           % (_paren(n1), _paren(n2), d1, d2, top, bottom))
            lines, result = _simplify_lines(top, bottom)
            working += lines
            title = "%s \u00d7 %s" % (_fr(f1), _fr(f2))
        else:
            if n2 == 0:
                raise CalcError("You cannot divide by zero")
            flip_n, flip_d = (d2, n2) if n2 > 0 else (-d2, -n2)
            working.append("Keep, change, flip: %d/%d \u00f7 %d/%d = %d/%d \u00d7 %d/%d" % (n1, d1, n2, d2, n1, d1, flip_n, flip_d))
            top, bottom = n1 * flip_n, d1 * flip_d
            working.append("Multiply the tops and the bottoms: (%s \u00d7 %s)/(%d \u00d7 %d) = %d/%d"
                           % (_paren(n1), _paren(flip_n), d1, flip_d, top, bottom))
            lines, result = _simplify_lines(top, bottom)
            working += lines
            title = "%s \u00f7 %s" % (_fr(f1), _fr(f2))
        working += _mixed_lines(result)
        working.append("As a decimal: %s" % _dec_row(result))
        sections.append(dict(zip(("heading", "text", "formula"), _FRACTION_LEARN["add" if mode in ("add", "subtract") else mode])))
        answer = _fraction_answer(result)
        summary = "%s = %s" % (title, _fr(result))
    elif mode == "simplify":
        lines, result = _simplify_lines(a["n"], a["d"])
        working += lines
        working += _mixed_lines(result)
        sections.append(dict(zip(("heading", "text", "formula"), _FRACTION_LEARN["simplify"])))
        answer = _fraction_answer(result)
        summary = "%s simplified = %s" % (_fr(Fraction(a["n"], a["d"])) if a["kind"] != "fraction" else a["text"], _fr(result))
    else:
        f = a["value"]
        lines, result = _simplify_lines(a["n"], a["d"])
        working += lines
        working += _mixed_lines(result)
        text, recurs = _decimal_text(result)
        working.append("Decimal = top \u00f7 bottom = %d \u00f7 %d = %s%s" % (result.numerator, result.denominator, text,
                                                                         " (rounded; the digits keep repeating)" if recurs else ""))
        pct_text, pct_recurs = _decimal_text(result * 100, 6)
        working.append("Percentage = decimal \u00d7 100 = %s \u00d7 100 = %s%%" % (text, pct_text))
        sections.append(dict(zip(("heading", "text", "formula"), _FRACTION_LEARN["convert"])))
        answer = _fraction_answer(result) + [["Percentage", pct_text + "%" + (" (rounded)" if pct_recurs else "")]]
        summary = "%s = %s = %s%%" % (_fr(result), text, pct_text)
    sections += [
        {"heading": "Improper fractions and mixed numbers",
         "text": "When the top is bigger than the bottom the fraction is improper. Divide to write it as a whole number and a fraction.",
         "formula": "7/4 = 1 3/4  (7 \u00f7 4 = 1 remainder 3)"},
        {"heading": "Mixed numbers in a calculation",
         "text": "Turn a mixed number into an improper fraction first.",
         "formula": "1 1/2 = (1 \u00d7 2 + 1) \u00f7 2 = 3/2"},
    ]
    return _result(answer, working, sections, summary)


# ============================================================ POWERS AND ROOTS
def _factor(n):
    f, d = {}, 2
    while d * d <= n:
        while n % d == 0:
            f[d] = f.get(d, 0) + 1
            n //= d
        d += 1 if d == 2 else 2
    if n > 1:
        f[n] = f.get(n, 0) + 1
    return f


def _iroot(m, n):
    """Exact integer nth root of m, or None."""
    r = int(round(m ** (1.0 / n)))
    for c in (r - 1, r, r + 1):
        if c >= 0 and c ** n == m:
            return c
    return None


def _big(f):
    """Fraction -> display text (whole numbers exactly, huge ones in scientific form)."""
    if f.denominator == 1:
        s = str(f.numerator)
        if len(s.lstrip("-")) <= 30:
            return s
        with localcontext() as ctx:
            ctx.prec = 10
            return "a number with %d digits (about %s)" % (len(s.lstrip("-")), format(Decimal(f.numerator), ".6E"))
    if len(str(abs(f.numerator))) + len(str(f.denominator)) > 60:
        with localcontext() as ctx:
            ctx.prec = 12
            return "a fraction with very large numbers (about %s)" % format(Decimal(f.numerator) / Decimal(f.denominator), ".6E")
    return _fr(f)


def _int_exponent(text, label, lo, hi):
    t = "" if text is None else str(text).strip()
    if not re.match(r"^-?\d{1,4}$", t, re.ASCII):
        raise CalcError(label + " must be a whole number")
    n = int(t)
    if not lo <= n <= hi:
        raise CalcError("%s must be between %d and %d" % (label, lo, hi))
    return n


def _small_number(text, label):
    p = parse_fraction(text, label)
    return p


_ROOT_NAME = {2: "square root", 3: "cube root"}


def _root_sign(n):
    return "\u221a" if n == 2 else ("\u221b" if n == 3 else _sup(n) + "\u221a")


def _surd_text(k, r, n, neg):
    sign = "-" if neg else ""
    if r == 1:
        return sign + str(k)
    return "%s%s%s%d" % (sign, str(k) if k > 1 else "", _root_sign(n), r)


def powers_calc(v):
    v = v if isinstance(v, dict) else {}
    mode = v.get("mode")
    if mode == "power":
        return _power(v)
    if mode == "root":
        return _root(v)
    raise CalcError("Invalid choice")


def _power(v):
    base = parse_fraction(v.get("base"), "Base")
    e = _int_exponent(v.get("exponent"), "Exponent", -50, 50)
    b = base["value"]
    shown = _fr(b) if base["kind"] != "decimal" else base["text"]
    bshow = "(%s)" % shown if b < 0 or b.denominator != 1 else shown
    if b == 0 and e == 0:
        raise CalcError("0 to the power 0 is undefined")
    if b == 0 and e < 0:
        raise CalcError("0 to a negative power is undefined (it would mean dividing by zero)")
    result = b ** e
    working = []
    if e == 0:
        working.append("Any number (except 0) to the power 0 equals 1, so %s%s = 1" % (bshow, _sup(0)))
    elif e > 0:
        if e <= 8:
            working.append("%s%s = %s = %s" % (bshow, _sup(e), " \u00d7 ".join([bshow] * e), _big(result)))
        else:
            working.append("%s%s means %s multiplied by itself %d times = %s" % (bshow, _sup(e), bshow, e, _big(result)))
        if b.denominator != 1:
            working.append("For a fraction, raise the top and the bottom to the power: (%d/%d)%s = %d%s/%d%s = %s"
                           % (b.numerator, b.denominator, _sup(e), b.numerator, _sup(e), b.denominator, _sup(e), _big(result)))
        if b < 0:
            working.append("A negative number to an %s power is %s." % ("even" if e % 2 == 0 else "odd",
                                                                          "positive" if e % 2 == 0 else "negative"))
    else:
        pos = b ** (-e)
        working.append("A negative exponent means the reciprocal: %s%s = 1 \u00f7 %s%s" % (bshow, _sup(e), bshow, _sup(-e)))
        working.append("%s%s = %s, so %s%s = 1 \u00f7 %s = %s" % (bshow, _sup(-e), _big(pos), bshow, _sup(e), _big(pos), _big(result)))
    working.append("As a decimal: %s" % _dec_row(result) if result.denominator != 1 else "Answer: %s" % _big(result))
    answer = [["Expression", "%s%s" % (bshow, _sup(e))], ["Answer", _big(result)]]
    if result.denominator != 1:
        answer.append(["Decimal", _dec_row(result)])
    sections = [
        {"heading": "What is a power?", "text": "A power says how many times to multiply a number by itself. The small raised number is the exponent.",
         "formula": "a\u207f = a \u00d7 a \u00d7 ... \u00d7 a  (n times)"},
        {"heading": "Laws of exponents", "text": "These rules help you simplify powers with the same base.",
         "formula": "a\u1d50 \u00d7 a\u207f = a\u1d50\u207a\u207f\na\u1d50 \u00f7 a\u207f = a\u1d50\u207b\u207f\n(a\u1d50)\u207f = a\u1d50\u207f"},
        {"heading": "Zero and negative exponents", "text": "Any number except 0 to the power 0 is 1. A negative exponent means 'one over'.",
         "formula": "a\u2070 = 1\na\u207b\u207f = 1 \u00f7 a\u207f"},
    ]
    return _result(answer, working, sections, "%s%s = %s" % (bshow, _sup(e), _big(result)))


def _root(v):
    n = _int_exponent(v.get("index") if v.get("index") not in (None, "") else "2", "Root", 2, 10)
    p = parse_fraction(v.get("radicand"), "Number")
    x = p["value"]
    name = _ROOT_NAME.get(n, "%d%s root" % (n, "th" if n not in (1, 2, 3) else ""))
    sign = _root_sign(n)
    if x < 0 and n % 2 == 0:
        raise CalcError("A negative number has no real %s" % name)
    neg = x < 0
    ax = -x if neg else x
    working, approx = [], None
    inner = p["text"] if p["kind"] == "decimal" else _fr(x)
    xs = "(%s)" % inner if (neg or "/" in inner) else inner
    with localcontext() as ctx:
        ctx.prec = 60
        approx = (Decimal(ax.numerator) / Decimal(ax.denominator)) ** (Decimal(1) / n)
        if neg:
            approx = -approx
    dec = format(approx.quantize(Decimal("0.00000001"), rounding=ROUND_HALF_UP).normalize(), "f")
    exact = None
    if ax.denominator == 1:
        m = ax.numerator
        if m > 999999999:
            raise CalcError("Use a whole number up to 999 999 999")
        if m in (0, 1):
            exact, k, r = Fraction(m), m, 1
            working.append("%s%s = %d" % (sign, m, m))
        else:
            fac = _factor(m)
            k, r = 1, 1
            for pr, ex in fac.items():
                k *= pr ** (ex // n)
                r *= pr ** (ex % n)
            fac_text = " \u00d7 ".join(("%d%s" % (pr, _sup(ex)) if ex > 1 else str(pr)) for pr, ex in sorted(fac.items()))
            working.append("Write %d as a product of prime factors: %d = %s" % (m, m, fac_text))
            parts = []
            for pr, ex in sorted(fac.items()):
                if ex // n:
                    parts.append("%d%s has %d group%s of %d equal factors, so %d comes out of the root"
                                 % (pr, _sup(ex) if ex > 1 else "", ex // n, "s" if ex // n > 1 else "", n, pr ** (ex // n)))
            if parts:
                working.append("Each group of %d equal factors comes out of the %s sign as one factor: %s." % (n, name, "; ".join(parts)))
                working.append("What comes out: %d. What stays inside: %d." % (k, r))
            else:
                working.append("No prime factor appears %d or more times, so nothing can come out of the %s sign." % (n, name))
            if r == 1:
                exact = Fraction(k)
        surd = _surd_text(k, r, n, neg)
        if exact is not None:
            working.append("%s%s = %s%s" % (sign, xs, "-" if neg else "", k))
            working.append("Check: %s%s = %s" % ("(-%d)" % k if neg else str(k), _sup(n), xs))
            shown = ("-" if neg else "") + str(k)
        else:
            working.append("%s%s = %s" % (sign, xs, surd))
            working.append("As a decimal: %s \u2248 %s" % (surd, dec))
            shown = "%s (about %s)" % (surd, dec)
        answer = [["Expression", "%s%s" % (sign, xs)], ["Answer", shown]]
        if exact is None:
            answer.append(["Decimal (8 d.p.)", dec])
    else:
        rn, rd = _iroot(ax.numerator, n), _iroot(ax.denominator, n)
        if rn is not None and rd is not None:
            exact = Fraction(rn, rd) * (-1 if neg else 1)
            working.append("Take the %s of the top and of the bottom: %s%d/%s%d = %d/%d" % (name, sign, ax.numerator, sign, ax.denominator, rn, rd))
            working.append("Answer: %s, which is %s as a decimal" % (_fr(exact), _dec_row(exact)))
            answer = [["Expression", "%s%s" % (sign, xs)], ["Answer", _fr(exact)], ["Decimal", _dec_row(exact)]]
            shown = _fr(exact)
        else:
            working.append("The top and the bottom are not both perfect %s, so the answer is not a neat fraction." % ("squares" if n == 2 else "powers"))
            working.append("%s%s \u2248 %s (a surd that cannot be written more simply)" % (sign, xs, dec))
            answer = [["Expression", "%s%s" % (sign, xs)], ["Answer (8 d.p.)", dec]]
            shown = "about " + dec
    sections = [
        {"heading": "Roots", "text": "A root undoes a power. The %s of x is the number that, raised to the power %d, gives x." % (name, n),
         "formula": "%s16 = 4 because 4\u00b2 = 16\n\u221b27 = 3 because 3\u00b3 = 27" % sign if n == 2 else "%s27 = 3 because 3\u00b3 = 27" % sign},
        {"heading": "Simplifying surds", "text": "A root that is not a whole number is called a surd. To simplify it, take out the largest perfect power that divides the number.",
         "formula": "\u221a72 = \u221a(36 \u00d7 2) = 6\u221a2"},
        {"heading": "Roots as exponents", "text": "A root can also be written as a fractional exponent.",
         "formula": "\u221ax = x^(1/2)\n\u221bx = x^(1/3)"},
    ]
    return _result(answer, working, sections, "%s%s = %s" % (sign, xs, shown))


# ================================================================== LOGARITHMS
def _parse_base(text):
    t = "" if text is None else str(text).strip().lower()
    if t == "":
        t = "10"
    if t == "e":
        return None, "e"
    p = parse_fraction(t, "Base")
    b = p["value"]
    if b <= 0 or b == 1:
        raise CalcError("The base must be above 0 and not equal to 1")
    if b > 10 ** 6:
        raise CalcError("Use a base up to 1 000 000")
    return b, (_fr(b) if p["kind"] != "decimal" else p["text"])


def _ln(fr):
    with localcontext() as ctx:
        ctx.prec = 60
        return (Decimal(fr.numerator) / Decimal(fr.denominator)).ln()


def _dp(d, places=8):
    if abs(d) >= Decimal(10) ** 20 or (d != 0 and abs(d) < Decimal("1e-6")):
        return format(d, ".6E")
    with localcontext() as ctx:
        ctx.prec = 60
        return format(d.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP).normalize(), "f")


def _logname(btext):
    if btext == "10":
        return "log"
    if btext == "e":
        return "ln"
    if btext.isdigit():
        return "log" + btext.translate(_SUB)
    return "log_" + btext


def logs_calc(v):
    v = v if isinstance(v, dict) else {}
    mode = v.get("mode")
    b, btext = _parse_base(v.get("base"))
    name = _logname(btext)
    with localcontext() as ctx:
        ctx.prec = 60
        ln_b = Decimal(1) if b is None else _ln(b)
    if mode == "log":
        p = parse_fraction(v.get("x"), "Number")
        x = p["value"]
        if x <= 0:
            raise CalcError("You can only take the logarithm of a number above 0")
        xs = _fr(x) if p["kind"] != "decimal" else p["text"]
        with localcontext() as ctx:
            ctx.prec = 60
            ln_x = _ln(x)
            value = ln_x / ln_b
        y_round = int(value.to_integral_value())
        exact = (b is not None and abs(y_round) <= 200 and abs(value - y_round) < Decimal("1e-20")
                 and (b ** y_round == x))
        if b is None and x == 1:
            exact, y_round = True, 0
        shown_expr = "%s(%s)" % (name, xs)
        working = ["%s means: what power must the base %s be raised to, to get %s?" % (shown_expr, btext, xs)]
        if exact:
            bb = btext if b is None or b.denominator == 1 else "(%s)" % btext
            working += ["Because %s%s = %s, we have %s = %d" % (bb, _sup(y_round), xs, shown_expr, y_round)]
            result_text = str(y_round)
        else:
            if btext in ("10", "e"):
                working.append("The %s button on a calculator gives %s = %s" % (name, shown_expr, _dp(value)))
            else:
                working += ["Use the change of base rule: log_b(x) = ln(x) \u00f7 ln(b)",
                            "ln(%s) = %s" % (xs, _dp(ln_x, 6)), "ln(%s) = %s" % (btext, _dp(ln_b, 6)),
                            "%s = %s \u00f7 %s = %s" % (shown_expr, _dp(ln_x, 6), _dp(ln_b, 6), _dp(value))]
            result_text = _dp(value)
        try:
            with localcontext() as ctx:
                ctx.prec = 40
                back = (Decimal(1).exp() if b is None else Decimal(b.numerator) / Decimal(b.denominator)) ** Decimal(_dp(value, 12))
                working.append("Check: %s^%s = %s, which is %s" % (btext, result_text, _dp(back, 6), xs))
        except (InvalidOperation, ArithmeticError):
            pass
        answer = [["Expression", shown_expr], ["Answer", result_text if exact else "%s (8 d.p.)" % result_text]]
        summary = "%s = %s" % (shown_expr, result_text)
    elif mode == "antilog":
        yt = "" if v.get("y") is None else str(v.get("y")).strip().replace(",", ".")
        try:
            y = Decimal(yt)
        except InvalidOperation:
            raise CalcError("Logarithm value: enter a number")
        if not y.is_finite() or abs(y) > 1000:
            raise CalcError("Logarithm value must be between -1000 and 1000")
        with localcontext() as ctx:
            ctx.prec = 60
            base_dec = Decimal(1).exp() if b is None else Decimal(b.numerator) / Decimal(b.denominator)
            digits = abs(y) * abs(base_dec.log10())
            if digits > 300:
                raise CalcError("The answer is too large to show")
            value = base_dec ** y
        shown_expr = "%s^%s" % (btext, _g(y, 8))
        working = ["If %s(x) = %s, then x = %s^%s (the base raised to the logarithm)." % (name, _g(y, 8), btext, _g(y, 8))]
        if (b is not None and y == y.to_integral_value()
                and abs(int(y)) * (len(str(b.numerator)) + len(str(b.denominator))) <= 400):
            exact_val = b ** int(y)
            working.append("%s = %s" % (shown_expr, _fr(exact_val)))
            result_text = _fr(exact_val) if exact_val.denominator == 1 or len(str(exact_val.numerator)) < 30 else _dp(value, 8)
            if exact_val.denominator != 1:
                result_text += " (= %s)" % _dec_row(exact_val)
        else:
            working.append("%s \u2248 %s" % (shown_expr, _dp(value)))
            result_text = _dp(value)
        working.append("Check: %s(%s) = %s" % (name, result_text.split(" ")[0], _g(y, 8)))
        answer = [["Expression", shown_expr], ["x", result_text]]
        summary = "%s(x) = %s gives x = %s" % (name, _g(y, 8), result_text)
    else:
        raise CalcError("Invalid choice")
    sections = [
        {"heading": "What is a logarithm?", "text": "A logarithm answers: what power do I raise the base to, to get this number? It is the opposite of a power.",
         "formula": "log_b(x) = y  means  b\u02b8 = x"},
        {"heading": "Special values", "text": "These are worth remembering.",
         "formula": "log_b(1) = 0\nlog_b(b) = 1\nlog(10) = 1, ln(e) = 1"},
        {"heading": "Laws of logarithms", "text": "Logs turn multiplying into adding, and dividing into subtracting.",
         "formula": "log(a \u00d7 b) = log a + log b\nlog(a \u00f7 b) = log a \u2212 log b\nlog(a\u207f) = n \u00d7 log a"},
        {"heading": "Change of base", "text": "To find a logarithm to any base on a calculator, use log or ln.",
         "formula": "log_b(x) = log(x) \u00f7 log(b) = ln(x) \u00f7 ln(b)"},
        {"heading": "log and ln", "text": "log means base 10. ln is the natural logarithm, to the base e (about 2.71828)."},
    ]
    return _result(answer, working, sections, summary)


# ================================================================== TRIGONOMETRY
_EXACT = {0: ("0", "1", "0"), 30: ("1/2", "\u221a3/2", "\u221a3/3"), 45: ("\u221a2/2", "\u221a2/2", "1"),
          60: ("\u221a3/2", "1/2", "\u221a3"), 90: ("1", "0", None)}
_QUAD_SIGNS = {1: (1, 1, 1), 2: (1, -1, -1), 3: (-1, -1, 1), 4: (-1, 1, -1)}


def _signed(txt, sign):
    if txt is None or txt == "0":
        return txt
    return ("-" if sign < 0 else "") + txt


def _angle(text, unit):
    t = "" if text is None else str(text).strip()
    if not t:
        raise CalcError("Enter an angle")
    val = ce.scientific_evaluate(t, "rad" if unit == "rad" else "deg")
    deg = math.degrees(val) if unit == "rad" else val
    if abs(deg) > 36000:
        raise CalcError("Use an angle between -36 000\u00b0 and 36 000\u00b0")
    return val, deg


def _pos(text, label):
    t = "" if text is None else str(text).strip().replace(",", ".")
    if t == "":
        return None
    try:
        d = float(t)
    except ValueError:
        raise CalcError(label + " must be a number")
    if not math.isfinite(d) or d <= 0 or d > 1e9:
        raise CalcError(label + " must be a number above 0")
    return d


def trig_calc(v):
    v = v if isinstance(v, dict) else {}
    mode = v.get("mode")
    if mode == "ratios":
        return _trig_ratios(v)
    if mode in ("two-sides", "angle-side"):
        return _triangle(v, mode)
    if mode == "inverse":
        return _inverse(v)
    raise CalcError("Invalid choice")


def _trig_ratios(v):
    unit = v.get("unit") if v.get("unit") in ("deg", "rad") else "deg"
    raw, deg = _angle(v.get("angle"), unit)
    r = deg % 360.0
    if abs(r - 360.0) < 1e-7:
        r = 0.0
    working = []
    if unit == "rad":
        working.append("Convert to degrees: %s rad \u00d7 180 \u00f7 \u03c0 = %s\u00b0" % (_g(raw, 8), _g(deg, 8)))
    if abs(deg - r) > 1e-9:
        working.append("Reduce to an angle between 0\u00b0 and 360\u00b0 by adding or subtracting 360\u00b0: %s\u00b0" % _g(r, 8))
    rad = math.radians(r)
    s, c = math.sin(rad), math.cos(rad)
    t = s / c if abs(c) > 1e-12 else None
    cosec = 1 / s if abs(s) > 1e-12 else None
    sec = 1 / c if abs(c) > 1e-12 else None
    cot = c / s if abs(s) > 1e-12 else None
    # exact values for special angles
    exact = None
    rr = round(r)
    if abs(r - rr) < 1e-7 and rr % 15 == 0 and (rr % 30 == 0 or rr % 45 == 0):
        axes = {0: ("0", "1", "0"), 90: ("1", "0", None), 180: ("0", "-1", "0"), 270: ("-1", "0", None), 360: ("0", "1", "0")}
        if rr in axes:
            exact = axes[rr]
            working.append("%d\u00b0 lies on an axis. Read the values from the unit circle." % rr)
        else:
            quad = 1 if rr < 90 else 2 if rr < 180 else 3 if rr < 270 else 4
            ref = rr if quad == 1 else 180 - rr if quad == 2 else rr - 180 if quad == 3 else 360 - rr
            if ref in _EXACT:
                sg = _QUAD_SIGNS[quad]
                e = _EXACT[ref]
                exact = tuple(_signed(e[i], sg[i]) for i in range(3))
                signs = {1: "all three ratios are positive", 2: "only sin is positive", 3: "only tan is positive", 4: "only cos is positive"}[quad]
                working.append("%s\u00b0 is in quadrant %d. Reference angle = %d\u00b0. CAST rule: %s." % (_g(r, 8), quad, ref, signs))
                working.append("Special angle %d\u00b0: sin = %s, cos = %s, tan = %s. Now put the signs on: sin = %s, cos = %s, tan = %s."
                               % (ref, e[0], e[1], e[2] or "undefined", exact[0], exact[1], exact[2] or "undefined"))
    if exact is None:
        quad = 1 if r < 90 else 2 if r < 180 else 3 if r < 270 else 4
        if not any(abs(r - a) < 1e-7 for a in (0, 90, 180, 270)):
            ref = r if quad == 1 else 180 - r if quad == 2 else r - 180 if quad == 3 else 360 - r
            working.append("%s\u00b0 is in quadrant %d. Reference angle = %s\u00b0." % (_g(r, 8), quad, _g(ref, 8)))
    working.append("Calculator values (6 d.p.): sin = %s, cos = %s, tan = sin \u00f7 cos = %s"
                   % (_g(s, 6), _g(c, 6), _g(t, 6) if t is not None else "undefined"))
    working.append("cosec = 1 \u00f7 sin = %s, sec = 1 \u00f7 cos = %s, cot = cos \u00f7 sin = %s"
                   % (*(_g(x, 6) if x is not None else "undefined" for x in (cosec, sec, cot)),))

    def row(name, val, ex):
        text = _g(val, 6) if val is not None else "undefined"
        return [name, text + (" = %s" % ex if ex and val is not None and ex != text else "")]
    ex = exact or (None, None, None)
    answer = [["Angle", "%s\u00b0" % _g(deg, 6)], row("sin", s, ex[0]), row("cos", c, ex[1]), row("tan", t, ex[2]),
              row("cosec", cosec, None), row("sec", sec, None), row("cot", cot, None)]
    sections = _TRIG_LEARN
    return _result(answer, working, sections, "sin %s\u00b0 = %s, cos = %s, tan = %s"
                   % (_g(deg, 4), _g(s, 4), _g(c, 4), _g(t, 4) if t is not None else "undefined"))


_TRIG_LEARN = [
    {"heading": "SOH CAH TOA", "text": "In a right-angled triangle the three main ratios compare two sides.",
     "formula": "sin \u03b8 = opposite \u00f7 hypotenuse\ncos \u03b8 = adjacent \u00f7 hypotenuse\ntan \u03b8 = opposite \u00f7 adjacent"},
    {"heading": "Reciprocal ratios", "text": "Each ratio has a reciprocal (it is 1 divided by the ratio).",
     "formula": "cosec \u03b8 = 1 \u00f7 sin \u03b8\nsec \u03b8 = 1 \u00f7 cos \u03b8\ncot \u03b8 = 1 \u00f7 tan \u03b8"},
    {"heading": "The CAST rule", "text": "For angles from 0\u00b0 to 360\u00b0, the signs depend on the quadrant. In quadrant 1 all are positive, in 2 only sin, in 3 only tan and in 4 only cos."},
    {"heading": "Special angles", "text": "These exact values are worth learning.",
     "formula": "sin 30\u00b0 = 1/2, cos 30\u00b0 = \u221a3/2, tan 30\u00b0 = \u221a3/3\nsin 45\u00b0 = cos 45\u00b0 = \u221a2/2, tan 45\u00b0 = 1\nsin 60\u00b0 = \u221a3/2, cos 60\u00b0 = 1/2, tan 60\u00b0 = \u221a3"},
    {"heading": "Degrees and radians", "text": "A half turn is 180\u00b0 or \u03c0 radians.",
     "formula": "radians = degrees \u00d7 \u03c0 \u00f7 180\ndegrees = radians \u00d7 180 \u00f7 \u03c0"},
]

_TRIANGLE_LEARN = [
    {"heading": "Right-angled triangle", "text": "Angle A is opposite side a. Side b is next to angle A (adjacent). Side c is the longest side, opposite the right angle (the hypotenuse). The angles add up to 180\u00b0, so A + B = 90\u00b0."},
    {"heading": "Theorem of Pythagoras", "text": "The square on the hypotenuse equals the sum of the squares on the other two sides.",
     "formula": "c\u00b2 = a\u00b2 + b\u00b2"},
    {"heading": "SOH CAH TOA", "text": "Use the ratio that has the side you know and the side you want.",
     "formula": "sin A = a \u00f7 c\ncos A = b \u00f7 c\ntan A = a \u00f7 b"},
    {"heading": "Finding an angle", "text": "To find an angle from two sides, use the inverse button (sin\u207b\u00b9, cos\u207b\u00b9 or tan\u207b\u00b9)."},
]


def _triangle(v, mode):
    a, b, c = (_pos(v.get(k), l) for k, l in (("opposite", "Opposite side (a)"), ("adjacent", "Adjacent side (b)"),
                                              ("hypotenuse", "Hypotenuse (c)")))
    given = [x for x in (a, b, c) if x is not None]
    working = []
    if mode == "two-sides":
        if len(given) != 2:
            raise CalcError("Enter exactly two of the three sides")
        if a is not None and b is not None:
            c = math.hypot(a, b)
            working.append("Find the hypotenuse with Pythagoras: c\u00b2 = a\u00b2 + b\u00b2 = %s\u00b2 + %s\u00b2 = %s, so c = \u221a%s = %s"
                           % (_g(a), _g(b), _g(a * a + b * b), _g(a * a + b * b), _g(c, 4)))
            A = math.degrees(math.atan2(a, b))
            working.append("Find angle A with tan A = a \u00f7 b = %s \u00f7 %s, so A = tan\u207b\u00b9(%s) = %s\u00b0" % (_g(a), _g(b), _g(a / b, 6), _g(A, 4)))
        elif a is not None and c is not None:
            if c <= a:
                raise CalcError("The hypotenuse must be longer than the other sides")
            b = math.sqrt(c * c - a * a)
            working.append("Find side b with Pythagoras: b\u00b2 = c\u00b2 \u2212 a\u00b2 = %s\u00b2 \u2212 %s\u00b2 = %s, so b = \u221a%s = %s"
                           % (_g(c), _g(a), _g(c * c - a * a), _g(c * c - a * a), _g(b, 4)))
            A = math.degrees(math.asin(a / c))
            working.append("Find angle A with sin A = a \u00f7 c = %s \u00f7 %s, so A = sin\u207b\u00b9(%s) = %s\u00b0" % (_g(a), _g(c), _g(a / c, 6), _g(A, 4)))
        else:
            if c <= b:
                raise CalcError("The hypotenuse must be longer than the other sides")
            a = math.sqrt(c * c - b * b)
            working.append("Find side a with Pythagoras: a\u00b2 = c\u00b2 \u2212 b\u00b2 = %s\u00b2 \u2212 %s\u00b2 = %s, so a = \u221a%s = %s"
                           % (_g(c), _g(b), _g(c * c - b * b), _g(c * c - b * b), _g(a, 4)))
            A = math.degrees(math.acos(b / c))
            working.append("Find angle A with cos A = b \u00f7 c = %s \u00f7 %s, so A = cos\u207b\u00b9(%s) = %s\u00b0" % (_g(b), _g(c), _g(b / c, 6), _g(A, 4)))
    else:
        if len(given) != 1:
            raise CalcError("Enter exactly one side together with the angle")
        A_text = v.get("angle")
        A, _ = _angle(A_text, "deg")
        if not 0 < A < 90:
            raise CalcError("Angle A must be between 0\u00b0 and 90\u00b0")
        rad = math.radians(A)
        working.append("Angle A = %s\u00b0 and angle B = 90\u00b0 \u2212 %s\u00b0 = %s\u00b0" % (_g(A), _g(A), _g(90 - A)))
        if a is not None:
            c, b = a / math.sin(rad), a / math.tan(rad)
            working += ["sin A = a \u00f7 c, so c = a \u00f7 sin A = %s \u00f7 sin %s\u00b0 = %s" % (_g(a), _g(A), _g(c, 4)),
                        "tan A = a \u00f7 b, so b = a \u00f7 tan A = %s \u00f7 tan %s\u00b0 = %s" % (_g(a), _g(A), _g(b, 4))]
        elif b is not None:
            a, c = b * math.tan(rad), b / math.cos(rad)
            working += ["tan A = a \u00f7 b, so a = b \u00d7 tan A = %s \u00d7 tan %s\u00b0 = %s" % (_g(b), _g(A), _g(a, 4)),
                        "cos A = b \u00f7 c, so c = b \u00f7 cos A = %s \u00f7 cos %s\u00b0 = %s" % (_g(b), _g(A), _g(c, 4))]
        else:
            a, b = c * math.sin(rad), c * math.cos(rad)
            working += ["sin A = a \u00f7 c, so a = c \u00d7 sin A = %s \u00d7 sin %s\u00b0 = %s" % (_g(c), _g(A), _g(a, 4)),
                        "cos A = b \u00f7 c, so b = c \u00d7 cos A = %s \u00d7 cos %s\u00b0 = %s" % (_g(c), _g(A), _g(b, 4))]
    B = 90 - A
    working.append("Angle B = 90\u00b0 \u2212 A = 90\u00b0 \u2212 %s\u00b0 = %s\u00b0" % (_g(A, 4), _g(B, 4)))
    working.append("Sides are rounded to 2 decimal places and angles to 1 decimal place at the end.")
    answer = [["Side a (opposite A)", _g(a, 2)], ["Side b (adjacent to A)", _g(b, 2)], ["Hypotenuse c", _g(c, 2)],
              ["Angle A", _g(A, 1) + "\u00b0"], ["Angle B", _g(B, 1) + "\u00b0"]]
    return _result(answer, working, _TRIANGLE_LEARN, "Triangle: a = %s, b = %s, c = %s, A = %s\u00b0"
                   % (_g(a, 2), _g(b, 2), _g(c, 2), _g(A, 1)))


def _inverse(v):
    fn = v.get("function")
    if fn not in ("sin", "cos", "tan"):
        raise CalcError("Choose sin, cos or tan")
    t = "" if v.get("value") is None else str(v.get("value")).strip().replace(",", ".")
    try:
        val = float(Fraction(t)) if "/" in t else float(t)
    except (ValueError, ZeroDivisionError):
        raise CalcError("Enter the ratio as a number, for example 0.5 or 1/2")
    if not math.isfinite(val) or abs(val) > 1e9:
        raise CalcError("Enter a smaller number")
    if fn in ("sin", "cos") and abs(val) > 1:
        raise CalcError("sin and cos are always between -1 and 1")
    if fn == "sin":
        p = math.degrees(math.asin(val))
        others = sorted({p % 360, (180 - p) % 360})
    elif fn == "cos":
        p = math.degrees(math.acos(val))
        others = sorted({p % 360, (360 - p) % 360})
    else:
        p = math.degrees(math.atan(val))
        others = sorted({p % 360, (p + 180) % 360})
    p = round(p, 8) + 0.0
    others = [round(o, 8) + 0.0 for o in others]
    others = sorted(set(0.0 if abs(o - 360) < 1e-7 else o for o in others))
    inv = {"sin": "sin\u207b\u00b9", "cos": "cos\u207b\u00b9", "tan": "tan\u207b\u00b9"}[fn]
    working = ["We know %s \u03b8 = %s, so use the inverse button: \u03b8 = %s(%s)" % (fn, _g(val, 8), inv, _g(val, 8)),
               "The calculator gives the principal angle \u03b8 = %s\u00b0 (%s rad)." % (_g(p, 4), _g(math.radians(p), 6)),
               "Between 0\u00b0 and 360\u00b0 the ratio has two angles. Use the CAST rule: %s"
               % {"sin": "sin has the same value at \u03b8 and 180\u00b0 \u2212 \u03b8.", "cos": "cos has the same value at \u03b8 and 360\u00b0 \u2212 \u03b8.",
                  "tan": "tan has the same value at \u03b8 and 180\u00b0 + \u03b8."}[fn],
               "The angles between 0\u00b0 and 360\u00b0 are: %s" % " and ".join("%s\u00b0" % _g(o, 4) for o in others)]
    answer = [["Principal angle", "%s\u00b0" % _g(p, 4)], ["In radians", _g(math.radians(p), 6)],
              ["Angles from 0\u00b0 to 360\u00b0", " and ".join("%s\u00b0" % _g(o, 4) for o in others)]]
    sections = [
        {"heading": "Inverse trig functions", "text": "sin\u207b\u00b9, cos\u207b\u00b9 and tan\u207b\u00b9 work backwards: they take a ratio and give an angle.",
         "formula": "if sin \u03b8 = 0.5 then \u03b8 = sin\u207b\u00b9(0.5) = 30\u00b0"},
        {"heading": "Why two angles?", "text": "Each ratio value happens twice in a full turn. The calculator shows only one of them, so use CAST to find the other."},
    ] + _TRIG_LEARN[2:3]
    return _result(answer, working, sections, "%s \u03b8 = %s gives \u03b8 = %s" % (fn, _g(val, 6), " and ".join("%s\u00b0" % _g(o, 4) for o in others)))
