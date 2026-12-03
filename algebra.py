"""Algebra: expand, simplify, factorise, and simplify algebraic fractions.

Polynomials in one or more letters with rational (Fraction) coefficients. Nothing a student types is ever run
as code: the text is turned into tokens and read by a small parser written here.
"""
import math
import re
from fractions import Fraction
from functools import reduce

from calc_engine import CalcError
from explain import _result
from maths1 import _fr, _sup

MINUS = "\u2212"
MAX_TERMS, MAX_DEG, MAX_LEN, MAX_DIGITS = 400, 30, 150, 80


# ============================================================ polynomial arithmetic
# A polynomial is a dict {monomial: Fraction}; a monomial is a tuple of (letter, power) sorted by letter.
def _deg(m):
    return sum(e for _, e in m)


def _mmul(a, b):
    d = dict(a)
    for v, e in b:
        d[v] = d.get(v, 0) + e
    return tuple(sorted(d.items()))


def _clean(p):
    return {m: c for m, c in p.items() if c != 0}


def _check(p):
    if len(p) > MAX_TERMS:
        raise CalcError("The answer has too many terms")
    for m, c in p.items():
        if _deg(m) > MAX_DEG:
            raise CalcError("The powers are too large (use a total power of %d or less)" % MAX_DEG)
        if len(str(abs(c.numerator))) + len(str(c.denominator)) > MAX_DIGITS:
            raise CalcError("The numbers are too large")
    return p


def padd(p, q):
    r = dict(p)
    for m, c in q.items():
        r[m] = r.get(m, 0) + c
    return _check(_clean(r))


def pneg(p):
    return {m: -c for m, c in p.items()}


def pscale(p, k):
    return _clean({m: c * k for m, c in p.items()})


def pmul(p, q):
    if len(p) * len(q) > 20000:
        raise CalcError("The expression is too large")
    r = {}
    for m1, c1 in p.items():
        for m2, c2 in q.items():
            m = _mmul(m1, m2)
            r[m] = r.get(m, 0) + c1 * c2
    return _check(_clean(r))


def ppow(p, n):
    r = {(): Fraction(1)}
    for _ in range(n):
        r = pmul(r, p)
    return r


def pconst(c):
    return {(): Fraction(c)} if c != 0 else {}


def pvar(v):
    return {((v, 1),): Fraction(1)}


def peval(p, values):
    """Value of p when the letters are replaced by numbers (dict letter -> Fraction)."""
    total = Fraction(0)
    for m, c in p.items():
        t = c
        for v, e in m:
            t *= values[v] ** e
        total += t
    return total


def psubst(p, var, g):
    """Replace the letter `var` in p by the polynomial g."""
    out = {}
    for m, c in p.items():
        d = dict(m)
        e = d.pop(var, 0)
        term = pmul({tuple(sorted(d.items())): c}, ppow(g, e)) if e else {m: c}
        out = padd(out, term)
    return out


# ================================================================== text output
def _order_key(m):
    return (-_deg(m), tuple((v, -e) for v, e in m))


def _sorted_terms(p):
    return sorted(p.items(), key=lambda t: _order_key(t[0]))


def _mono_text(m):
    return "".join(v + (_sup(e) if e > 1 else "") for v, e in m)


def _coef_text(c, m):
    mag = abs(c)
    if not m:
        return _fr(mag)
    if mag == 1:
        return ""
    return "(%s)" % _fr(mag) if mag.denominator != 1 else _fr(mag)


def ptext(p):
    terms = _sorted_terms(p)
    if not terms:
        return "0"
    out = ""
    for i, (m, c) in enumerate(terms):
        body = _coef_text(c, m) + _mono_text(m)
        out = ("-" if c < 0 else "") + body if i == 0 else out + " %s %s" % (MINUS if c < 0 else "+", body)
    return out


def _wrap(p):
    if len(p) > 1:
        return "(%s)" % ptext(p)
    t = ptext(p)
    return "(%s)" % t if t.startswith("-") else t


def _term_text(m, c):
    t = _coef_text(c, m) + _mono_text(m)
    return "(-%s)" % t if c < 0 else t


# =========================================================================== parser
_SUPS = str.maketrans("\u2070\u00b9\u00b2\u00b3\u2074\u2075\u2076\u2077\u2078\u2079", "0123456789")
_TOKEN = re.compile(r"\s*(?:(\d+\.\d+|\d+|\.\d+)|([A-Za-z]+)|(\*\*|[-+*/^()]))")
_FUNC = re.compile(r"^(sin|cos|tan|asin|acos|atan|log|ln|sqrt|exp|abs)$", re.I)


def _tokenise(text):
    t = "" if text is None else str(text)
    if not t.strip():
        raise CalcError("Enter an expression")
    if len(t) > MAX_LEN:
        raise CalcError("The expression is too long")
    t = (t.replace("\u2212", "-").replace("\u00d7", "*").replace("\u00b7", "*").replace("\u00f7", "/")
         .replace("\u2013", "-").replace(",", "."))
    t = re.sub("[\u2070\u00b9\u00b2\u00b3\u2074-\u2079]+", lambda m: "^" + m.group(0).translate(_SUPS), t)
    toks, pos = [], 0
    while pos < len(t):
        mo = _TOKEN.match(t, pos)
        if not mo or mo.end() == pos:
            if t[pos:].strip() == "":
                break
            raise CalcError("Check the expression: '%s' is not allowed" % t[pos:].strip()[:1])
        pos = mo.end()
        if mo.group(1) is not None:
            toks.append(("n", Fraction(mo.group(1))))
        elif mo.group(2) is not None:
            word = mo.group(2)
            if _FUNC.match(word):
                raise CalcError("Functions such as sin, log and sqrt are not used in algebra. Use the Functions topic.")
            toks.extend(("v", ch) for ch in word)
        else:
            toks.append(("o", "^" if mo.group(3) == "**" else mo.group(3)))
    if len({tk[1] for tk in toks if tk[0] == "v"}) > 4:
        raise CalcError("Use at most 4 different letters")
    return toks


def _join_terms(parts):
    """[(coefficient, monomial), ...] -> '2x - 3 + x' without collecting like terms."""
    out = ""
    for i, (c, m) in enumerate(parts):
        body = _coef_text(c, m) + _mono_text(m)
        out = ("-" if c < 0 else "") + body if i == 0 else out + " %s %s" % (MINUS if c < 0 else "+", body)
    return out


def _distribute(a, b, res):
    pa, pb = _sorted_terms(a), _sorted_terms(b)
    dist = " + ".join("%s \u00d7 %s" % (_term_text(m1, c1), _term_text(m2, c2)) for m1, c1 in pa for m2, c2 in pb)
    raw_text = _join_terms([(c1 * c2, _mmul(m1, m2)) for m1, c1 in pa for m2, c2 in pb])
    chain = ["%s%s" % (_wrap(a), _wrap(b)), dist, raw_text, ptext(res)]
    out = []
    for c in chain:
        if not out or out[-1] != c:
            out.append(c)
    return "Multiply every term in the first by every term in the second:  " + "  =  ".join(out)


class _Parser:
    def __init__(self, toks):
        self.t, self.i, self.steps, self.depth = toks, 0, [], 0

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else None

    def parse(self):
        p = self.expr()
        if self.peek() is not None:
            raise CalcError("Check the expression (a bracket or sign is out of place)")
        return p

    def expr(self):
        left = self.term()
        while self.peek() in (("o", "+"), ("o", "-")):
            op = self.t[self.i][1]
            self.i += 1
            right = self.term()
            left = padd(left, right if op == "+" else pneg(right))
        return left

    def term(self):
        left = self.unary()
        while True:
            tk = self.peek()
            if tk is None:
                break
            if tk[0] == "o" and tk[1] in "*/":
                self.i += 1
                right = self.unary()
                if tk[1] == "*":
                    left = self.mul(left, right)
                else:
                    if len(right) != 1 or () not in right:
                        raise CalcError("Division by an expression is not supported here. "
                                        "Use 'Simplify an algebraic fraction' instead.")
                    left = pscale(left, 1 / right[()])
            elif tk[0] in ("n", "v") or tk == ("o", "("):
                if tk[0] == "n" and self.t[self.i - 1][0] == "n":
                    raise CalcError("Check the expression (two numbers next to each other)")
                left = self.mul(left, self.power())
            else:
                break
        return left

    def unary(self):
        tk = self.peek()
        if tk == ("o", "-"):
            self.i += 1
            return pneg(self.unary())
        if tk == ("o", "+"):
            self.i += 1
            return self.unary()
        return self.power()

    def power(self):
        base = self.atom()
        if self.peek() == ("o", "^"):
            self.i += 1
            return self.pow(base, self.exponent())
        return base

    def exponent(self):
        tk = self.peek()
        paren = tk == ("o", "(")
        if paren:
            self.i += 1
            tk = self.peek()
        if tk is None or tk[0] != "n" or tk[1].denominator != 1 or not 0 <= tk[1] <= MAX_DEG:
            raise CalcError("Powers must be whole numbers from 0 to %d" % MAX_DEG)
        self.i += 1
        if paren:
            if self.peek() != ("o", ")"):
                raise CalcError("Powers must be whole numbers from 0 to %d" % MAX_DEG)
            self.i += 1
        return int(tk[1])

    def atom(self):
        tk = self.peek()
        if tk is None:
            raise CalcError("The expression is not finished")
        if tk[0] == "n":
            self.i += 1
            return pconst(tk[1])
        if tk[0] == "v":
            self.i += 1
            return pvar(tk[1])
        if tk == ("o", "("):
            self.i += 1
            self.depth += 1
            if self.depth > 25:
                raise CalcError("Too many brackets inside brackets")
            p = self.expr()
            if self.peek() != ("o", ")"):
                raise CalcError("A bracket is not closed")
            self.i += 1
            self.depth -= 1
            return p
        raise CalcError("Check the expression near '%s'" % tk[1])

    def mul(self, a, b):
        res = pmul(a, b)
        if (len(a) > 1 or len(b) > 1) and len(a) * len(b) <= 36 and len(self.steps) < 8:
            self.steps.append(_distribute(a, b, res))
        return res

    def pow(self, base, n):
        if n == 0:
            return pconst(1)
        if n == 1 or len(base) <= 1:
            return ppow(base, n)
        if n <= 4:
            self.steps.append("%s%s means multiply the bracket by itself %d times: %s" % (_wrap(base), _sup(n), n, _wrap(base) * n))
            cur = base
            for _ in range(n - 1):
                cur = self.mul(cur, base)
            return cur
        self.steps.append("%s%s is the bracket multiplied by itself %d times (worked out by repeated multiplication)." % (_wrap(base), _sup(n), n))
        return ppow(base, n)


def _txt(value):
    """Text typed in a box; a missing box counts as empty."""
    return "" if value is None else str(value).strip()


def parse_poly(text):
    """Text -> (polynomial, list of working lines)."""
    parser = _Parser(_tokenise(text))
    p = parser.parse()
    return p, parser.steps


def only_letter(p, letter="x"):
    for m in p:
        for v, _ in m:
            if v != letter:
                raise CalcError("Use only the letter %s here" % letter)
    return p


# ====================================================================== expand / simplify
def expand_calc(v):
    v = v if isinstance(v, dict) else {}
    typed = _txt(v.get("expression"))
    p, steps = parse_poly(typed)
    deg = max((_deg(m) for m in p), default=0)
    working = ["Expression: " + typed] + steps
    working.append("Collect like terms: terms with exactly the same letters and powers are added or subtracted.")
    working.append("Answer in standard form (highest power first): " + ptext(p))
    answer = [["Expression", typed], ["Expanded and simplified", ptext(p)], ["Number of terms", str(len(p))],
              ["Highest power", str(deg)]]
    sections = [
        {"heading": "Expanding brackets", "text": "Multiply every term inside the bracket by the term outside. When two brackets are multiplied, every term in the first is multiplied by every term in the second.",
         "formula": "a(b + c) = ab + ac\n(a + b)(c + d) = ac + ad + bc + bd"},
        {"heading": "Special products", "text": "These come up all the time. Learn them so you can spot them.",
         "formula": "(a + b)\u00b2 = a\u00b2 + 2ab + b\u00b2\n(a \u2212 b)\u00b2 = a\u00b2 \u2212 2ab + b\u00b2\n(a + b)(a \u2212 b) = a\u00b2 \u2212 b\u00b2"},
        {"heading": "Like terms", "text": "Only like terms can be added or subtracted: 3x\u00b2 + 2x\u00b2 = 5x\u00b2, but 3x\u00b2 + 2x stays as it is."},
        {"heading": "Signs", "text": "Be careful with minus signs. A minus in front of a bracket changes the sign of every term inside it.",
         "formula": "\u2212(x \u2212 3) = \u2212x + 3"},
    ]
    return _result(answer, working, sections, "%s = %s" % (typed, ptext(p)))


# ===================================================================== factorising
def _vars(p):
    return sorted({v for m in p for v, _ in m})


def _is_const(p):
    return len(p) == 1 and () in p


def _canon(p):
    return tuple(sorted(p.items()))


def _lead(p):
    return _sorted_terms(p)[0]


def _normalise(p):
    """Returns (sign, p') with the leading coefficient of p' positive."""
    if not p or _lead(p)[1] > 0:
        return 1, p
    return -1, pneg(p)


def _common_factor(p):
    terms = list(p.items())
    g = reduce(math.gcd, (c.numerator for _, c in terms))
    l = reduce(lambda a, b: a * b // math.gcd(a, b), (c.denominator for _, c in terms))
    content = Fraction(g, l)
    if _lead(p)[1] < 0:
        content = -content
    mono = {}
    for v in {v for m, _ in terms for v, _ in m}:
        e = min(dict(m).get(v, 0) for m, _ in terms)
        if e:
            mono[v] = e
    q = {}
    for m, c in terms:
        d = dict(m)
        for v, e in mono.items():
            d[v] -= e
            if d[v] == 0:
                del d[v]
        q[tuple(sorted(d.items()))] = c / content
    return content, tuple(sorted(mono.items())), q


def _iroot(m, n):
    if m < 0:
        return None
    lo, hi = 0, 1 << (m.bit_length() // n + 1)
    while lo < hi:
        mid = (lo + hi) // 2
        if mid ** n < m:
            lo = mid + 1
        else:
            hi = mid
    return lo if lo ** n == m else None


def _froot(c, n):
    a, b = _iroot(c.numerator, n), _iroot(c.denominator, n)
    return Fraction(a, b) if a is not None and b is not None else None


def _root_term(m, c, n):
    """n-th root of the term c*m as (monomial, coefficient), or None."""
    if c <= 0 or any(e % n for _, e in m):
        return None
    r = _froot(c, n)
    return None if r is None else (tuple((v, e // n) for v, e in m), r)


class _Fz:
    def __init__(self):
        self.steps, self.const, self.mono, self.facs, self.stuck = [], Fraction(1), {}, [], []

    def add(self, p):
        sign, p2 = _normalise(p)
        self.const *= sign
        if _is_const(p2):
            self.const *= p2[()]
        else:
            self.facs.append(p2)


def _prod_text(cf, q):
    t = ptext(cf)
    return "-(%s)" % ptext(q) if t == "-1" else "%s(%s)" % (t, ptext(q))


def _lin(num, den, var, k=1):
    """The bracket (den*var^k - num)."""
    return padd({((var, k),): Fraction(den)}, pconst(-num))


def _divisors(n):
    if n > 10 ** 12:
        return None
    out, d = set(), 1
    while d * d <= n:
        if n % d == 0:
            out.update((d, n // d))
        d += 1
    return sorted(out)


def _coeffs(q, v):
    return {dict(m).get(v, 0): c for m, c in q.items()}


def _s_diff_squares(q):
    if len(q) != 2:
        return None
    (m1, c1), (m2, c2) = _sorted_terms(q)
    if not c1 > 0 > c2:
        return None
    a, b = _root_term(m1, c1, 2), _root_term(m2, -c2, 2)
    if not a or not b:
        return None
    A, B = {a[0]: a[1]}, {b[0]: b[1]}
    return [padd(A, pneg(B)), padd(A, B)], [
        "Difference of two squares: a\u00b2 \u2212 b\u00b2 = (a \u2212 b)(a + b). Here %s = (%s)\u00b2 \u2212 (%s)\u00b2 = (%s \u2212 %s)(%s + %s)."
        % (ptext(q), ptext(A), ptext(B), ptext(A), ptext(B), ptext(A), ptext(B))]


def _s_cubes(q):
    if len(q) != 2:
        return None
    (m1, c1), (m2, c2) = _sorted_terms(q)
    if c1 <= 0:
        return None
    a, b = _root_term(m1, c1, 3), _root_term(m2, abs(c2), 3)
    if not a or not b:
        return None
    A, B = {a[0]: a[1]}, {b[0]: b[1]}
    AB = pmul(A, B)
    A2, B2 = pmul(A, A), pmul(B, B)
    if c2 > 0:
        fs = [padd(A, B), padd(padd(A2, pneg(AB)), B2)]
        rule = "Sum of two cubes: a\u00b3 + b\u00b3 = (a + b)(a\u00b2 \u2212 ab + b\u00b2)"
    else:
        fs = [padd(A, pneg(B)), padd(padd(A2, AB), B2)]
        rule = "Difference of two cubes: a\u00b3 \u2212 b\u00b3 = (a \u2212 b)(a\u00b2 + ab + b\u00b2)"
    return fs, ["%s. Here a = %s and b = %s, so %s = (%s)(%s)." % (rule, ptext(A), ptext(B), ptext(q), ptext(fs[0]), ptext(fs[1]))]


def _perfect_square(q):
    if len(q) != 3:
        return None
    terms = _sorted_terms(q)
    for i in range(3):
        for j in range(i + 1, 3):
            a, b = _root_term(terms[i][0], terms[i][1], 2), _root_term(terms[j][0], terms[j][1], 2)
            if not a or not b:
                continue
            k = 3 - i - j
            A, B = {a[0]: a[1]}, {b[0]: b[1]}
            mid = pscale(pmul(A, B), 2)
            rest = {terms[k][0]: terms[k][1]}
            for sg in (1, -1):
                if rest == pscale(mid, sg):
                    f = padd(A, pscale(B, sg))
                    return [f, f], ["Perfect square: a\u00b2 %s 2ab + b\u00b2 = (a %s b)\u00b2. Here a = %s and b = %s, so %s = (%s)\u00b2."
                                    % ("+" if sg == 1 else MINUS, "+" if sg == 1 else MINUS, ptext(A), ptext(B), ptext(q), ptext(f))]
    return None


def _split_group(a, b, c, m, n, v):
    """Text showing ax\u00b2 + bx + c split with numbers m and n (m + n = b, mn = ac) and grouped."""
    for mm, nn in ((m, n), (n, m)):
        g1 = math.gcd(a, mm)
        rem1 = (a // g1, mm // g1)
        g = math.gcd(nn, c)
        for sg in (1, -1):
            g2 = sg * g
            if g2 and (nn // g2, c // g2) == rem1:
                br = ptext(padd({((v, 1),): Fraction(rem1[0])}, pconst(rem1[1])))
                split = ptext(padd(padd({((v, 2),): Fraction(a)}, {((v, 1),): Fraction(mm)}), padd({((v, 1),): Fraction(nn)}, pconst(c))))
                first = ptext({((v, 1),): Fraction(g1)})
                second = ptext(pconst(abs(g2)))
                return ("Split the middle term using %d and %d: %s. Group in pairs: %s(%s) %s %s(%s) = (%s)(%s %s %s)."
                        % (mm, nn, split.replace(" + ", " + ").replace(" - ", " - "), first, br, "+" if g2 > 0 else MINUS, second, br, br,
                           first, "+" if g2 > 0 else MINUS, second))
    return None


def _s_quadratic(q):
    vs = _vars(q)
    if len(vs) != 1 or len(q) != 3:
        return None
    v = vs[0]
    co = _coeffs(q, v)
    exps = sorted(co, reverse=True)
    if len(exps) != 3 or exps[2] != 0 or exps[0] != 2 * exps[1]:
        return None
    k = exps[1]
    a, b, c = co[exps[0]], co[k], co[0]
    if a.denominator != 1 or b.denominator != 1 or c.denominator != 1:
        return None
    a, b, c = int(a), int(b), int(c)
    disc = b * b - 4 * a * c
    s = math.isqrt(disc) if disc >= 0 else None
    if s is None or s * s != disc:
        return None
    r1, r2 = Fraction(-b + s, 2 * a), Fraction(-b - s, 2 * a)
    fs = [_lin(r.numerator, r.denominator, v, k) for r in (r1, r2)]
    steps = []
    u = v if k == 1 else v + _sup(k)
    if k > 1:
        steps.append("Treat %s as one unit (let u = %s). Then the expression is a quadratic in u." % (u, u))
    if disc == 0:
        steps.append("Perfect square trinomial: the discriminant b\u00b2 \u2212 4ac = %d is 0, so %s = (%s)\u00b2." % (disc, ptext(q), ptext(fs[0])))
    elif a == 1:
        m, n = (b + s) // 2, (b - s) // 2
        steps.append("Find two numbers that multiply to c = %d and add to b = %d: they are %d and %d. So %s = (%s %s %s)(%s %s %s)."
                     % (c, b, m, n, ptext(q), u, "+" if m >= 0 else MINUS, abs(m), u, "+" if n >= 0 else MINUS, abs(n)))
    else:
        m, n = (b + s) // 2, (b - s) // 2
        steps.append("a \u00d7 c = %d \u00d7 %d = %d. Find two numbers that multiply to %d and add to b = %d: they are %d and %d." % (a, c, a * c, a * c, b, m, n))
        text = _split_group(a, b, c, m, n, v if k == 1 else v) if k == 1 else None
        if text:
            steps.append(text)
        steps.append("So %s = (%s)(%s)." % (ptext(q), ptext(fs[0]), ptext(fs[1])))
    return fs, steps


def _s_homogeneous(q):
    vs = _vars(q)
    if len(vs) != 2 or len(q) != 3 or any(_deg(m) != 2 for m in q):
        return None
    x, y = vs
    ca = q.get(((x, 2),))
    cb = q.get(((x, 1), (y, 1)))
    cc = q.get(((y, 2),))
    if ca is None or cb is None or cc is None or any(t.denominator != 1 for t in (ca, cb, cc)):
        return None
    a, b, c = int(ca), int(cb), int(cc)
    disc = b * b - 4 * a * c
    s = math.isqrt(disc) if disc >= 0 else None
    if s is None or s * s != disc:
        return None
    fs = []
    for r in (Fraction(-b + s, 2 * a), Fraction(-b - s, 2 * a)):
        fs.append(padd({((x, 1),): Fraction(r.denominator)}, {((y, 1),): Fraction(-r.numerator)}))
    return fs, ["Treat it like a quadratic in %s (with %s as the other letter): %s = (%s)(%s)." % (x, y, ptext(q), ptext(fs[0]), ptext(fs[1]))]


def _s_roots(q):
    vs = _vars(q)
    if len(vs) != 1:
        return None
    v = vs[0]
    co = _coeffs(q, v)
    deg = max(co)
    if deg < 3 or 0 not in co or any(c.denominator != 1 for c in co.values()):
        return None
    a0, an = abs(int(co[0])), abs(int(co[deg]))
    dp, dq = _divisors(a0), _divisors(an)
    if dp is None or dq is None or len(dp) * len(dq) > 4000:
        return None
    cands = sorted({Fraction(s * p, d) for p in dp for d in dq for s in (1, -1)}, key=lambda r: (abs(r), -r))
    tried = []
    for r in cands:
        val = peval(q, {v: r})
        if len(tried) < 8:
            tried.append("f(%s) = %s" % (_fr(r), _fr(val)))
        if val == 0:
            lin = _lin(r.numerator, r.denominator, v)
            quot = pscale(_divide_linear(q, v, r), Fraction(1, r.denominator))
            steps = ["Factor theorem: if f(r) = 0 then (%s \u2212 r) is a factor. Try the possible values of r (factors of %d over factors of %d): %s."
                     % (v, a0, an, ", ".join(tried)),
                     "So (%s) is a factor. Divide: %s \u00f7 (%s) = %s." % (ptext(lin), ptext(q), ptext(lin), ptext(quot))]
            return [lin, quot], steps
    return None


def _divide_linear(q, v, r):
    """Exact quotient of q by (v - r) (synthetic division)."""
    co = _coeffs(q, v)
    deg = max(co)
    out, carry = {}, Fraction(0)
    for e in range(deg, 0, -1):
        carry = co.get(e, Fraction(0)) + carry * r
        out[e - 1] = carry
    return _clean({((v, e),) if e else (): c for e, c in out.items()})


def _s_grouping(q):
    if len(q) != 4:
        return None
    terms = _sorted_terms(q)
    for (i, j), (k, l) in (((0, 1), (2, 3)), ((0, 2), (1, 3)), ((0, 3), (1, 2))):
        p1 = {terms[i][0]: terms[i][1], terms[j][0]: terms[j][1]}
        p2 = {terms[k][0]: terms[k][1], terms[l][0]: terms[l][1]}
        c1, m1, r1 = _common_factor(p1)
        c2, m2, r2 = _common_factor(p2)
        if r1 != r2 or _is_const(r1):
            continue
        g1, g2 = {m1: c1}, {m2: c2}
        f2 = padd(g1, g2)
        if pmul(r1, f2) != q:
            continue
        sg = "+" if _lead(g2)[1] > 0 else MINUS
        return [r1, f2], ["Group in pairs: (%s) + (%s) = %s(%s) %s %s(%s) = (%s)(%s)."
                          % (ptext(p1), ptext(p2), ptext(g1), ptext(r1), sg, ptext(g2 if sg == "+" else pneg(g2)), ptext(r1), ptext(r1), ptext(f2))]
    return None


def _factor_full(p, fz, depth):
    content, mono, q = _common_factor(p)
    if (content != 1 or mono) and len(p) > 1:
        cf = {mono: content}
        fz.steps.append("Take out the common factor %s: %s = %s." % (ptext(cf), ptext(p), _prod_text(cf, q)))
    fz.const *= content
    for v, e in mono:
        fz.mono[v] = fz.mono.get(v, 0) + e
    if _is_const(q):
        fz.const *= q[()]
        return
    if depth > 10:
        fz.add(q)
        return
    single = len(_vars(q)) == 1
    strategies = ([_s_diff_squares, _s_cubes, _s_quadratic, _s_roots, _s_grouping] if single
                  else [_s_diff_squares, _s_cubes, _perfect_square, _s_homogeneous, _s_grouping])
    for strat in strategies:
        res = strat(q)
        if res:
            facs, steps = res
            fz.steps += steps
            for f in facs:
                _factor_full(f, fz, depth + 1)
            return
    fz.add(q)
    fz.stuck.append(q)


def _fkey(f):
    """Conventional order for factors: lower power first, then smaller numbers, minus before plus."""
    cs = [c for _, c in _sorted_terms(f)]
    return (max(_deg(m) for m in f), len(f), [abs(c) for c in cs], [c > 0 for c in cs])


def factorise_poly(p):
    """-> dict with const, mono, facs [(poly, power)], steps, stuck. Verified by multiplying back."""
    if not p:
        raise CalcError("0 cannot be factorised")
    fz = _Fz()
    _factor_full(p, fz, 0)
    merged = {}
    for f in fz.facs:
        key = _canon(f)
        if key in merged:
            merged[key][1] += 1
        else:
            merged[key] = [f, 1]
    facs = sorted(merged.values(), key=lambda fm: _fkey(fm[0]))
    check = pconst(fz.const)
    for v, e in fz.mono.items():
        check = pmul(check, ppow(pvar(v), e))
    for f, k in facs:
        check = pmul(check, ppow(f, k))
    if check != p:
        raise CalcError("This expression could not be factorised reliably")
    return {"const": fz.const, "mono": dict(sorted(fz.mono.items())), "facs": facs, "steps": fz.steps, "stuck": fz.stuck}


def factored_text(res):
    const, mono, facs = res["const"], res["mono"], res["facs"]
    lead = "" if const == 1 else ("-" if const == -1 else (_fr(const) if const.denominator == 1 else "(%s)" % _fr(const)))
    monos = "".join(v + (_sup(e) if e > 1 else "") for v, e in mono.items())
    polys = ["(%s)%s" % (ptext(f), _sup(k) if k > 1 else "") for f, k in facs]
    if not lead and not monos and len(polys) == 1 and facs[0][1] == 1:
        return ptext(facs[0][0])
    return (lead + monos + "".join(polys)) or "1"


def factorise_calc(v):
    v = v if isinstance(v, dict) else {}
    typed = _txt(v.get("expression"))
    p, _ = parse_poly(typed)
    if not p:
        raise CalcError("0 cannot be factorised")
    res = factorise_poly(p)
    text = factored_text(res)
    working = ["Expression: %s (written in standard form: %s)" % (typed, ptext(p))] + res["steps"]
    if not res["steps"]:
        working.append("No common factor, and none of the factorising patterns apply.")
    for q in res["stuck"]:
        if max(_deg(m) for m in q) <= 1:
            continue
        if len(_vars(q)) == 1 and max(_deg(m) for m in q) <= 2:
            working.append("%s cannot be factorised further using rational numbers." % ptext(q))
        else:
            working.append("No further factors were found for %s with these methods (it may not factorise)." % ptext(q))
    working.append("Check by multiplying out: %s = %s \u2713" % (text, ptext(p)))
    working.append("Answer: " + text)
    answer = [["Expression", ptext(p)], ["Factorised", text]]
    if not (len(res["facs"]) == 1 and res["facs"][0][1] == 1 and not res["mono"] and res["const"] == 1):
        answer.append(["Number of factors", str(sum(k for _, k in res["facs"]) + sum(res["mono"].values()) + (1 if res["const"] != 1 else 0))])
    sections = [
        {"heading": "Factorising", "text": "Factorising is the opposite of expanding: write an expression as a product. Always look for a common factor first.",
         "formula": "6x\u00b2 \u2212 12x = 6x(x \u2212 2)"},
        {"heading": "Trinomials", "text": "For x\u00b2 + bx + c find two numbers that multiply to c and add to b. For ax\u00b2 + bx + c multiply a \u00d7 c first, then split the middle term and group.",
         "formula": "x\u00b2 \u2212 5x + 6 = (x \u2212 2)(x \u2212 3)"},
        {"heading": "Difference of squares and cubes", "text": "Two squares with a minus between them factorise easily. So do sums and differences of cubes.",
         "formula": "a\u00b2 \u2212 b\u00b2 = (a \u2212 b)(a + b)\na\u00b3 + b\u00b3 = (a + b)(a\u00b2 \u2212 ab + b\u00b2)\na\u00b3 \u2212 b\u00b3 = (a \u2212 b)(a\u00b2 + ab + b\u00b2)"},
        {"heading": "Grouping and the factor theorem", "text": "With four terms try grouping in pairs. For cubics and higher powers, test values: if f(r) = 0 then (x \u2212 r) is a factor."},
    ]
    return _result(answer, working, sections, "%s = %s" % (ptext(p), text))


# ======================================================================= algebraic fractions
def _frac_text(top, bottom):
    def wrap(t):
        return "(%s)" % t if " " in t else t
    return "%s/%s" % (wrap(top), wrap(bottom))


def fraction_calc(v):
    v = v if isinstance(v, dict) else {}
    tn, td = _txt(v.get("top")), _txt(v.get("bottom"))
    pn, _ = parse_poly(tn)
    pd, _ = parse_poly(td)
    if not pd:
        raise CalcError("The bottom of a fraction cannot be 0")
    if not pn:
        return _result([["Simplified", "0"]], ["The top is 0, so the whole fraction is 0."], [], "0")
    fn, fd = factorise_poly(pn), factorise_poly(pd)
    working = ["The fraction: %s" % _frac_text(ptext(pn), ptext(pd))]
    working.append("Factorise the top: %s" % factored_text(fn) + ("  [%s]" % " ".join(fn["steps"]) if fn["steps"] else ""))
    working.append("Factorise the bottom: %s" % factored_text(fd) + ("  [%s]" % " ".join(fd["steps"]) if fd["steps"] else ""))
    # cancel common factors
    top = {_canon(f): [f, k] for f, k in fn["facs"]}
    bot = {_canon(f): [f, k] for f, k in fd["facs"]}
    cancelled = []
    for key in list(top):
        if key in bot:
            c = min(top[key][1], bot[key][1])
            cancelled.append("(%s)" % ptext(top[key][0]) + (_sup(c) if c > 1 else ""))
            top[key][1] -= c
            bot[key][1] -= c
    tmono, bmono = dict(fn["mono"]), dict(fd["mono"])
    for var in list(tmono):
        if var in bmono:
            c = min(tmono[var], bmono[var])
            cancelled.append(var + (_sup(c) if c > 1 else ""))
            tmono[var] -= c
            bmono[var] -= c
    ratio = fn["const"] / fd["const"]
    num_res = {"const": Fraction(ratio.numerator), "mono": {k: e for k, e in sorted(tmono.items()) if e},
               "facs": [(f, k) for f, k in sorted(top.values(), key=lambda fm: _fkey(fm[0])) if k]}
    den_res = {"const": Fraction(ratio.denominator), "mono": {k: e for k, e in sorted(bmono.items()) if e},
               "facs": [(f, k) for f, k in sorted(bot.values(), key=lambda fm: _fkey(fm[0])) if k]}
    working.append("Cancel the common factors (anything on the top and the bottom): %s" % (", ".join(cancelled) if cancelled else "there are none, apart from numbers."))
    nt, dt = factored_text(num_res), factored_text(den_res)
    simplified = nt if dt == "1" else _frac_text(nt, dt)
    # restrictions come from the ORIGINAL bottom
    restr = []
    for var, e in fd["mono"].items():
        restr.append("%s \u2260 0" % var)
    for f, k in fd["facs"]:
        if len(_vars(f)) == 1 and max(_deg(m) for m in f) == 1:
            var = _vars(f)[0]
            c = _coeffs(f, var)
            restr.append("%s \u2260 %s" % (var, _fr(-c.get(0, Fraction(0)) / c[1])))
    other = any(not (len(_vars(f)) == 1 and max(_deg(m) for m in f) == 1) for f, _ in fd["facs"])
    working.append("Answer: %s" % simplified)
    if restr or other:
        working.append("The bottom of the original fraction cannot be 0, so %s%s." % (", ".join(restr) if restr else "the bottom's factors must not be 0",
                                                                                      " (and the other factors of the bottom must not be 0 either)" if restr and other else ""))
    answer = [["Simplified", simplified], ["Cancelled", ", ".join(cancelled) if cancelled else "nothing"]]
    if restr:
        answer.append(["Restrictions", ", ".join(restr)])
    sections = [
        {"heading": "Simplifying algebraic fractions", "text": "Factorise the top and the bottom completely, then cancel factors that appear on both. You can only cancel factors, never terms that are added.",
         "formula": "(x\u00b2 \u2212 4)/(x + 2) = (x \u2212 2)(x + 2)/(x + 2) = x \u2212 2"},
        {"heading": "Restrictions", "text": "The bottom of a fraction can never be zero, so some values of the letter are not allowed. Find them from the original bottom, before cancelling."},
        {"heading": "A common mistake", "text": "(x + 3) \u00f7 3 is not x + 1. The 3 is added to x, so it is not a factor of the whole top. You can only cancel when everything on the top is multiplied by it."},
    ]
    return _result(answer, working, sections, "%s = %s" % (_frac_text(ptext(pn), ptext(pd)), simplified))


def algebra_calc(v):
    v = v if isinstance(v, dict) else {}
    mode = v.get("mode")
    if mode == "expand":
        return expand_calc(v)
    if mode == "factorise":
        return factorise_calc(v)
    if mode == "fraction":
        return fraction_calc(v)
    raise CalcError("Invalid choice")
