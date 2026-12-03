"""Maths II: linear equations, quadratic equations, simultaneous equations, statistics, complex numbers.

Same contract as maths1: each function takes the form fields (a dict) and returns
{"answer", "working", "learn", "summary"} or raises CalcError. Exact Fraction arithmetic is used
wherever possible, so the working shows exact numbers.
"""
import math
import re
from decimal import Decimal, InvalidOperation, localcontext, ROUND_HALF_UP
from fractions import Fraction

from calc_engine import CalcError
from explain import _result
from maths1 import _decimal_text, _factor, _fr, _g, _sup, parse_fraction

MINUS = "\u2212"


def _val(text, label, blank_zero=False):
    if blank_zero and (text is None or str(text).strip() == ""):
        return Fraction(0)
    return parse_fraction(text, label)["value"]


def _pf(f):
    """Number for use inside a calculation: negatives in brackets."""
    return "(%s)" % _fr(f) if f < 0 else _fr(f)


def _s(f, places=4):
    t, recurs = _decimal_text(f, places)
    return t + (" (%d d.p.)" % places if recurs else "")


def _t(f, places=4):
    """Rounded decimal text without any suffix (used inside working lines)."""
    return _decimal_text(f, places)[0]


def _sqrt_t(f):
    r = _sqrt_exact(f)
    return _t(r) if r is not None else _dstr(_dsqrt(f))


def _ord(n):
    suffix = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return "%d%s" % (n, suffix)


def _surd_of(f):
    """Text for the square root of a positive Fraction: 3, 2\u221a2, \u221a3 or a decimal."""
    ex = _sqrt_exact(f)
    if ex is not None:
        return _fr(ex)
    if f.denominator == 1 and f.numerator <= 10 ** 10:
        k = r = 1
        for p_, e in _factor(f.numerator).items():
            k *= p_ ** (e // 2)
            r *= p_ ** (e % 2)
        return ("%d\u221a%d" % (k, r)) if k > 1 else "\u221a%d" % r
    return "\u2248 " + _dstr(_dsqrt(f))


def _fd(f):
    """Fraction with its decimal, e.g. 3/2 (= 1.5)"""
    if f.denominator == 1:
        return str(f.numerator)
    t, recurs = _decimal_text(f, 4)
    return "%s (%s %s)" % (_fr(f), "\u2248" if recurs else "=", t)


def _dstr(d, places=4):
    with localcontext() as ctx:
        ctx.prec = 60
        return format(d.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP), "f")


def _dec(f):
    with localcontext() as ctx:
        ctx.prec = 60
        return Decimal(f.numerator) / Decimal(f.denominator)


def _dsqrt(f):
    with localcontext() as ctx:
        ctx.prec = 60
        return _dec(f).sqrt()


def _isqrt_exact(m):
    r = math.isqrt(m)
    return r if r * r == m else None


def _sqrt_exact(f):
    """Exact square root of a non-negative Fraction, or None."""
    a, b = _isqrt_exact(f.numerator), _isqrt_exact(f.denominator)
    return None if a is None or b is None else Fraction(a, b)


def _sqrt_show(f):
    r = _sqrt_exact(f)
    return _s(r) if r is not None else _dstr(_dsqrt(f)) + " (4 d.p.)"


def _expr(terms):
    """[(coef, 'x'), (coef, '')] -> '3x \u2212 5'"""
    out = ""
    for coef, var in terms:
        if coef == 0:
            continue
        mag = abs(coef)
        if var and mag == 1:
            body = var
        elif var and mag.denominator != 1:
            body = "(%s)%s" % (_fr(mag), var)
        else:
            body = _fr(mag) + var
        if not out:
            out = ("-" if coef < 0 else "") + body
        else:
            out += (" %s " % (MINUS if coef < 0 else "+")) + body
    return out or "0"


# =============================================================== LINEAR EQUATIONS
_OPS = {"lt": "<", "le": "\u2264", "gt": ">", "ge": "\u2265"}
_FLIP = {"<": ">", "\u2264": "\u2265", ">": "<", "\u2265": "\u2264"}


def _holds(left, op, right):
    return {"<": left < right, "\u2264": left <= right, ">": left > right, "\u2265": left >= right}[op]


def _interval(op, k):
    if op in ("<", "\u2264"):
        return "(-\u221e; %s%s" % (_fr(k), ")" if op == "<" else "]")
    return "%s%s; \u221e)" % ("(" if op == ">" else "[", _fr(k))


def _moves(b, c):
    parts = []
    if c != 0:
        term = "x" if abs(c) == 1 else _fr(abs(c)) + "x"
        parts.append("%s %s %s both sides" % ("subtract" if c > 0 else "add", term, "from" if c > 0 else "to"))
    if b != 0:
        parts.append("%s %s %s both sides" % ("subtract" if b > 0 else "add", _fr(abs(b)), "from" if b > 0 else "to"))
    return " " + (" and ".join(parts).capitalize() + "." if parts else "The x terms and the numbers are already separated.")


def linear_calc(v):
    v = v if isinstance(v, dict) else {}
    mode = v.get("mode")
    if mode not in ("equation", "inequality"):
        raise CalcError("Invalid choice")
    a, b = _val(v.get("a"), "a"), _val(v.get("b"), "b", True)
    c, d = _val(v.get("c"), "c", True), _val(v.get("d"), "d", True)
    op = None
    if mode == "inequality":
        op = _OPS.get(v.get("op"))
        if op is None:
            raise CalcError("Choose <, \u2264, > or \u2265")
    left = _expr([(a, "x"), (b, "")])
    right = _expr([(c, "x"), (d, "")])
    eq = "%s %s %s" % (left, "=" if op is None else op, right)
    coef, rhs = a - c, d - b
    working = ["The %s: %s" % ("equation" if op is None else "inequality", eq),
               "Get the x terms on one side and the numbers on the other.%s" % _moves(b, c),
               "(%s %s %s)x %s %s %s %s" % (_fr(a), MINUS, _pf(c), "=" if op is None else op, _fr(d), MINUS, _pf(b)),
               "%sx %s %s" % (_fr(coef) if coef not in (1, -1) else ("" if coef == 1 else "-"), "=" if op is None else op, _fr(rhs))]
    answer = []
    if coef == 0:
        if op is None:
            if rhs == 0:
                working.append("0x = 0 is true for every value of x, so there are infinitely many solutions (an identity).")
                solution, summary = "All real numbers", eq + ": all real numbers"
            else:
                working.append("0x = %s is never true, so there is no solution." % _fr(rhs))
                solution, summary = "No solution", eq + ": no solution"
        else:
            truth = _holds(Fraction(0), op, rhs)
            working.append("0 %s %s is %s, so %s." % (op, _fr(rhs), "true" if truth else "false",
                                                      "every value of x works" if truth else "no value of x works"))
            solution = "All real numbers" if truth else "No solution"
            summary = "%s: %s" % (eq, solution.lower())
        answer = [["Solution", solution]]
    else:
        x = rhs / coef
        if op is None:
            working.append("Divide both sides by %s: x = %s \u00f7 %s = %s" % (_pf(coef), _fr(rhs), _pf(coef), _fd(x)))
            lhs_val, rhs_val = a * x + b, c * x + d
            working.append("Check: left side = %s \u00d7 %s + %s = %s and right side = %s \u00d7 %s + %s = %s. They are equal."
                           % (_pf(a), _pf(x), _pf(b), _fr(lhs_val), _pf(c), _pf(x), _pf(d), _fr(rhs_val)))
            answer = [["Solution", "x = " + _fr(x)]]
            if x.denominator != 1:
                answer.append(["Decimal", _s(x)])
            summary = "%s: x = %s" % (eq, _fr(x))
        else:
            final = op
            if coef < 0:
                final = _FLIP[op]
                working.append("Divide both sides by %s. It is a NEGATIVE number, so the inequality sign turns around: %s becomes %s."
                               % (_pf(coef), op, final))
            else:
                working.append("Divide both sides by %s (a positive number, so the sign stays the same)." % _fr(coef))
            working.append("x %s %s \u00f7 %s = %s" % (final, _fr(rhs), _pf(coef), _fd(x)))
            strict = final in ("<", ">")
            working.append("On a number line: draw an %s circle at %s and shade to the %s."
                           % ("open" if strict else "closed", _fr(x), "left" if final in ("<", "\u2264") else "right"))
            test = x - 1 if final in ("<", "\u2264") else x + 1
            lhs_val, rhs_val = a * test + b, c * test + d
            working.append("Check with x = %s (it should work): %s %s %s is %s."
                           % (_fr(test), _fr(lhs_val), op, _fr(rhs_val), "true" if _holds(lhs_val, op, rhs_val) else "false"))
            answer = [["Solution", "x %s %s" % (final, _fr(x))], ["Interval notation", _interval(final, x)]]
            summary = "%s: x %s %s" % (eq, final, _fr(x))
    sections = [
        {"heading": "Solving a linear equation",
         "text": "An equation is like a balance. Whatever you do to one side you must do to the other. Collect the x terms on one side, the numbers on the other, then divide.",
         "formula": "ax + b = cx + d\n(a \u2212 c)x = d \u2212 b\nx = (d \u2212 b) \u00f7 (a \u2212 c)"},
        {"heading": "Always check", "text": "Put your answer back into the original equation. Both sides must give the same number."},
        {"heading": "Special cases",
         "text": "If the x terms cancel, the equation is either always true (every number is a solution) or never true (no solution)."},
        {"heading": "Inequalities",
         "text": "Solve an inequality in the same way, with one extra rule: when you multiply or divide both sides by a negative number, turn the inequality sign around.",
         "formula": "\u22122x > 6  gives  x < \u22123"},
    ]
    return _result(answer, working, sections, summary)


# ============================================================== QUADRATIC EQUATIONS
def _quad_core(a, b, c):
    disc = b * b - 4 * a * c
    out = {"a": a, "b": b, "c": c, "disc": disc}
    if disc == 0:
        out.update(kind="equal", exact=True, roots=[-b / (2 * a)])
    elif disc > 0:
        s = _sqrt_exact(disc)
        if s is not None:
            out.update(kind="two", exact=True, sqrt=s, roots=sorted([(-b + s) / (2 * a), (-b - s) / (2 * a)]))
        else:
            sd = _dsqrt(disc)
            bd, ad = _dec(b), _dec(a)
            with localcontext() as ctx:
                ctx.prec = 60
                roots = sorted([(-bd + sd) / (2 * ad), (-bd - sd) / (2 * ad)])
            out.update(kind="two", exact=False, sqrt=sd, roots=roots)
    else:
        nd = -disc
        s = _sqrt_exact(nd)
        re_part = -b / (2 * a)
        if s is not None:
            out.update(kind="complex", exact=True, re=re_part, im=s / (2 * abs(a)))
        else:
            with localcontext() as ctx:
                ctx.prec = 60
                im = _dsqrt(nd) / (2 * abs(_dec(a)))
            out.update(kind="complex", exact=False, re=re_part, im=im)
    return out


def _root_text(r):
    return _fr(r) if isinstance(r, Fraction) else _dstr(r)


def _factor_form(a, r1, r2):
    """a(x - r1)(x - r2) written with whole-number brackets, e.g. (2x + 1)(x - 2)."""
    q1, q2 = r1.denominator, r2.denominator
    k = a / (q1 * q2)

    def lin(r):
        q, p = r.denominator, r.numerator
        head = "x" if q == 1 else "%dx" % q
        if p == 0:
            return head
        return "(%s %s %d)" % (head, MINUS if p > 0 else "+", abs(p))
    lead = "" if k == 1 else "-" if k == -1 else (_fr(k) if k.denominator == 1 else "(%s)" % _fr(k))
    if r1 == r2:
        return "%s%s\u00b2" % (lead, lin(r1))
    return "%s%s%s" % (lead, lin(r1), lin(r2))


def quadratic_calc(v):
    v = v if isinstance(v, dict) else {}
    a, b, c = _val(v.get("a"), "a"), _val(v.get("b"), "b", True), _val(v.get("c"), "c", True)
    if a == 0:
        raise CalcError("a cannot be 0. Without an x\u00b2 term this is a linear equation, so use the Linear equations calculator")
    q = _quad_core(a, b, c)
    disc = q["disc"]
    eq = "%s = 0" % _expr([(a, "x\u00b2"), (b, "x"), (c, "")])
    working = [
        "The equation: %s. It is in the standard form ax\u00b2 + bx + c = 0 with a = %s, b = %s, c = %s." % (eq, _fr(a), _fr(b), _fr(c)),
        "Discriminant: \u0394 = b\u00b2 \u2212 4ac = %s\u00b2 \u2212 4 \u00d7 %s \u00d7 %s = %s \u2212 %s = %s"
        % (_pf(b), _pf(a), _pf(c), _fr(b * b), _pf(4 * a * c), _fr(disc)),
    ]
    answer = [["Equation", eq], ["Discriminant (\u0394)", _fr(disc)]]
    kind = q["kind"]
    if kind == "two":
        nature = "Two different real roots" + (" (rational)" if q["exact"] else " (irrational)")
        working.append("\u0394 > 0, so there are two different real roots.")
    elif kind == "equal":
        nature = "Two equal real roots"
        working.append("\u0394 = 0, so there are two equal real roots (the graph just touches the x-axis).")
    else:
        nature = "No real roots (the roots are non-real, complex)"
        working.append("\u0394 < 0, so there are no real roots (the graph does not cross the x-axis).")
    answer.append(["Nature of the roots", nature])
    working.append("Use the quadratic formula: x = (\u2212b \u00b1 \u221a\u0394) \u00f7 (2a)")
    if kind == "equal":
        x = q["roots"][0]
        working.append("x = %s \u00f7 (2 \u00d7 %s) = %s" % (_fr(-b), _pf(a), _fd(x)))
        answer.append(["Root", "x = " + _fd(x)])
    elif kind == "two":
        if q["exact"]:
            s = q["sqrt"]
            working.append("\u221a\u0394 = \u221a%s = %s" % (_fr(disc), _fr(s)))
            x1, x2 = q["roots"]
            working.append("x = (%s \u00b1 %s) \u00f7 (2 \u00d7 %s)" % (_fr(-b), _fr(s), _pf(a)))
            working.append("x = (%s + %s) \u00f7 %s = %s   or   x = (%s \u2212 %s) \u00f7 %s = %s"
                           % (_fr(-b), _fr(s), _fr(2 * a), _fd((-b + s) / (2 * a)), _fr(-b), _fr(s), _fr(2 * a), _fd((-b - s) / (2 * a))))
            answer += [["x\u2081", "x = " + _fd(x1)], ["x\u2082", "x = " + _fd(x2)]]
            working.append("Factorised form: %s = 0, because the roots are %s and %s." % (_factor_form(a, x1, x2), _fr(x1), _fr(x2)))
            for r in (x1, x2):
                working.append("Check x = %s: %s \u00d7 %s\u00b2 + %s \u00d7 %s + %s = %s" % (_fr(r), _pf(a), _pf(r), _pf(b), _pf(r), _pf(c), _fr(a * r * r + b * r + c)))
            answer.append(["Factorised form", _factor_form(a, x1, x2)])
        else:
            if disc.denominator == 1 and disc.numerator <= 10 ** 10:
                fac = _factor(disc.numerator)
                k = r = 1
                for p, e in fac.items():
                    k *= p ** (e // 2)
                    r *= p ** (e % 2)
                if k > 1:
                    working.append("\u221a%s = \u221a(%d\u00b2 \u00d7 %d) = %d\u221a%d" % (_fr(disc), k, r, k, r))
                    working.append("So x = (%s \u00b1 %d\u221a%d) \u00f7 %s" % (_fr(-b), k, r, _fr(2 * a)))
                else:
                    working.append("\u221a%s cannot be simplified, so x = (%s \u00b1 \u221a%s) \u00f7 %s" % (_fr(disc), _fr(-b), _fr(disc), _fr(2 * a)))
            else:
                working.append("\u221a\u0394 \u2248 %s" % _dstr(q["sqrt"], 6))
            x1, x2 = q["roots"]
            working.append("x \u2248 %s   or   x \u2248 %s  (4 decimal places)" % (_dstr(x1), _dstr(x2)))
            answer += [["x\u2081", "x \u2248 " + _dstr(x1)], ["x\u2082", "x \u2248 " + _dstr(x2)]]
    else:
        nd = -disc
        working.append("\u0394 is negative, so \u221a\u0394 is not a real number. Write \u221a\u0394 = \u221a(%s) \u00d7 i = %s i, where i\u00b2 = \u22121."
                       % (_fr(nd), _surd_of(nd)))
        working.append("x = (%s \u00b1 %s i) \u00f7 %s" % (_fr(-b), _surd_of(nd), _fr(2 * a)))
        re_d = _t(q["re"])
        im_d = _t(q["im"]) if q["exact"] else _dstr(q["im"])
        working.append("In decimals: x = %s \u00b1 %s i  (a pair of complex conjugates)" % (re_d, im_d))
        answer.append(["Complex roots", "x = %s \u00b1 %si" % (re_d, im_d)])
    xv = -b / (2 * a)
    yv = c - b * b / (4 * a)
    working.append("Turning point: x = \u2212b \u00f7 2a = %s, y = %s. It is a %s (a is %s)."
                   % (_fd(xv), _fd(yv), "minimum" if a > 0 else "maximum", "positive" if a > 0 else "negative"))
    answer += [["Turning point", "(%s ; %s)" % (_fr(xv), _fr(yv))], ["y-intercept", _fr(c)]]
    sections = [
        {"heading": "Quadratic equation", "text": "A quadratic equation has an x\u00b2 term. Write it as ax\u00b2 + bx + c = 0 and use the quadratic formula.",
         "formula": "x = (\u2212b \u00b1 \u221a(b\u00b2 \u2212 4ac)) \u00f7 (2a)"},
        {"heading": "The discriminant",
         "text": "\u0394 = b\u00b2 \u2212 4ac tells you the nature of the roots before you solve.",
         "formula": "\u0394 > 0: two real roots (rational if \u0394 is a perfect square)\n\u0394 = 0: two equal real roots\n\u0394 < 0: no real roots"},
        {"heading": "Factorising", "text": "If the roots are rational you can write the quadratic as a product. The roots are where each bracket equals zero.",
         "formula": "a(x \u2212 x\u2081)(x \u2212 x\u2082) = 0"},
        {"heading": "Turning point", "text": "The graph (a parabola) turns at x = \u2212b \u00f7 2a. It is a smile (minimum) when a > 0 and a frown (maximum) when a < 0."},
    ]
    return _result(answer, working, sections, "%s: %s" % (eq, "; ".join("%s" % r[1] for r in answer[3:5]) if len(answer) > 4 else nature))


# ============================================================ SIMULTANEOUS EQUATIONS
def _eq_text(row, names):
    return "%s = %s" % (_expr(list(zip(row[:-1], names))), _fr(row[-1]))


def _solve_system(rows, names):
    """Gaussian elimination with working lines. Returns (kind, solution, lines)."""
    n = len(names)
    work = [list(r) for r in rows]
    lines = ["The equations:"] + ["(%d) %s" % (i + 1, _eq_text(r, names)) for i, r in enumerate(work)]
    pivots, r = [], 0
    for col in range(n):
        piv = next((i for i in range(r, n) if work[i][col] != 0), None)
        if piv is None:
            continue
        if piv != r:
            work[r], work[piv] = work[piv], work[r]
            lines.append("Swap equations (%d) and (%d) so that equation (%d) has a %s term." % (r + 1, piv + 1, r + 1, names[col]))
        for i in range(r + 1, n):
            if work[i][col] != 0:
                k = work[i][col] / work[r][col]
                work[i] = [x - k * y for x, y in zip(work[i], work[r])]
                lines.append("Eliminate %s: (%d) \u2192 (%d) %s %s \u00d7 (%d) gives  %s" % (names[col], i + 1, i + 1, MINUS, _pf(k), r + 1, _eq_text(work[i], names)))
        pivots.append(col)
        r += 1
    for i in range(r, n):
        if work[i][-1] != 0:
            lines.append("Equation (%d) becomes 0 = %s, which is never true." % (i + 1, _fr(work[i][-1])))
            return "none", None, lines
    if r < n:
        lines.append("An equation became 0 = 0, so the equations depend on each other: there are fewer independent equations than unknowns.")
        return "infinite", None, lines
    sol = [None] * n
    lines.append("Now solve from the bottom upwards (back-substitution):")
    for i in range(n - 1, -1, -1):
        col = pivots[i]
        later = [(work[i][j], sol[j], names[j]) for j in range(col + 1, n) if work[i][j] != 0]
        rhs = work[i][-1] - sum((cf * sv for cf, sv, _ in later), Fraction(0))
        sol[col] = rhs / work[i][col]
        sub = "".join(" %s %s\u00d7%s" % (MINUS, _pf(cf), _pf(sv)) for cf, sv, _ in later)
        lines.append("%s = (%s%s) \u00f7 %s = %s" % (names[col], _fr(work[i][-1]), sub, _pf(work[i][col]), _fd(sol[col])))
    return "unique", sol, lines


_SIM_LEARN = [
    {"heading": "Simultaneous equations", "text": "Two or more equations that must be true at the same time. With two unknowns you need two equations, with three unknowns you need three."},
    {"heading": "Elimination method", "text": "Add or subtract multiples of one equation from another so that one unknown disappears. Solve the smaller problem, then substitute back.",
     "formula": "2x + y = 7\nx \u2212 y = 2\nAdd: 3x = 9, so x = 3 and y = 1"},
    {"heading": "Special cases", "text": "If an equation becomes 0 = 0 there are infinitely many solutions (the lines are the same). If it becomes 0 = a non-zero number there is no solution (parallel lines)."},
    {"heading": "Always check", "text": "Put the answers into every original equation."},
]


def simultaneous_calc(v):
    v = v if isinstance(v, dict) else {}
    mode = v.get("mode")
    if mode in ("2x2", "3x3"):
        names = ["x", "y"] if mode == "2x2" else ["x", "y", "z"]
        n = len(names)
        rows = []
        for i in range(1, n + 1):
            row = [_val(v.get("e%d_%s" % (i, nm)), "Equation %d, coefficient of %s" % (i, nm), True) for nm in names]
            row.append(_val(v.get("e%d_k" % i), "Equation %d, number on the right" % i, True))
            rows.append(row)
        kind, sol, lines = _solve_system(rows, names)
        working = lines
        if kind == "unique":
            for i, row in enumerate(rows, 1):
                lhs = sum((cf * sv for cf, sv in zip(row[:-1], sol)), Fraction(0))
                sub = " + ".join("%s\u00d7%s" % (_pf(cf), _pf(sv)) for cf, sv in zip(row[:-1], sol))
                working.append("Check equation (%d): %s = %s = %s \u2713" % (i, sub, _fr(lhs), _fr(row[-1])))
            answer = [["%s" % nm, _fd(sv)] for nm, sv in zip(names, sol)]
            summary = ", ".join("%s = %s" % (nm, _fr(sv)) for nm, sv in zip(names, sol))
        else:
            msg = "No solution (the equations contradict each other)" if kind == "none" else "Infinitely many solutions (the equations depend on each other)"
            answer = [["Result", msg]]
            summary = msg
        return _result(answer, working, _SIM_LEARN, summary)
    if mode == "line-parabola":
        m, c = _val(v.get("m"), "m", True), _val(v.get("c"), "c", True)
        pa, pb, pd = _val(v.get("pa"), "a"), _val(v.get("pb"), "b", True), _val(v.get("pd"), "d", True)
        if pa == 0:
            raise CalcError("a cannot be 0 (the curve would be a straight line)")
        line = "y = %s" % _expr([(m, "x"), (c, "")])
        curve = "y = %s" % _expr([(pa, "x\u00b2"), (pb, "x"), (pd, "")])
        qa, qb, qc = pa, pb - m, pd - c
        q = _quad_core(qa, qb, qc)
        working = ["The line: %s" % line, "The parabola: %s" % curve,
                   "Where they meet the y-values are equal, so set the right-hand sides equal: %s = %s"
                   % (_expr([(pa, "x\u00b2"), (pb, "x"), (pd, "")]), _expr([(m, "x"), (c, "")])),
                   "Make one side zero: %s = 0" % _expr([(qa, "x\u00b2"), (qb, "x"), (qc, "")]),
                   "Discriminant: \u0394 = %s\u00b2 \u2212 4 \u00d7 %s \u00d7 %s = %s" % (_pf(qb), _pf(qa), _pf(qc), _fr(q["disc"]))]
        points = []
        if q["kind"] == "complex":
            working.append("\u0394 < 0, so the line and the parabola do not meet.")
            answer = [["Result", "No points of intersection"]]
            summary = "%s and %s do not meet" % (line, curve)
        else:
            working.append("\u0394 = 0, so the line touches the parabola at exactly one point (a tangent)." if q["kind"] == "equal"
                           else "\u0394 > 0, so the line cuts the parabola in two points.")
            for xr in q["roots"]:
                if isinstance(xr, Fraction):
                    yr = m * xr + c
                    working.append("x = %s: y = %s \u00d7 %s + %s = %s" % (_fr(xr), _pf(m), _pf(xr), _pf(c), _fr(yr)))
                    points.append("(%s ; %s)" % (_fr(xr), _fr(yr)))
                else:
                    yr = _dec(m) * xr + _dec(c)
                    working.append("x \u2248 %s: y \u2248 %s" % (_dstr(xr), _dstr(yr)))
                    points.append("(%s ; %s)" % (_dstr(xr), _dstr(yr)))
            answer = [["Points of intersection", " and ".join(points)]]
            summary = "%s and %s meet at %s" % (line, curve, " and ".join(points))
        sections = [
            {"heading": "A line and a parabola", "text": "To find where they meet, set the two y-expressions equal. That gives a quadratic equation in x.",
             "formula": "ax\u00b2 + bx + d = mx + c\nax\u00b2 + (b \u2212 m)x + (d \u2212 c) = 0"},
            {"heading": "How many points?", "text": "The discriminant of that quadratic tells you: \u0394 > 0 two points, \u0394 = 0 one point (tangent), \u0394 < 0 no points."},
            {"heading": "Finding y", "text": "Put each x-value into the straight-line equation, which is the simpler one."},
        ]
        return _result(answer, working, sections, summary)
    raise CalcError("Invalid choice")


# ================================================================== STATISTICS
_NUM = re.compile(r"^-?\d{1,12}(?:\.\d{1,8})?$", re.ASCII)
_PAIR = re.compile(r"^(-?\d{1,12}(?:\.\d{1,8})?):(\d{1,5})$", re.ASCII)


def _parse_list(text, label, minimum=1, maximum=200):
    toks = [t for t in re.split(r"[,;\s]+", "" if text is None else str(text).strip()) if t]
    if len(toks) < minimum:
        raise CalcError("%s: enter at least %d number%s, separated by commas" % (label, minimum, "" if minimum == 1 else "s"))
    if len(toks) > maximum:
        raise CalcError("%s: use at most %d numbers" % (label, maximum))
    out = []
    for t in toks:
        if not _NUM.match(t):
            raise CalcError("%s: '%s' is not a number" % (label, t[:20]))
        out.append(Fraction(Decimal(t)))
    return out


def _parse_pairs(text):
    toks = [t for t in re.split(r"[,;\s]+", "" if text is None else str(text).strip()) if t]
    if not toks:
        raise CalcError("Enter pairs like 5:3, 7:2 (value:frequency)")
    if len(toks) > 200:
        raise CalcError("Use at most 200 values")
    freq = {}
    for t in toks:
        mo = _PAIR.match(t)
        if not mo:
            raise CalcError("'%s' is not a pair like 5:3 (value:frequency)" % t[:20])
        f = int(mo.group(2))
        if f < 1:
            raise CalcError("Each frequency must be at least 1")
        key = Fraction(Decimal(mo.group(1)))
        freq[key] = freq.get(key, 0) + f
    return sorted(freq.items())


def _stats(pairs):
    n = sum(f for _, f in pairs)
    if n > 100000:
        raise CalcError("The total frequency is too large")

    def kth(k):
        run = 0
        for val, f in pairs:
            run += f
            if k <= run:
                return val

    def mid(lo, hi):
        cnt = hi - lo + 1
        if cnt % 2:
            return kth(lo + cnt // 2)
        return (kth(lo + cnt // 2 - 1) + kth(lo + cnt // 2)) / 2
    h = n // 2
    total = sum((val * f for val, f in pairs), Fraction(0))
    mean = total / n
    ss = sum((f * (val - mean) ** 2 for val, f in pairs), Fraction(0))
    top = max(f for _, f in pairs)
    modes = [val for val, f in pairs if f == top]
    if top == 1 and len(pairs) > 1 or n == 1:
        modes = []
    st = {"n": n, "sum": total, "mean": mean, "median": mid(1, n), "min": pairs[0][0], "max": pairs[-1][0],
          "q1": mid(1, h) if h >= 1 else None, "q3": mid(n - h + 1, n) if h >= 1 else None,
          "ss": ss, "pvar": ss / n, "svar": ss / (n - 1) if n > 1 else None, "modes": modes, "top": top}
    if st["q1"] is not None:
        iqr = st["q3"] - st["q1"]
        lo, hi = st["q1"] - Fraction(3, 2) * iqr, st["q3"] + Fraction(3, 2) * iqr
        st.update(iqr=iqr, lo=lo, hi=hi, outliers=[val for val, _ in pairs if val < lo or val > hi])
    return st


def _fx(vals, limit=12):
    shown = [_fr(x) for x in vals[:limit]]
    return " + ".join(shown) + (" + ..." if len(vals) > limit else "")


_STAT_LEARN = [
    {"heading": "Measures of central tendency", "text": "The mean is the sum divided by the number of values. The median is the middle value when the data is in order. The mode is the value that occurs most often.",
     "formula": "mean = \u03a3x \u00f7 n"},
    {"heading": "Measures of spread", "text": "The range is the biggest value minus the smallest. The interquartile range (IQR) is Q3 \u2212 Q1 and shows the spread of the middle half of the data.",
     "formula": "range = maximum \u2212 minimum\nIQR = Q3 \u2212 Q1"},
    {"heading": "Quartiles", "text": "Q1 is the median of the lower half of the data and Q3 is the median of the upper half. When there is an odd number of values, the median itself is left out of both halves."},
    {"heading": "Variance and standard deviation", "text": "They show how far values are from the mean, on average. Use the population formulas when you have all the data, and the sample formulas when your data is a sample.",
     "formula": "population variance = \u03a3(x \u2212 mean)\u00b2 \u00f7 n\nsample variance = \u03a3(x \u2212 mean)\u00b2 \u00f7 (n \u2212 1)\nstandard deviation = \u221avariance"},
    {"heading": "Outliers", "text": "A value is an outlier if it is more than 1.5 \u00d7 IQR below Q1 or above Q3.",
     "formula": "lower fence = Q1 \u2212 1.5 \u00d7 IQR\nupper fence = Q3 + 1.5 \u00d7 IQR"},
]


def _summary_result(pairs, ungrouped_vals=None):
    st = _stats(pairs)
    n = st["n"]
    working = []
    if ungrouped_vals is not None:
        working.append("Put the data in order: %s%s" % (", ".join(_fr(x) for x in sorted(ungrouped_vals)[:30]), " ..." if len(ungrouped_vals) > 30 else ""))
        working.append("n = %d values" % n)
        working.append("Sum = %s = %s" % (_fx(sorted(ungrouped_vals)), _fr(st["sum"])))
    else:
        working.append("n = \u03a3f = %d" % n)
        working.append("\u03a3fx = %s = %s" % (" + ".join("%s\u00d7%s" % (_fr(val), f) for val, f in pairs[:12]) + (" + ..." if len(pairs) > 12 else ""), _fr(st["sum"])))
    working.append("Mean = sum \u00f7 n = %s \u00f7 %d = %s" % (_fr(st["sum"]), n, _t(st["mean"])))
    working.append("Median: there are %d values, so the median is %s." % (n, ("the %s value" % _ord((n + 1) // 2)) if n % 2 else "the average of the %s and %s values" % (_ord(n // 2), _ord(n // 2 + 1))))
    working.append("Median = %s" % _t(st["median"]))
    if st["modes"]:
        working.append("Mode: the most frequent value%s (occurring %d times): %s" % ("s" if len(st["modes"]) > 1 else "", st["top"], ", ".join(_fr(x) for x in st["modes"])))
    else:
        working.append("Mode: no value occurs more often than the others, so there is no mode.")
    working.append("Range = maximum \u2212 minimum = %s \u2212 %s = %s" % (_fr(st["max"]), _pf(st["min"]), _fr(st["max"] - st["min"])))
    if st["q1"] is not None:
        working.append("Lower half = the first %d values, upper half = the last %d values (the median is left out when n is odd)." % (n // 2, n // 2))
        working.append("Q1 = %s, Q3 = %s, IQR = Q3 \u2212 Q1 = %s" % (_t(st["q1"]), _t(st["q3"]), _t(st["iqr"])))
        working.append("Outlier fences: Q1 \u2212 1.5 \u00d7 IQR = %s and Q3 + 1.5 \u00d7 IQR = %s. %s" % (_t(st["lo"]), _t(st["hi"]), ("Outliers: " + ", ".join(_fr(x) for x in st["outliers"])) if st["outliers"] else "There are no outliers."))
    working.append("\u03a3(x \u2212 mean)\u00b2 = %s" % _t(st["ss"]))
    working.append("Population variance = \u03a3(x \u2212 mean)\u00b2 \u00f7 n = %s \u00f7 %d = %s; standard deviation \u03c3 = \u221a%s = %s (rounded to 4 d.p. where needed)"
                   % (_t(st["ss"]), n, _t(st["pvar"]), _t(st["pvar"]), _sqrt_t(st["pvar"])))
    answer = [["Count (n)", str(n)], ["Sum", _s(st["sum"])], ["Mean", _s(st["mean"])], ["Median", _s(st["median"])],
              ["Mode", ", ".join(_fr(x) for x in st["modes"]) if st["modes"] else "No mode"],
              ["Range", _s(st["max"] - st["min"]) + " (%s to %s)" % (_fr(st["min"]), _fr(st["max"]))]]
    if st["q1"] is not None:
        answer += [["Q1", _s(st["q1"])], ["Q3", _s(st["q3"])], ["IQR", _s(st["iqr"])],
                   ["Outliers", ", ".join(_fr(x) for x in st["outliers"]) if st["outliers"] else "None"]]
    answer.append(["Standard deviation (population, \u03c3)", _sqrt_show(st["pvar"])])
    if st["svar"] is not None:
        working.append("Sample variance = \u03a3(x \u2212 mean)\u00b2 \u00f7 (n \u2212 1) = %s \u00f7 %d = %s; sample standard deviation s = \u221a%s = %s"
                       % (_t(st["ss"]), n - 1, _t(st["svar"]), _t(st["svar"]), _sqrt_t(st["svar"])))
        answer.append(["Standard deviation (sample, s)", _sqrt_show(st["svar"])])
    return _result(answer, working, _STAT_LEARN, "n = %d, mean = %s, median = %s" % (n, _s(st["mean"]), _s(st["median"])))


def _regression(v):
    xs = _parse_list(v.get("xs"), "x values", 2, 100)
    ys = _parse_list(v.get("ys"), "y values", 2, 100)
    if len(xs) != len(ys):
        raise CalcError("You need the same number of x values and y values (%d and %d)" % (len(xs), len(ys)))
    n = len(xs)
    mx, my = sum(xs, Fraction(0)) / n, sum(ys, Fraction(0)) / n
    sxx = sum(((x - mx) ** 2 for x in xs), Fraction(0))
    syy = sum(((y - my) ** 2 for y in ys), Fraction(0))
    sxy = sum(((x - mx) * (y - my) for x, y in zip(xs, ys)), Fraction(0))
    if sxx == 0:
        raise CalcError("All the x values are the same, so no line can be fitted")
    b = sxy / sxx
    a = my - b * mx
    working = ["n = %d pairs of values" % n,
               "Mean of x: x\u0305 = %s \u00f7 %d = %s;  mean of y: \u0233 = %s \u00f7 %d = %s"
               % (_fr(sum(xs, Fraction(0))), n, _s(mx), _fr(sum(ys, Fraction(0))), n, _s(my)),
               "\u03a3(x \u2212 x\u0305)\u00b2 = %s,  \u03a3(y \u2212 \u0233)\u00b2 = %s,  \u03a3(x \u2212 x\u0305)(y \u2212 \u0233) = %s" % (_s(sxx), _s(syy), _s(sxy)),
               "Gradient b = \u03a3(x \u2212 x\u0305)(y \u2212 \u0233) \u00f7 \u03a3(x \u2212 x\u0305)\u00b2 = %s \u00f7 %s = %s" % (_s(sxy), _s(sxx), _s(b)),
               "Intercept a = \u0233 \u2212 b x\u0305 = %s \u2212 %s \u00d7 %s = %s" % (_s(my), _pf(b) if b.denominator == 1 else _s(b), _s(mx), _s(a))]
    sign = MINUS if b < 0 else "+"
    line = "\u0177 = %s %s %sx" % (_s(a), sign, _s(abs(b)))
    working.append("Least squares regression line: " + line)
    answer = [["Regression line", line], ["Gradient (b)", _s(b)], ["Intercept (a)", _s(a)]]
    if syy != 0:
        with localcontext() as ctx:
            ctx.prec = 60
            r = _dec(sxy) / (_dec(sxx) * _dec(syy)).sqrt()
        rr = abs(r)
        strength = "strong" if rr >= Decimal("0.8") else "moderate" if rr >= Decimal("0.5") else "weak"
        direction = "positive" if r > 0 else "negative" if r < 0 else "no"
        working.append("Correlation coefficient r = \u03a3(x \u2212 x\u0305)(y \u2212 \u0233) \u00f7 \u221a(\u03a3(x \u2212 x\u0305)\u00b2 \u00d7 \u03a3(y \u2212 \u0233)\u00b2) = %s" % _dstr(r))
        band = "at least 0.8" if rr >= Decimal("0.8") else "between 0.5 and 0.8" if rr >= Decimal("0.5") else "below 0.5"
        working.append("|r| = %s is %s, so the relationship is %s and %s. r\u00b2 = %s." % (_dstr(rr), band, strength, direction, _dstr(r * r)))
        answer += [["Correlation coefficient (r)", _dstr(r)], ["Relationship", "%s, %s" % (strength, direction)]]
    else:
        answer.append(["Correlation coefficient (r)", "Not defined (all y values are the same)"])
    px = v.get("predict_x")
    if px is not None and str(px).strip() != "":
        xv = parse_fraction(px, "Predict for x")["value"]
        yv = a + b * xv
        working.append("Prediction: when x = %s, \u0177 = %s %s %s \u00d7 %s = %s" % (_fr(xv), _s(a), sign, _s(abs(b)), _pf(xv), _s(yv)))
        answer.append(["Prediction at x = %s" % _fr(xv), _s(yv)])
    sections = [
        {"heading": "Least squares regression line", "text": "The line y = a + bx that fits the points best, by making the sum of the squares of the vertical distances as small as possible.",
         "formula": "b = \u03a3(x \u2212 x\u0305)(y \u2212 \u0233) \u00f7 \u03a3(x \u2212 x\u0305)\u00b2\na = \u0233 \u2212 b x\u0305"},
        {"heading": "Correlation coefficient", "text": "r is always between \u22121 and 1. Close to 1 is a strong positive relationship, close to \u22121 a strong negative one, close to 0 means no linear relationship."},
        {"heading": "Predicting", "text": "Put an x-value into the line to predict y. It is safest inside the range of your data. A strong correlation does not prove one thing causes the other."},
    ]
    return _result(answer, working, sections, "%s, r = %s" % (line, _dstr(r) if syy != 0 else "undefined"))


def statistics_calc(v):
    v = v if isinstance(v, dict) else {}
    mode = v.get("mode")
    if mode == "summary":
        vals = _parse_list(v.get("data"), "Data")
        counts = {}
        for x in vals:
            counts[x] = counts.get(x, 0) + 1
        return _summary_result(sorted(counts.items()), vals)
    if mode == "frequency":
        return _summary_result(_parse_pairs(v.get("pairs")))
    if mode == "regression":
        return _regression(v)
    raise CalcError("Invalid choice")


# ============================================================= COMPLEX NUMBERS
_CPART = re.compile(r"[+-]?[^+-]+")
_COEF = re.compile(r"^[+-]?\d{1,9}(?:\.\d{1,9})?(?:/\d{1,9})?$", re.ASCII)


def _coef(s, label):
    if not _COEF.match(s):
        raise CalcError("%s: enter a complex number like 3+4i, 2-i, 5 or -2i" % label)
    if "/" in s:
        n, d = s.split("/")
        if int(d) == 0:
            raise CalcError(label + ": the denominator cannot be zero")
        return Fraction(Decimal(n), int(d)) if "." in n else Fraction(int(n), int(d))
    return Fraction(Decimal(s))


def parse_complex(text, label="Number"):
    t = re.sub(r"\s+", "", "" if text is None else str(text)).replace("\u2212", "-").lower().replace("j", "i")
    if not t or len(t) > 40 or not re.match(r"^[0-9.+\-i/]+$", t):
        raise CalcError("%s: enter a complex number like 3+4i, 2-i, 5 or -2i" % label)
    parts = _CPART.findall(t)
    if "".join(parts) != t:
        raise CalcError("%s: enter a complex number like 3+4i, 2-i, 5 or -2i" % label)
    re_p = im_p = None
    for p in parts:
        if p.endswith("i"):
            co = p[:-1]
            val = Fraction(1) if co in ("", "+") else Fraction(-1) if co == "-" else _coef(co, label)
            if im_p is not None:
                raise CalcError("%s: only one imaginary part is allowed" % label)
            im_p = val
        else:
            if re_p is not None:
                raise CalcError("%s: only one real part is allowed" % label)
            re_p = _coef(p, label)
    return (re_p or Fraction(0)), (im_p or Fraction(0))


def _cx(re_, im_):
    if im_ == 0:
        return _fr(re_)
    if abs(im_) == 1:
        mag = "i"
    elif im_.denominator != 1:
        mag = "(%s)i" % _fr(abs(im_))
    else:
        mag = "%si" % _fr(abs(im_))
    if re_ == 0:
        return ("-" if im_ < 0 else "") + mag
    return "%s %s %s" % (_fr(re_), MINUS if im_ < 0 else "+", mag)


def _br(z):
    return "(%s)" % _cx(*z)


def _mul(z, w):
    return (z[0] * w[0] - z[1] * w[1], z[0] * w[1] + z[1] * w[0])


def _div(z, w):
    d = w[0] ** 2 + w[1] ** 2
    return ((z[0] * w[0] + z[1] * w[1]) / d, (z[1] * w[0] - z[0] * w[1]) / d)


def _modulus_text(z):
    sq = z[0] ** 2 + z[1] ** 2
    ex = _sqrt_exact(sq)
    if ex is not None:
        return _fr(ex)
    if sq.denominator == 1:
        fac = _factor(sq.numerator) if sq.numerator <= 10 ** 10 else {}
        k = r = 1
        for p, e in fac.items():
            k *= p ** (e // 2)
            r *= p ** (e % 2)
        if k > 1:
            return "%d\u221a%d (\u2248 %s)" % (k, r, _dstr(_dsqrt(sq)))
        return "\u221a%s (\u2248 %s)" % (_fr(sq), _dstr(_dsqrt(sq)))
    return "\u2248 " + _dstr(_dsqrt(sq))


def _arg_deg(z):
    return math.degrees(math.atan2(float(z[1]), float(z[0])))


_CX_LEARN = [
    {"heading": "Complex numbers", "text": "A complex number has a real part and an imaginary part: a + bi, where i is the number with i\u00b2 = \u22121.",
     "formula": "i\u00b2 = \u22121\n(a + bi)"},
    {"heading": "Adding and subtracting", "text": "Add or subtract the real parts and the imaginary parts separately.",
     "formula": "(a + bi) + (c + di) = (a + c) + (b + d)i"},
    {"heading": "Multiplying", "text": "Multiply out the brackets like in algebra, then use i\u00b2 = \u22121.",
     "formula": "(a + bi)(c + di) = (ac \u2212 bd) + (ad + bc)i"},
    {"heading": "Dividing", "text": "Multiply the top and the bottom by the conjugate of the bottom. The conjugate of c + di is c \u2212 di. The bottom then becomes the real number c\u00b2 + d\u00b2.",
     "formula": "(a + bi) \u00f7 (c + di) = ((ac + bd) + (bc \u2212 ad)i) \u00f7 (c\u00b2 + d\u00b2)"},
    {"heading": "Modulus, argument and polar form", "text": "The modulus is the distance from 0 on the complex plane. The argument is the angle from the positive real axis.",
     "formula": "|z| = \u221a(a\u00b2 + b\u00b2)\n\u03b8 = tan\u207b\u00b9(b \u00f7 a) (adjust for the quadrant)\nz = r(cos \u03b8 + i sin \u03b8)"},
]


def complex_calc(v):
    v = v if isinstance(v, dict) else {}
    mode = v.get("mode")
    if mode in ("add", "subtract", "multiply", "divide"):
        z, w = parse_complex(v.get("z"), "First number"), parse_complex(v.get("w"), "Second number")
        if mode in ("add", "subtract"):
            sg = 1 if mode == "add" else -1
            res = (z[0] + sg * w[0], z[1] + sg * w[1])
            sym = "+" if sg == 1 else MINUS
            working = ["%s %s %s" % (_br(z), sym, _br(w)),
                       "Real parts: %s %s %s = %s" % (_pf(z[0]), sym, _pf(w[0]), _fr(res[0])),
                       "Imaginary parts: %s %s %s = %s" % (_pf(z[1]), sym, _pf(w[1]), _fr(res[1])),
                       "Answer: %s" % _cx(*res)]
        elif mode == "multiply":
            res = _mul(z, w)
            a, b, c, d = z[0], z[1], w[0], w[1]
            working = ["%s \u00d7 %s" % (_br(z), _br(w)),
                       "Use (a + bi)(c + di) = (ac \u2212 bd) + (ad + bc)i, with a = %s, b = %s, c = %s, d = %s" % (_fr(a), _fr(b), _fr(c), _fr(d)),
                       "Real part: ac \u2212 bd = %s \u00d7 %s \u2212 %s \u00d7 %s = %s" % (_pf(a), _pf(c), _pf(b), _pf(d), _fr(res[0])),
                       "Imaginary part: ad + bc = %s \u00d7 %s + %s \u00d7 %s = %s" % (_pf(a), _pf(d), _pf(b), _pf(c), _fr(res[1])),
                       "Answer: %s" % _cx(*res)]
        else:
            if w == (0, 0):
                raise CalcError("You cannot divide by zero")
            res = _div(z, w)
            a, b, c, d = z[0], z[1], w[0], w[1]
            den = c * c + d * d
            conj = (c, -d)
            top = _mul(z, conj)
            working = ["%s \u00f7 %s" % (_br(z), _br(w)),
                       "Multiply the top and the bottom by the conjugate of the bottom, %s:" % _br(conj),
                       "Bottom: %s \u00d7 %s = %s\u00b2 + %s\u00b2 = %s" % (_br(w), _br(conj), _pf(c), _pf(d), _fr(den)),
                       "Top: %s \u00d7 %s = %s" % (_br(z), _br(conj), _cx(*top)),
                       "Answer: (%s) \u00f7 %s = %s" % (_cx(*top), _fr(den), _cx(*res))]
        symbol = {"add": "+", "subtract": MINUS, "multiply": "\u00d7", "divide": "\u00f7"}[mode]
        answer = [["Calculation", "%s %s %s" % (_br(z), symbol, _br(w))], ["Answer", _cx(*res)]]
        if res[0].denominator != 1 or res[1].denominator != 1:
            answer.append(["Decimal form", "%s %s %si" % (_s(res[0]), "+" if res[1] >= 0 else MINUS, _s(abs(res[1])))])
        return _result(answer, working, _CX_LEARN, "%s %s %s = %s" % (_br(z), symbol, _br(w), _cx(*res)))
    if mode == "properties":
        z = parse_complex(v.get("z"), "Number")
        a, b = z
        mod_sq = a * a + b * b
        working = ["z = %s, so the real part is %s and the imaginary part is %s" % (_cx(a, b), _fr(a), _fr(b)),
                   "Conjugate: change the sign of the imaginary part: %s" % _cx(a, -b),
                   "Modulus: |z| = \u221a(a\u00b2 + b\u00b2) = \u221a(%s\u00b2 + %s\u00b2) = \u221a%s = %s" % (_pf(a), _pf(b), _fr(mod_sq), _modulus_text(z))]
        answer = [["z", _cx(a, b)], ["Conjugate", _cx(a, -b)], ["Modulus |z|", _modulus_text(z)]]
        if mod_sq != 0:
            theta = _arg_deg(z)
            r = float(_dsqrt(mod_sq))
            working.append("Argument: \u03b8 = tan\u207b\u00b9(b \u00f7 a) adjusted for the quadrant = %s\u00b0 (measured from the positive real axis)" % _g(theta, 2))
            working.append("Polar form: z = r(cos \u03b8 + i sin \u03b8) = %s(cos %s\u00b0 + i sin %s\u00b0)" % (_g(r, 4), _g(theta, 2), _g(theta, 2)))
            inv = (a / mod_sq, -b / mod_sq)
            working.append("Reciprocal: 1 \u00f7 z = conjugate \u00f7 |z|\u00b2 = (%s) \u00f7 %s = %s" % (_cx(a, -b), _fr(mod_sq), _cx(*inv)))
            answer += [["Argument \u03b8", "%s\u00b0" % _g(theta, 2)],
                       ["Polar form", "%s(cos %s\u00b0 + i sin %s\u00b0)" % (_g(r, 4), _g(theta, 2), _g(theta, 2))], ["Reciprocal 1/z", _cx(*inv)]]
        else:
            working.append("z = 0 has no argument and no reciprocal.")
            answer.append(["Argument", "Not defined for 0"])
        return _result(answer, working, _CX_LEARN, "z = %s: |z| = %s" % (_cx(a, b), _modulus_text(z)))
    if mode == "power":
        z = parse_complex(v.get("z"), "Number")
        t = "" if v.get("n") is None else str(v.get("n")).strip()
        if not re.match(r"^-?\d{1,2}$", t, re.ASCII) or not -20 <= int(t) <= 20:
            raise CalcError("The power must be a whole number from -20 to 20")
        n = int(t)
        if z == (0, 0) and n <= 0:
            raise CalcError("0 to the power %d is not defined" % n)
        cur = (Fraction(1), Fraction(0))
        working = ["z = %s and we want z%s" % (_cx(*z), _sup(n))]
        for k in range(1, abs(n) + 1):
            prev = cur
            cur = _mul(prev, z)
            if 2 <= k <= 6:
                working.append("z%s = %s \u00d7 %s = %s" % (_sup(k), _br(prev), _br(z), _cx(*cur)))
        if abs(n) > 6:
            working.append("Keep multiplying by z. After %d multiplications: z%s = %s" % (abs(n), _sup(abs(n)), _cx(*cur)))
        res = cur
        if n < 0:
            working.append("A negative power means 1 \u00f7 z%d: 1 \u00f7 %s = %s" % (abs(n), _br(cur), _cx(*_div((Fraction(1), Fraction(0)), cur))))
            res = _div((Fraction(1), Fraction(0)), cur)
        if z != (0, 0) and n != 0:
            r = float(_dsqrt(z[0] ** 2 + z[1] ** 2))
            th = _arg_deg(z)
            working.append("De Moivre's theorem check: z%d = r%d(cos %d\u03b8 + i sin %d\u03b8) with r = %s, \u03b8 = %s\u00b0" % (n, n, n, n, _g(r, 4), _g(th, 2)))
        answer = [["z", _cx(*z)], ["Power", str(n)], ["Answer", _cx(*res)]]
        sections = _CX_LEARN[:3] + [{"heading": "Powers of i", "text": "The powers of i repeat in a cycle of four.", "formula": "i\u00b9 = i, i\u00b2 = \u22121, i\u00b3 = \u2212i, i\u2074 = 1"}]
        return _result(answer, working, sections, "%s^%d = %s" % (_br(z), n, _cx(*res)))
    raise CalcError("Invalid choice")
