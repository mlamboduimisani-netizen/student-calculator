"""Maths III: functions, coordinate geometry and graph plotting."""
import math
import re
from fractions import Fraction

import algebra as al
from algebra import _txt
import exprs as ex
from calc_engine import CalcError
from explain import _result
from maths1 import _fr, _g, parse_fraction
from maths2 import MINUS, _dec, _dsqrt, _dstr, _expr, _fd, _pf, _quad_core, _sqrt_exact, _surd_of, _t, _val


def _angle(v):
    return "deg" if v.get("angle") == "deg" else "rad"


def _bad_function(text):
    return CalcError("f(x) is not defined at x = %s (it would need a division by zero or the square root of a negative number)" % text)


# ================================================================== FUNCTIONS
def functions_calc(v):
    v = v if isinstance(v, dict) else {}
    mode = v.get("mode")
    if mode in ("linear", "quadratic", "hyperbola", "exponential"):
        v, mode = dict(v, kind=mode), "analyse"
    if mode == "evaluate":
        return _evaluate(v)
    if mode == "table":
        return _table(v)
    if mode == "compose":
        return _compose(v)
    if mode == "analyse":
        return _analyse(v)
    raise CalcError("Invalid choice")


_FN_LEARN = [
    {"heading": "What is a function?", "text": "A function takes an input x and gives exactly one output f(x). f(x) is read 'f of x'.",
     "formula": "f(x) = 2x + 1  means  f(3) = 2(3) + 1 = 7"},
    {"heading": "Evaluating", "text": "To work out f(a), replace every x in the formula with the number a (use brackets) and calculate."},
    {"heading": "Not defined", "text": "A function is not defined where the calculation is impossible, for example dividing by zero or taking the square root of a negative number."},
]


def _evaluate(v):
    ftxt, xtxt = _txt(v.get("f")), _txt(v.get("x"))
    angle = _angle(v)
    fn = ex.compile_function(ftxt, angle)
    xv = ex.constant(xtxt, angle)
    y = ex.safe_value(fn, xv)
    if y is None:
        raise _bad_function(xtxt)
    exact = None
    try:
        p, _ = al.parse_poly(ftxt)
        al.only_letter(p, "x")
        exact = al.peval(p, {"x": parse_fraction(xtxt)["value"]})
    except CalcError:
        exact = None
    result = _fd(exact) if exact is not None else _g(y, 8)
    working = ["The function: f(x) = %s" % ftxt,
               "Replace x with %s: f(%s) = %s" % (xtxt, xtxt, ex.substituted(ftxt, xtxt)),
               "Calculate: f(%s) = %s" % (xtxt, result)]
    if angle == "deg" and re.search(r"sin|cos|tan", ftxt, re.I):
        working.append("Angles are in degrees.")
    answer = [["Function", "f(x) = " + ftxt], ["x", xtxt], ["f(%s)" % xtxt, result]]
    return _result(answer, working, _FN_LEARN, "f(%s) = %s for f(x) = %s" % (xtxt, result, ftxt))


def _table(v):
    ftxt = _txt(v.get("f"))
    angle = _angle(v)
    fn = ex.compile_function(ftxt, angle)
    a, b, s = (ex.constant(v.get(k), angle) for k in ("start", "end", "step"))
    if s <= 0:
        raise CalcError("The step must be above 0")
    if b < a:
        raise CalcError("The last x-value must not be smaller than the first")
    n = int(math.floor((b - a) / s + 1e-9)) + 1
    if n > 50:
        raise CalcError("That gives %d rows. Use a bigger step so there are at most 50" % n)
    rows = []
    for i in range(n):
        x = a + i * s
        y = ex.safe_value(fn, x)
        rows.append((x, y))
    answer = [["x = %s" % _g(x, 6), ("%s" % _g(y, 6)) if y is not None else "not defined"] for x, y in rows]
    working = ["The function: f(x) = %s" % ftxt, "Put each x-value into f(x), one at a time. The first few:"]
    for x, y in rows[:3]:
        xs = _g(x, 6)
        working.append("x = %s: %s = %s" % (xs, ex.substituted(ftxt, xs), _g(y, 6) if y is not None else "not defined"))
    working.append("Continue the same way for the other %d x-value%s." % (max(0, n - 3), "" if n - 3 == 1 else "s"))
    sections = _FN_LEARN + [{"heading": "Table of values", "text": "A table of values is how you plot a graph: work out f(x) for several x-values, then plot each pair (x ; y) as a point and join them with a smooth line."}]
    return _result(answer, working, sections, "Table of f(x) = %s from x = %s to %s" % (ftxt, _g(a, 6), _g(b, 6)))


def _compose(v):
    ftxt, gtxt = _txt(v.get("f")), _txt(v.get("g"))
    pf, _ = al.parse_poly(ftxt)
    pg, _ = al.parse_poly(gtxt)
    al.only_letter(pf, "x")
    al.only_letter(pg, "x")
    working = ["f(x) = %s and g(x) = %s" % (al.ptext(pf), al.ptext(pg))]
    answer = []
    for name, outer, inner, otxt, itxt in (("f(g(x))", pf, pg, ftxt, gtxt), ("g(f(x))", pg, pf, gtxt, ftxt)):
        subst = re.sub(r"x", "(%s)" % itxt, otxt)
        p2, steps = al.parse_poly(subst)
        res = al.psubst(outer, "x", inner)
        working.append("%s: replace every x in %s with (%s): %s" % (name, name[0] + "(x)", itxt, subst))
        working += steps[:3]
        working.append("%s = %s" % (name, al.ptext(res)))
        answer.append([name, al.ptext(res)])
    answer.append(["Are they the same?", "Yes" if al.psubst(pf, "x", pg) == al.psubst(pg, "x", pf) else "No (the order matters)"])
    sections = [
        {"heading": "Composite functions", "text": "f(g(x)) means: do g first, then put the answer into f. Replace every x in f with the whole of g(x).",
         "formula": "f(x) = x + 1, g(x) = 2x  gives  f(g(x)) = 2x + 1"},
        {"heading": "Order matters", "text": "f(g(x)) and g(f(x)) are usually different. Check the order carefully."},
    ]
    return _result(answer, working, sections, "f(g(x)) = %s" % al.ptext(al.psubst(pf, "x", pg)))


def _pt(x, y):
    return "(%s ; %s)" % (x, y)


def _analyse(v):
    kind = v.get("kind")
    if kind == "linear":
        return _an_linear(v)
    if kind == "quadratic":
        return _an_quadratic(v)
    if kind == "hyperbola":
        return _an_hyperbola(v)
    if kind == "exponential":
        return _an_exponential(v)
    raise CalcError("Choose the type of function")


def _an_linear(v):
    m, c = _val(v.get("m"), "m"), _val(v.get("c"), "c", True)
    eq = "y = " + (_expr([(m, "x"), (c, "")]))
    working = ["The function: %s, a straight line with gradient m = %s and y-intercept c = %s." % (eq, _fr(m), _fr(c)),
               "y-intercept: put x = 0, so y = %s. The point is %s." % (_fr(c), _pt(0, _fr(c)))]
    answer = [["Function", eq], ["Gradient", _fr(m)], ["y-intercept", _pt(0, _fr(c))]]
    if m != 0:
        xi = -c / m
        working.append("x-intercept: put y = 0, so %s = 0 and x = %s \u00f7 %s = %s. The point is %s." % (_expr([(m, "x"), (c, "")]), _fr(-c), _pf(m), _fd(xi), _pt(_fr(xi), 0)))
        answer.append(["x-intercept", _pt(_fr(xi), 0)])
        inv = al.ptext({(("x", 1),): 1 / m, (): -c / m})
        working.append("Inverse: swap x and y (x = %s) and make y the subject: y = %s." % (_expr([(m, "y"), (c, "")]), inv))
        answer += [["Increasing or decreasing", "Increasing" if m > 0 else "Decreasing"], ["Domain", "x \u2208 \u211d"], ["Range", "y \u2208 \u211d"], ["Inverse", "y = " + inv]]
    else:
        working.append("The gradient is 0, so this is a horizontal line y = %s. It has no x-intercept (unless c = 0) and it has no inverse function." % _fr(c))
        answer += [["x-intercept", "None" if c != 0 else "The whole x-axis"], ["Domain", "x \u2208 \u211d"], ["Range", "y = " + _fr(c)]]
    sections = [
        {"heading": "Straight line", "text": "y = mx + c. The gradient m tells you how steep the line is. c is where it crosses the y-axis.",
         "formula": "m = (y\u2082 \u2212 y\u2081) \u00f7 (x\u2082 \u2212 x\u2081)"},
        {"heading": "Intercepts", "text": "For the y-intercept put x = 0. For the x-intercept put y = 0."},
        {"heading": "Inverse", "text": "Swap x and y and make y the subject. The graph of the inverse is the reflection in the line y = x."},
    ]
    return _result(answer, working, sections, "%s: gradient %s, y-intercept %s" % (eq, _fr(m), _fr(c)))


def _an_quadratic(v):
    a, b, c = _val(v.get("a"), "a"), _val(v.get("b"), "b", True), _val(v.get("c"), "c", True)
    if a == 0:
        raise CalcError("a cannot be 0 (the graph would be a straight line)")
    q = _quad_core(a, b, c)
    eq = "y = " + _expr([(a, "x\u00b2"), (b, "x"), (c, "")])
    xv, yv = -b / (2 * a), c - b * b / (4 * a)
    working = ["The function: %s, a parabola. a = %s is %s, so it is %s." % (eq, _fr(a), "positive" if a > 0 else "negative", "a smile (opens upwards)" if a > 0 else "a frown (opens downwards)"),
               "y-intercept: put x = 0, so y = %s. The point is %s." % (_fr(c), _pt(0, _fr(c))),
               "Turning point: x = \u2212b \u00f7 2a = %s, y = %s. The point is %s." % (_fd(xv), _fd(yv), _pt(_fr(xv), _fr(yv))),
               "Axis of symmetry: the vertical line x = %s." % _fr(xv),
               "x-intercepts: solve %s = 0. The discriminant is \u0394 = b\u00b2 \u2212 4ac = %s." % (_expr([(a, "x\u00b2"), (b, "x"), (c, "")]), _fr(q["disc"]))]
    if q["kind"] == "complex":
        xi = "None (\u0394 < 0, the graph does not touch the x-axis)"
    elif q["kind"] == "equal":
        xi = _pt(_fr(q["roots"][0]), 0) + " (the graph touches the x-axis)"
    else:
        pts = [_pt(_fr(r) if isinstance(r, Fraction) else _dstr(r), 0) for r in q["roots"]]
        xi = " and ".join(pts)
    working.append("x-intercepts: %s" % xi)
    answer = [["Function", eq], ["Shape", "Smile (minimum)" if a > 0 else "Frown (maximum)"], ["y-intercept", _pt(0, _fr(c))], ["x-intercepts", xi],
              ["Turning point", _pt(_fr(xv), _fr(yv))], ["Axis of symmetry", "x = " + _fr(xv)], ["Domain", "x \u2208 \u211d"],
              ["Range", "y %s %s" % ("\u2265" if a > 0 else "\u2264", _fr(yv))]]
    sections = [
        {"heading": "The parabola", "text": "y = ax\u00b2 + bx + c. If a > 0 it opens upwards and the turning point is a minimum. If a < 0 it opens downwards and the turning point is a maximum.",
         "formula": "turning point: x = \u2212b \u00f7 2a"},
        {"heading": "Intercepts", "text": "y-intercept: x = 0 gives y = c. x-intercepts: solve ax\u00b2 + bx + c = 0 (factorise or use the formula). The discriminant tells you how many there are."},
        {"heading": "Range", "text": "The range is every y-value the graph reaches, from the turning point upwards (smile) or downwards (frown)."},
    ]
    return _result(answer, working, sections, "%s: turning point %s" % (eq, _pt(_fr(xv), _fr(yv))))


def _hyp_text(a, p, q):
    """y = a/(x - p) + q, leaving out what is zero."""
    pt = "x" if p == 0 else "(x %s %s)" % (MINUS if p > 0 else "+", _fr(abs(p)))
    return "y = %s/%s%s" % (_fr(a), pt, (" %s %s" % (MINUS if q < 0 else "+", _fr(abs(q)))) if q != 0 else "")


def _an_hyperbola(v):
    a, p, q = _val(v.get("a"), "a"), _val(v.get("p"), "p", True), _val(v.get("q"), "q", True)
    if a == 0:
        raise CalcError("a cannot be 0")
    eq = _hyp_text(a, p, q)
    working = ["The function: %s, a hyperbola with a = %s, p = %s and q = %s." % (eq, _fr(a), _fr(p), _fr(q)),
               "Asymptotes (lines the graph gets closer to but never touches): the vertical line x = p = %s and the horizontal line y = q = %s." % (_fr(p), _fr(q))]
    answer = [["Function", eq], ["Vertical asymptote", "x = " + _fr(p)], ["Horizontal asymptote", "y = " + _fr(q)]]
    if p != 0:
        yi = q - a / p
        working.append("y-intercept: put x = 0, so y = %s \u00f7 (0 %s %s) + %s = %s. The point is %s." % (_fr(a), MINUS, _pf(p), _pf(q), _fd(yi), _pt(0, _fr(yi))))
        answer.append(["y-intercept", _pt(0, _fr(yi))])
    else:
        working.append("There is no y-intercept, because x = 0 is the vertical asymptote.")
        answer.append(["y-intercept", "None (x = 0 is an asymptote)"])
    if q != 0:
        xi = p - a / q
        working.append("x-intercept: put y = 0, so %s \u00f7 (x %s %s) = %s, which gives x = %s. The point is %s." % (_fr(a), MINUS, _pf(p), _fr(-q), _fd(xi), _pt(_fr(xi), 0)))
        answer.append(["x-intercept", _pt(_fr(xi), 0)])
    else:
        working.append("There is no x-intercept, because %s \u00f7 (x %s %s) can never equal 0." % (_fr(a), MINUS, _pf(p)))
        answer.append(["x-intercept", "None"])
    answer += [["Domain", "x \u2208 \u211d, x \u2260 %s" % _fr(p)], ["Range", "y \u2208 \u211d, y \u2260 %s" % _fr(q)],
               ["Branches", "Top right and bottom left of the asymptotes" if a > 0 else "Top left and bottom right of the asymptotes"],
               ["Lines of symmetry", "y = %s and y = %s" % (_expr([(Fraction(1), "x"), (q - p, "")]), _expr([(Fraction(-1), "x"), (p + q, "")]))],
               ["Inverse", _hyp_text(a, q, p)]]
    working.append("The graph has two branches. Because a is %s they lie in the %s." % ("positive" if a > 0 else "negative", "top right and bottom left" if a > 0 else "top left and bottom right"))
    sections = [
        {"heading": "The hyperbola", "text": "y = a \u00f7 (x \u2212 p) + q. The graph has two separate branches that get closer and closer to two lines called asymptotes.",
         "formula": "vertical asymptote: x = p\nhorizontal asymptote: y = q"},
        {"heading": "Domain and range", "text": "x can be anything except p (that would mean dividing by zero), and y can be anything except q."},
        {"heading": "Intercepts", "text": "Put x = 0 for the y-intercept and y = 0 for the x-intercept. There may be none."},
    ]
    return _result(answer, working, sections, "%s: asymptotes x = %s and y = %s" % (eq, _fr(p), _fr(q)))


def _base_text(b):
    return _fr(b) if b.denominator == 1 else "(%s)" % _fr(b)


def _exp_text(a, b, p, q):
    expo = "x" if p == 0 else "(x %s %s)" % (MINUS if p > 0 else "+", _fr(abs(p)))
    coef = "" if a == 1 else ("-" if a == -1 else _fr(a) + "\u00b7")
    return "y = %s%s^%s%s" % (coef, _base_text(b), expo, (" %s %s" % (MINUS if q < 0 else "+", _fr(abs(q)))) if q != 0 else "")


def _exp_inverse(a, b, p, q):
    arg = "x" if q == 0 else "(x %s %s)" % ("+" if q < 0 else MINUS, _fr(abs(q)))
    if a != 1:
        arg = "%s/%s" % (arg, _fr(a) if a.denominator == 1 and a > 0 else "(%s)" % _fr(a))
    lg = "log_%s(%s)" % (_base_text(b), arg)
    if p == 0:
        return "y = " + lg
    return "y = %s %s %s" % (lg, "+" if p > 0 else MINUS, _fr(abs(p)))


def _an_exponential(v):
    a, b = _val(v.get("a"), "a"), _val(v.get("b"), "b")
    p, q = _val(v.get("p"), "p", True), _val(v.get("q"), "q", True)
    if a == 0:
        raise CalcError("a cannot be 0")
    if b <= 0 or b == 1:
        raise CalcError("b must be above 0 and not equal to 1")
    expo = "x" if p == 0 else "(x %s %s)" % (MINUS if p > 0 else "+", _fr(abs(p)))
    eq = _exp_text(a, b, p, q)
    working = ["The function: %s, an exponential graph with a = %s, base b = %s, p = %s and q = %s." % (eq, _fr(a), _fr(b), _fr(p), _fr(q)),
               "Horizontal asymptote: the line y = q = %s (the graph gets close to it but never touches it)." % _fr(q)]
    if p.denominator == 1:
        yi = a * b ** int(-p) + q
        working.append("y-intercept: put x = 0, so y = %s \u00d7 %s^%s + %s = %s. The point is %s." % (_fr(a), _pf(b), _fr(-p), _pf(q), _fd(yi), _pt(0, _fr(yi))))
        yi_text = _pt(0, _fr(yi))
    else:
        yif = float(a) * float(b) ** float(-p) + float(q)
        working.append("y-intercept: put x = 0, so y = %s (to 4 d.p.). The point is (0 ; %s)." % (_g(yif, 4), _g(yif, 4)))
        yi_text = _pt(0, _g(yif, 4))
    ratio = -q / a
    if ratio > 0:
        xi = float(p) + math.log(float(ratio)) / math.log(float(b))
        working.append("x-intercept: put y = 0, so %s \u00d7 %s^%s = %s, so %s^%s = %s. Take logs: x = %s + log_%s(%s) = %s (to 4 d.p.)."
                       % (_fr(a), _pf(b), expo, _fr(-q), _pf(b), expo, _fr(ratio), _fr(p), _fr(b), _fr(ratio), _g(xi, 4)))
        xi_text = _pt(_g(xi, 4), 0)
    else:
        working.append("x-intercept: there is none, because %s^%s would have to equal %s, which is not positive." % (_pf(b), expo, _fr(ratio)))
        xi_text = "None"
    rising = (a > 0 and b > 1) or (a < 0 and b < 1)
    answer = [["Function", eq], ["Horizontal asymptote", "y = " + _fr(q)], ["y-intercept", yi_text], ["x-intercept", xi_text],
              ["Domain", "x \u2208 \u211d"], ["Range", "y %s %s" % (">" if a > 0 else "<", _fr(q))],
              ["Increasing or decreasing", "Increasing" if rising else "Decreasing"],
              ["Inverse", _exp_inverse(a, b, p, q)]]
    working.append("It is %s because %s and b = %s is %s 1." % ("increasing" if rising else "decreasing", "a is %s" % ("positive" if a > 0 else "negative"), _fr(b), "more than" if b > 1 else "less than"))
    sections = [
        {"heading": "Exponential graph", "text": "y = a\u00b7b^(x \u2212 p) + q. It grows (or shrinks) quickly and gets closer and closer to the horizontal asymptote y = q.",
         "formula": "asymptote: y = q"},
        {"heading": "Growth and decay", "text": "When a > 0, b > 1 it increases. When a > 0, 0 < b < 1 it decreases (decay). A negative a flips the graph upside down."},
        {"heading": "Inverse", "text": "The inverse of an exponential function is a logarithmic function: swap x and y, then use logs to make y the subject.",
         "formula": "y = b^x  \u2194  x = log_b(y)"},
    ]
    return _result(answer, working, sections, "%s: asymptote y = %s" % (eq, _fr(q)))


# ===================================================================== COORDINATE GEOMETRY
def _point(v, i):
    return _val(v.get("x%d" % i), "x%d" % i), _val(v.get("y%d" % i), "y%d" % i)


def _ptx(P):
    return _pt(_fr(P[0]), _fr(P[1]))


def _d2(P, Q):
    return (Q[0] - P[0]) ** 2 + (Q[1] - P[1]) ** 2


def _d2text(d2):
    ex_ = _sqrt_exact(d2)
    if ex_ is not None:
        return _fr(ex_)
    dec = _dstr(_dsqrt(d2))
    if d2.denominator == 1:
        return "%s (\u2248 %s)" % (_surd_of(d2), dec)
    return "\u2248 " + dec


def _line_eq(m, c):
    return "y = " + _expr([(m, "x"), (c, "")])


def _general(m, c):
    L = m.denominator * c.denominator // math.gcd(m.denominator, c.denominator)
    A, B, C = m * L, Fraction(-L), c * L
    if A < 0 or (A == 0 and B < 0):
        A, B, C = -A, -B, -C
    return al.ptext(al._clean({(("x", 1),): A, (("y", 1),): B, (): C})) + " = 0"


def _line_through(P, m):
    c = P[1] - m * P[0]
    return m, c


_CG_LEARN = {
    "distance": {"heading": "Distance between two points", "text": "Use the theorem of Pythagoras on the horizontal and vertical differences.",
                 "formula": "d = \u221a((x\u2082 \u2212 x\u2081)\u00b2 + (y\u2082 \u2212 y\u2081)\u00b2)"},
    "midpoint": {"heading": "Midpoint", "text": "Average the x-values and average the y-values.", "formula": "M = ((x\u2081 + x\u2082) \u00f7 2 ; (y\u2081 + y\u2082) \u00f7 2)"},
    "gradient": {"heading": "Gradient", "text": "The gradient is the rise divided by the run. Parallel lines have equal gradients. Perpendicular lines have gradients that multiply to \u22121.",
                 "formula": "m = (y\u2082 \u2212 y\u2081) \u00f7 (x\u2082 \u2212 x\u2081)\nm\u2081 \u00d7 m\u2082 = \u22121 (perpendicular)"},
    "line": {"heading": "Equation of a straight line", "text": "Use a point and the gradient. Put the point in y \u2212 y\u2081 = m(x \u2212 x\u2081), then make y the subject.",
             "formula": "y \u2212 y\u2081 = m(x \u2212 x\u2081)\ny = mx + c"},
    "incl": {"heading": "Angle of inclination", "text": "The angle the line makes with the positive x-axis, measured anticlockwise (from 0\u00b0 to 180\u00b0).", "formula": "tan \u03b8 = m"},
}


def coordinate_calc(v):
    v = v if isinstance(v, dict) else {}
    mode = v.get("mode")
    if mode == "two-points":
        return _cg_two(v)
    if mode == "triangle":
        return _cg_triangle(v)
    if mode == "line":
        return _cg_line(v)
    if mode == "circle":
        return _cg_circle(v)
    if mode == "circle-general":
        return _cg_circle_general(v)
    raise CalcError("Invalid choice")


def _cg_two(v):
    A, B = _point(v, 1), _point(v, 2)
    if A == B:
        raise CalcError("The two points are the same point")
    dx, dy = B[0] - A[0], B[1] - A[1]
    d2 = dx * dx + dy * dy
    M = ((A[0] + B[0]) / 2, (A[1] + B[1]) / 2)
    working = ["A = %s and B = %s" % (_ptx(A), _ptx(B)),
               "Distance: AB = \u221a((x\u2082 \u2212 x\u2081)\u00b2 + (y\u2082 \u2212 y\u2081)\u00b2) = \u221a((%s)\u00b2 + (%s)\u00b2) = \u221a%s = %s" % (_fr(dx), _fr(dy), _fr(d2), _d2text(d2)),
               "Midpoint: M = ((%s + %s) \u00f7 2 ; (%s + %s) \u00f7 2) = %s" % (_fr(A[0]), _pf(B[0]), _fr(A[1]), _pf(B[1]), _ptx(M))]
    answer = [["Distance AB", _d2text(d2)], ["Midpoint", _ptx(M)]]
    if dx == 0:
        working += ["Gradient: x\u2081 = x\u2082, so the line is vertical and the gradient is undefined.", "Equation: x = %s" % _fr(A[0]),
                    "Angle of inclination: 90\u00b0",
                    "A line parallel to it is vertical. A line perpendicular to it is horizontal (gradient 0).",
                    "Perpendicular bisector: the horizontal line through the midpoint, y = %s" % _fr(M[1])]
        answer += [["Gradient", "Undefined (vertical line)"], ["Equation of line AB", "x = " + _fr(A[0])], ["Angle of inclination", "90\u00b0"],
                   ["Perpendicular bisector", "y = " + _fr(M[1])]]
    else:
        m = dy / dx
        m, c = _line_through(A, m)
        working += ["Gradient: m = (y\u2082 \u2212 y\u2081) \u00f7 (x\u2082 \u2212 x\u2081) = (%s \u2212 %s) \u00f7 (%s \u2212 %s) = %s \u00f7 %s = %s" % (_fr(B[1]), _pf(A[1]), _fr(B[0]), _pf(A[0]), _fr(dy), _pf(dx), _fd(m)),
                    "Equation: y \u2212 y\u2081 = m(x \u2212 x\u2081), so y \u2212 %s = %s(x \u2212 %s), which gives %s" % (_pf(A[1]), _pf(m), _pf(A[0]), _line_eq(m, c))]
        theta = math.degrees(math.atan(float(m)))
        theta = theta + 180 if theta < 0 else theta
        working.append("Angle of inclination: tan \u03b8 = %s, so \u03b8 = %s\u00b0" % (_fr(m), _g(theta, 2)))
        answer += [["Gradient", _fd(m)], ["Equation of line AB", _line_eq(m, c)], ["In the form ax + by + c = 0", _general(m, c)], ["Angle of inclination", "%s\u00b0" % _g(theta, 2)]]
        if m == 0:
            working.append("The line is horizontal. A parallel line has gradient 0; a perpendicular line is vertical. Perpendicular bisector: x = %s" % _fr(M[0]))
            answer += [["Gradient of a perpendicular line", "Undefined (vertical)"], ["Perpendicular bisector", "x = " + _fr(M[0])]]
        else:
            pm = -1 / m
            pm_, pc = _line_through(M, pm)
            working += ["Parallel lines have the same gradient: %s. Perpendicular lines have gradient \u22121 \u00f7 m = %s." % (_fr(m), _fr(pm)),
                        "Perpendicular bisector: through the midpoint %s with gradient %s: y \u2212 %s = %s(x \u2212 %s), so %s" % (_ptx(M), _fr(pm), _pf(M[1]), _pf(pm), _pf(M[0]), _line_eq(pm_, pc))]
            answer += [["Gradient of a perpendicular line", _fr(pm)], ["Perpendicular bisector", _line_eq(pm_, pc)]]
    sections = [_CG_LEARN[k] for k in ("distance", "midpoint", "gradient", "line", "incl")]
    return _result(answer, working, sections, "A%s B%s: distance %s, midpoint %s" % (_ptx(A), _ptx(B), _d2text(d2), _ptx(M)))


def _cg_triangle(v):
    A, B, C = _point(v, 1), _point(v, 2), _point(v, 3)
    area2 = A[0] * (B[1] - C[1]) + B[0] * (C[1] - A[1]) + C[0] * (A[1] - B[1])
    area = abs(area2) / 2
    sides = {"AB": _d2(A, B), "BC": _d2(B, C), "CA": _d2(C, A)}
    working = ["A = %s, B = %s, C = %s" % (_ptx(A), _ptx(B), _ptx(C))]
    for k, d2 in sides.items():
        working.append("%s = \u221a(%s) = %s" % (k, _fr(d2), _d2text(d2)))
    if area == 0:
        working.append("Area = \u00bd|x\u2081(y\u2082 \u2212 y\u2083) + x\u2082(y\u2083 \u2212 y\u2081) + x\u2083(y\u2081 \u2212 y\u2082)| = 0, so the three points are on one straight line (they do not make a triangle).")
        return _result([["Result", "The points are collinear (on one straight line)"]], working, [_CG_LEARN["distance"]], "A, B and C are on one line")
    working.append("Area = \u00bd|x\u2081(y\u2082 \u2212 y\u2083) + x\u2082(y\u2083 \u2212 y\u2081) + x\u2083(y\u2081 \u2212 y\u2082)| = \u00bd|%s| = %s" % (_fr(area2), _fr(area)))
    values = sorted(sides.values())
    equal = sum(1 for i in range(3) for j in range(i + 1, 3) if values[i] == values[j])
    kind = "Equilateral (3 equal sides)" if equal == 3 else "Isosceles (2 equal sides)" if equal else "Scalene (no equal sides)"
    big, s1, s2 = values[2], values[0], values[1]
    angle = "right-angled" if big == s1 + s2 else "obtuse-angled" if big > s1 + s2 else "acute-angled"
    working.append("Compare the squares of the sides: the longest is %s and the other two add up to %s + %s = %s, so the triangle is %s." % (_fr(big), _fr(s1), _fr(s2), _fr(s1 + s2), angle))
    perim = sum(float(_dsqrt(d)) for d in sides.values())
    centroid = ((A[0] + B[0] + C[0]) / 3, (A[1] + B[1] + C[1]) / 3)
    working.append("Perimeter = AB + BC + CA \u2248 %s. Centroid = the average of the corners = %s." % (_g(perim, 4), _ptx(centroid)))
    answer = [["Side AB", _d2text(sides["AB"])], ["Side BC", _d2text(sides["BC"])], ["Side CA", _d2text(sides["CA"])],
              ["Perimeter", ("\u2248 " if abs(perim - round(perim)) > 1e-9 else "") + _g(perim, 4)], ["Area", _fd(area)], ["Type by sides", kind], ["Type by angles", angle.capitalize()], ["Centroid", _ptx(centroid)]]
    sections = [_CG_LEARN["distance"], {"heading": "Area of a triangle from coordinates", "text": "Use the corner coordinates directly.", "formula": "Area = \u00bd |x\u2081(y\u2082 \u2212 y\u2083) + x\u2082(y\u2083 \u2212 y\u2081) + x\u2083(y\u2081 \u2212 y\u2082)|"},
                {"heading": "Types of triangle", "text": "Compare the squares of the side lengths. If the longest squared equals the sum of the other two squared, it is right-angled (Pythagoras). If it is bigger, the triangle is obtuse; if smaller, it is acute."}]
    return _result(answer, working, sections, "Triangle ABC: area %s, %s, %s" % (_fr(area), kind.split(" ")[0].lower(), angle))


def _cg_line(v):
    P = (_val(v.get("px"), "x of the point"), _val(v.get("py"), "y of the point"))
    how = v.get("how")
    if how not in ("gradient", "parallel", "perpendicular"):
        raise CalcError("Choose how the gradient is given")
    g = _val(v.get("m"), "the gradient")
    if how == "gradient":
        m = g
        note = "The gradient is %s." % _fr(m)
    elif how == "parallel":
        m = g
        note = "A parallel line has the same gradient, m = %s." % _fr(m)
    else:
        if g == 0:
            line = "x = " + _fr(P[0])
            return _result([["Equation", line]], ["The given line is horizontal (gradient 0), so a perpendicular line is vertical.", "A vertical line through %s has the equation %s." % (_ptx(P), line)],
                           [_CG_LEARN["gradient"]], "Perpendicular to a horizontal line through %s: %s" % (_ptx(P), line))
        m = -1 / g
        note = "A perpendicular line has gradient \u22121 \u00f7 %s = %s." % (_pf(g), _fr(m))
    m, c = _line_through(P, m)
    working = [note, "Use y \u2212 y\u2081 = m(x \u2212 x\u2081) with the point %s: y \u2212 %s = %s(x \u2212 %s)" % (_ptx(P), _pf(P[1]), _pf(m), _pf(P[0])),
               "Make y the subject: y = %s" % _expr([(m, "x"), (c, "")]) if m != 0 else "The gradient is 0, so y = %s" % _fr(c)]
    answer = [["Equation", _line_eq(m, c)], ["In the form ax + by + c = 0", _general(m, c)], ["y-intercept", _pt(0, _fr(c))]]
    if m != 0:
        answer.append(["x-intercept", _pt(_fr(-c / m), 0)])
    return _result(answer, working, [_CG_LEARN["line"], _CG_LEARN["gradient"]], "Line through %s with gradient %s: %s" % (_ptx(P), _fr(m), _line_eq(m, c)))


def _bracket(var, h):
    if h == 0:
        return var + "\u00b2"
    return "(%s %s %s)\u00b2" % (var, MINUS if h > 0 else "+", _fr(abs(h)))


def _circle_poly(h, k, r2):
    return al.ptext(al._clean({(("x", 2),): Fraction(1), (("y", 2),): Fraction(1), (("x", 1),): -2 * h, (("y", 1),): -2 * k, (): h * h + k * k - r2}))


_CIRCLE_LEARN = [
    {"heading": "Equation of a circle", "text": "A circle is every point at the same distance r from the centre (h ; k).",
     "formula": "(x \u2212 h)\u00b2 + (y \u2212 k)\u00b2 = r\u00b2"},
    {"heading": "Completing the square", "text": "To find the centre and radius from x\u00b2 + y\u00b2 + Dx + Ey + F = 0, complete the square for x and for y.",
     "formula": "centre: (\u2212D \u00f7 2 ; \u2212E \u00f7 2)\nr\u00b2 = (D\u00b2 + E\u00b2) \u00f7 4 \u2212 F"},
    {"heading": "Tangent", "text": "A tangent touches the circle at one point and is perpendicular to the radius at that point. So its gradient is \u22121 divided by the gradient of the radius."},
]


def _cg_circle(v):
    h, k = _val(v.get("h"), "h", True), _val(v.get("k"), "k", True)
    r = _val(v.get("r"), "the radius")
    if r <= 0:
        raise CalcError("The radius must be above 0")
    r2 = r * r
    std = "%s + %s = %s" % (_bracket("x", h), _bracket("y", k), _fr(r2))
    working = ["Centre (h ; k) = %s and radius r = %s, so r\u00b2 = %s." % (_pt(_fr(h), _fr(k)), _fr(r), _fr(r2)),
               "Standard form: (x \u2212 h)\u00b2 + (y \u2212 k)\u00b2 = r\u00b2, so %s" % std,
               "Expand the brackets and collect like terms: %s = 0" % _circle_poly(h, k, r2)]
    answer = [["Standard form", std], ["Expanded form", _circle_poly(h, k, r2) + " = 0"], ["Centre", _pt(_fr(h), _fr(k))], ["Radius", _fr(r)],
              ["Circumference", "\u2248 " + _g(2 * math.pi * float(r), 4)], ["Area", "\u2248 " + _g(math.pi * float(r2), 4)]]
    px, py = v.get("px"), v.get("py")
    if px is not None and str(px).strip() != "" and py is not None and str(py).strip() != "":
        P = (_val(px, "x of the point"), _val(py, "y of the point"))
        d2 = _d2((h, k), P)
        working.append("Is %s on the circle? Distance\u00b2 from the centre = (%s \u2212 %s)\u00b2 + (%s \u2212 %s)\u00b2 = %s, and r\u00b2 = %s." % (_ptx(P), _fr(P[0]), _pf(h), _fr(P[1]), _pf(k), _fr(d2), _fr(r2)))
        if d2 < r2:
            answer.append(["The point %s" % _ptx(P), "Inside the circle"])
            working.append("%s < %s, so the point is inside the circle." % (_fr(d2), _fr(r2)))
        elif d2 > r2:
            answer.append(["The point %s" % _ptx(P), "Outside the circle"])
            working.append("%s > %s, so the point is outside the circle." % (_fr(d2), _fr(r2)))
        else:
            answer.append(["The point %s" % _ptx(P), "On the circle"])
            working.append("The distances are equal, so the point is on the circle.")
            if P[0] == h:
                tan = "y = " + _fr(P[1])
                working.append("The radius is vertical, so the tangent is horizontal: %s" % tan)
            elif P[1] == k:
                tan = "x = " + _fr(P[0])
                working.append("The radius is horizontal, so the tangent is vertical: %s" % tan)
            else:
                mr = (P[1] - k) / (P[0] - h)
                mt = -1 / mr
                m2, c2 = _line_through(P, mt)
                tan = _line_eq(m2, c2)
                working.append("Gradient of the radius = (%s \u2212 %s) \u00f7 (%s \u2212 %s) = %s. The tangent is perpendicular, so its gradient is \u22121 \u00f7 %s = %s." % (_fr(P[1]), _pf(k), _fr(P[0]), _pf(h), _fr(mr), _pf(mr), _fr(mt)))
                working.append("Tangent through %s: %s" % (_ptx(P), tan))
            answer.append(["Tangent at %s" % _ptx(P), tan])
    return _result(answer, working, _CIRCLE_LEARN, "Circle with centre %s and radius %s: %s" % (_pt(_fr(h), _fr(k)), _fr(r), std))


def _cg_circle_general(v):
    D, E, F = _val(v.get("D"), "D", True), _val(v.get("E"), "E", True), _val(v.get("F"), "F", True)
    r2 = (D * D + E * E) / 4 - F
    h, k = -D / 2, -E / 2
    eq = al.ptext(al._clean({(("x", 2),): Fraction(1), (("y", 2),): Fraction(1), (("x", 1),): D, (("y", 1),): E, (): F})) + " = 0"
    working = ["The equation: %s" % eq,
               "Complete the square for x: x\u00b2 %s %s x = (x %s %s)\u00b2 %s %s" % ("+" if D >= 0 else MINUS, _fr(abs(D)), "+" if D >= 0 else MINUS, _fr(abs(D / 2)), MINUS, _fr((D / 2) ** 2)),
               "Complete the square for y: y\u00b2 %s %s y = (y %s %s)\u00b2 %s %s" % ("+" if E >= 0 else MINUS, _fr(abs(E)), "+" if E >= 0 else MINUS, _fr(abs(E / 2)), MINUS, _fr((E / 2) ** 2)),
               "So (x %s %s)\u00b2 + (y %s %s)\u00b2 = %s + %s %s %s = %s" % ("+" if D >= 0 else MINUS, _fr(abs(D / 2)), "+" if E >= 0 else MINUS, _fr(abs(E / 2)), _fr((D / 2) ** 2), _fr((E / 2) ** 2), MINUS, _pf(F), _fr(r2))]
    if r2 <= 0:
        working.append("r\u00b2 = %s is not above 0, so this is %s." % (_fr(r2), "a single point" if r2 == 0 else "not a circle (there are no points)"))
        raise CalcError("This is not a circle: r\u00b2 = %s" % _fr(r2))
    working.append("Centre = (\u2212D \u00f7 2 ; \u2212E \u00f7 2) = %s and radius = \u221a%s = %s" % (_pt(_fr(h), _fr(k)), _fr(r2), _d2text(r2)))
    answer = [["Centre", _pt(_fr(h), _fr(k))], ["Radius", _d2text(r2)], ["Standard form", "%s + %s = %s" % (_bracket("x", h), _bracket("y", k), _fr(r2))]]
    return _result(answer, working, _CIRCLE_LEARN, "%s: centre %s, radius %s" % (eq, _pt(_fr(h), _fr(k)), _d2text(r2)))


# ===================================================================== GRAPH PLOTTING
_COLOURS = ["#2563eb", "#e5484d", "#2e9e4f"]
_SAMPLES = 600


def _bisect(g, a, b):
    """A zero of g between a and b (g changes sign there), or None."""
    ga, gb = g(a), g(b)
    if ga is None or gb is None:
        return None
    for _ in range(60):
        m = (a + b) / 2
        gm = g(m)
        if gm is None:
            return None
        if gm == 0:
            return m
        if ga * gm < 0:
            b = m
        else:
            a, ga = m, gm
    return (a + b) / 2


def _extremum(g, a, b, maximise):
    sign = -1.0 if maximise else 1.0
    gr = (math.sqrt(5) - 1) / 2
    c, d = b - gr * (b - a), a + gr * (b - a)
    for _ in range(80):
        gc, gd = g(c), g(d)
        if gc is None or gd is None:
            return None
        if sign * gc < sign * gd:
            b, d = d, c
            c = b - gr * (b - a)
        else:
            a, c = c, d
            d = a + gr * (b - a)
    x = (a + b) / 2
    y = g(x)
    return None if y is None else (x, y)


def _pole_near(g, a, b):
    """Narrow in on where |g| blows up between a and b."""
    for _ in range(50):
        m = (a + b) / 2
        ga, gb = g((a + m) / 2), g((m + b) / 2)
        if ga is None:
            b = m
        elif gb is None:
            a = m
        elif abs(ga) > abs(gb):
            b = m
        else:
            a = m
    return (a + b) / 2


def _auto_range(values):
    if len(values) < 2:
        return -10.0, 10.0
    n = len(values)
    lo, hi = values[int(0.02 * (n - 1))], values[int(0.98 * (n - 1))]
    if hi - lo < 1e-9:
        lo, hi = lo - 1, hi + 1
    pad = 0.1 * (hi - lo)
    lo, hi = lo - pad, hi + pad
    if lo > 0 and lo < hi - lo:
        lo = -0.05 * (hi - lo)
    if hi < 0 and -hi < hi - lo:
        hi = 0.05 * (hi - lo)
    return lo, hi


def _near(values, x, tol):
    return any(abs(x - t) <= tol for t in values)


def _edge(g, a, b):
    """The point nearest the boundary between where g is defined and where it is not."""
    da, db = g(a) is not None, g(b) is not None
    for _ in range(60):
        m = (a + b) / 2
        if (g(m) is not None) == da:
            a = m
        else:
            b = m
    return a if da else b


def _blows_up(g, x, step):
    """True when |g| keeps growing as x is approached from a side where g is defined (a real asymptote,
    not just the edge of the domain such as sqrt at 0)."""
    for direction in (-1.0, 1.0):
        v1, v2 = g(x + direction * 1e-4 * step), g(x + direction * 1e-8 * step)
        if v1 is not None and v2 is not None and abs(v2) > abs(v1) + 1 and abs(v2) > 5:
            return True
    return False


def _features(fn, xs, ys, span):
    step = xs[1] - xs[0]
    g = lambda x: ex.safe_value(fn, x)  # noqa: E731
    roots, turning, poles = [], [], []
    n = len(xs)
    tol = max(0.6 * step, 1e-6)

    def add_root(r):
        if not _near(roots, r, tol):
            roots.append(r)
    for i, y in enumerate(ys):
        if y is not None and abs(y) < 1e-9:
            add_root(xs[i])
    for i in range(n - 1):
        y1, y2 = ys[i], ys[i + 1]
        if y1 is None or y2 is None or y1 * y2 >= 0:
            continue
        r = _bisect(g, xs[i], xs[i + 1])
        if r is not None:
            fr = g(r)
            if fr is not None and abs(fr) <= 1e-6:
                add_root(r)
    prev_sign, prev_k, prev_d = 0, None, 0.0
    for k in range(n - 1):
        y1, y2 = ys[k], ys[k + 1]
        if y1 is None or y2 is None:
            prev_sign = 0
            continue
        d = y2 - y1
        eps = 1e-12 * (1 + abs(y1))
        sign = (d > eps) - (d < -eps)
        if sign == 0:
            continue
        if prev_sign and sign != prev_sign and abs(d) < 3 * span and abs(prev_d) < 3 * span:
            res = _extremum(g, xs[prev_k], xs[k + 1], prev_sign > 0)
            if res and abs(res[1]) < 1e7 and not _near([t[0] for t in turning], res[0], step):
                turning.append((res[0], res[1], "maximum" if prev_sign > 0 else "minimum"))
                if abs(res[1]) < 1e-8:
                    add_root(res[0])
        prev_sign, prev_k, prev_d = sign, k, d
    for i in range(n - 1):
        y1, y2 = ys[i], ys[i + 1]
        jump = y1 is not None and y2 is not None and abs(y2 - y1) > 3 * span and y1 * y2 < 0
        gap = (y1 is None) != (y2 is None)
        if jump or gap:
            x = _edge(g, xs[i], xs[i + 1]) if gap else _pole_near(g, xs[i], xs[i + 1])
            if _blows_up(g, x, step) and not _near(poles, x, 2 * step):
                poles.append(x)
    return sorted(roots), sorted(turning), sorted(poles)


def _intersections(fi, fj, xs, vi, vj):
    out = []
    g = lambda x: (lambda a, b: None if a is None or b is None else a - b)(ex.safe_value(fi, x), ex.safe_value(fj, x))  # noqa: E731
    for k in range(len(xs) - 1):
        d1 = None if vi[k] is None or vj[k] is None else vi[k] - vj[k]
        d2 = None if vi[k + 1] is None or vj[k + 1] is None else vi[k + 1] - vj[k + 1]
        if d1 is None or d2 is None:
            continue
        r = xs[k] if d1 == 0 else (_bisect(g, xs[k], xs[k + 1]) if d1 * d2 < 0 else None)
        if r is None:
            continue
        gv = g(r)
        y = ex.safe_value(fi, r)
        if gv is not None and abs(gv) < 1e-6 and y is not None and not _near([t[0] for t in out], r, 1e-6):
            out.append((r, y))
    return out


def _pts(items, places=4):
    return ", ".join("(%s ; %s)" % (_g(x, places), _g(y, places)) for x, y in items)


_GRAPH_LEARN = [
    {"heading": "How a graph is drawn", "text": "The calculator works out y for hundreds of x-values and joins the points. You can do the same by hand with a table of values."},
    {"heading": "Intercepts", "text": "The y-intercept is where the graph crosses the y-axis (x = 0). The x-intercepts are where it crosses the x-axis (y = 0). These are the solutions of f(x) = 0."},
    {"heading": "Turning points", "text": "A turning point is where the graph changes from going up to going down (a maximum) or the reverse (a minimum)."},
    {"heading": "Asymptotes", "text": "A vertical asymptote is a line the graph gets closer and closer to but never touches. It happens where the function is not defined, for example at x = 0 for y = 1/x."},
    {"heading": "Where two graphs meet", "text": "The x-coordinates where two graphs cross are the solutions of f(x) = g(x). The y-coordinate is then found by putting x into either function."},
]


def graph_calc(v):
    v = v if isinstance(v, dict) else {}
    angle = _angle(v)
    items = [(i + 1, str(v.get("f%d" % (i + 1), "") or "").strip()) for i in range(3)]
    items = [(i, t) for i, t in items if t]
    if not items:
        raise CalcError("Enter at least one function, for example x^2 - 4")
    fns = [(i, t, ex.compile_function(t, angle)) for i, t in items]

    def opt(key):
        t = v.get(key)
        return None if t is None or str(t).strip() == "" else ex.constant(t, angle)
    xmin = opt("xmin") if opt("xmin") is not None else -10.0
    xmax = opt("xmax") if opt("xmax") is not None else 10.0
    if not xmin < xmax:
        raise CalcError("The smallest x must be less than the largest x")
    if xmax - xmin > 1e6 or max(abs(xmin), abs(xmax)) > 1e6:
        raise CalcError("Use x-values between -1 000 000 and 1 000 000")
    xs = [xmin + (xmax - xmin) * k / (_SAMPLES - 1) for k in range(_SAMPLES)]
    vals = [[ex.safe_value(fn, x) for x in xs] for _, _, fn in fns]
    for series in vals:
        for k, y in enumerate(series):
            if y is not None and abs(y) > 1e9:
                series[k] = None
    ymin_in, ymax_in = opt("ymin"), opt("ymax")
    if ymin_in is not None and ymax_in is not None and ymin_in < ymax_in:
        ylo, yhi = ymin_in, ymax_in
    else:
        ylo, yhi = _auto_range(sorted(y for s in vals for y in s if y is not None))
    span = yhi - ylo
    series_out, answer, working = [], [], []
    answer.append(["Window", "x from %s to %s, y from %s to %s" % (_g(xmin, 4), _g(xmax, 4), _g(ylo, 4), _g(yhi, 4))])
    working.append("Each curve is drawn by working out y for %d x-values between %s and %s and joining the points." % (_SAMPLES, _g(xmin, 4), _g(xmax, 4)))
    for (i, text, fn), ys in zip(fns, vals):
        pts, prev = [], None
        for x, y in zip(xs, ys):
            if y is None:
                if pts and pts[-1] is not None:
                    pts.append(None)
                prev = None
                continue
            if prev is not None and abs(y - prev) > 3 * span and y * prev < 0 and pts and pts[-1] is not None:
                pts.append(None)
            pts.append([round(x, 6), round(y, 6)])
            prev = y
        while pts and pts[-1] is None:
            pts.pop()
        series_out.append({"label": "f%d: y = %s" % (i, text), "color": _COLOURS[i - 1], "points": pts})
        roots, turning, poles = _features(fn, xs, ys, span)
        y0 = ex.safe_value(fn, 0.0)
        tag = "f%d" % i
        working.append("%s: y = %s" % (tag, text))
        if y0 is not None:
            answer.append([tag + " y-intercept", "(0 ; %s)" % _g(y0, 4)])
            working.append("%s y-intercept: put x = 0, so y = %s." % (tag, _g(y0, 4)))
        else:
            answer.append([tag + " y-intercept", "None (not defined at x = 0)"])
        answer.append([tag + " x-intercepts", _pts([(r, 0) for r in roots[:12]]) if roots else "None in this window"])
        working.append("%s x-intercepts: the places where the curve crosses y = 0, found by narrowing in on each sign change." % tag)
        if turning:
            shown = turning[:6]
            answer.append([tag + " turning points", "; ".join("(%s ; %s) %s" % (_g(x, 4), _g(y, 4), kind) for x, y, kind in shown) + (" (and %d more)" % (len(turning) - 6) if len(turning) > 6 else "")])
            working.append("%s turning points: where the curve changes from rising to falling or the other way round." % tag)
        if poles:
            answer.append([tag + " vertical asymptotes", ", ".join("x \u2248 %s" % _g(x, 4) for x in poles[:6])])
            working.append("%s vertical asymptotes: the curve shoots off to very large values near these x-values, so it is cut there." % tag)
    for a in range(len(fns)):
        for b in range(a + 1, len(fns)):
            meet = _intersections(fns[a][2], fns[b][2], xs, vals[a], vals[b])
            answer.append(["f%d and f%d meet at" % (fns[a][0], fns[b][0]), _pts(meet[:10]) if meet else "Nowhere in this window"])
            working.append("f%d and f%d meet where f%d(x) = f%d(x): the points where the two curves cross." % (fns[a][0], fns[b][0], fns[a][0], fns[b][0]))
    if angle == "deg" and any(re.search(r"sin|cos|tan", t, re.I) for _, t in items):
        working.append("The x-axis is in degrees.")
    res = _result(answer, working, _GRAPH_LEARN, "Graph of " + "; ".join("y = " + t for _, t in items))
    res["plot"] = {"xmin": xmin, "xmax": xmax, "ymin": ylo, "ymax": yhi, "series": series_out}
    return res
