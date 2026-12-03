"""Safe evaluation of expressions such as 2x^2 - 3x + 1 or sin(x)/x for the Functions and Graph topics.

The text is split into tokens, checked, and turned into a small tree of Python functions. It is never passed to
eval(), so nothing a student types can run as code.
"""
import ast
import math
import re

from calc_engine import CalcError

MAX_LEN = 120
MAX_NODES = 150
_FUNCS = ("asin", "acos", "atan", "sin", "cos", "tan", "sqrt", "abs", "exp", "ln", "log")
_SUPS = str.maketrans("\u2070\u00b9\u00b2\u00b3\u2074\u2075\u2076\u2077\u2078\u2079", "0123456789")
_TOKEN = re.compile(r"\s*(?:(\d+\.\d+|\d+|\.\d+)|([A-Za-z]+)|(\*\*|[-+*/^()]))")


def _tokens(text, var, allow_var):
    t = "" if text is None else str(text)
    if not t.strip():
        raise CalcError("Enter an expression")
    if len(t) > MAX_LEN:
        raise CalcError("The expression is too long")
    t = (t.replace("\u2212", "-").replace("\u00d7", "*").replace("\u00b7", "*").replace("\u00f7", "/")
         .replace("\u03c0", "pi").replace("\u221a", "sqrt").replace(",", "."))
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
            toks.append(("N", mo.group(1)))
        elif mo.group(2) is not None:
            word, i = mo.group(2), 0
            while i < len(word):
                low = word[i:].lower()
                fn = next((f for f in _FUNCS if low.startswith(f)), None)
                if fn:
                    toks.append(("F", fn))
                    i += len(fn)
                elif low.startswith("pi"):
                    toks.append(("C", "pi"))
                    i += 2
                elif word[i] == "e" and word[i] != var:
                    toks.append(("C", "e"))
                    i += 1
                elif word[i] == var:
                    if not allow_var:
                        raise CalcError("This box needs a number, not the letter %s" % var)
                    toks.append(("V", var))
                    i += 1
                else:
                    raise CalcError("Use only the letter %s in the expression (found '%s')" % (var, word[i]))
        else:
            toks.append(("O", "^" if mo.group(3) == "**" else mo.group(3)))
    out = []
    for i, tk in enumerate(toks):
        if tk[0] == "F" and not (i + 1 < len(toks) and toks[i + 1] == ("O", "(")):
            raise CalcError("Write %s with brackets, for example %s(x)" % (tk[1], tk[1]))
        if out:
            a, b = out[-1], tk
            if a[0] == "N" and b[0] == "N":
                raise CalcError("Check the expression (two numbers next to each other)")
            if (a[0] in "NVC" or a == ("O", ")")) and (b[0] in "NVCF" or b == ("O", "(")):
                out.append(("O", "*"))
        out.append(tk)
    return out


def substituted(text, value_text, var="x"):
    """The expression with every x replaced by (value), for showing working."""
    toks = _tokens(text, var, True)
    parts = []
    for k, v in toks:
        if k == "V":
            parts.append("(%s)" % value_text)
        elif k == "O" and v == "*":
            parts.append(" \u00d7 ")
        elif k == "O" and v in "+-":
            parts.append(" %s " % ("\u2212" if v == "-" else "+"))
        else:
            parts.append(v)
    return "".join(parts).replace("( \u2212 ", "(-").replace(" \u2212  \u2212 ", " \u2212 -")


def _pow(a, b):
    if abs(b) > 1000:
        raise ValueError("power too large")
    r = a ** b
    if isinstance(r, complex):
        raise ValueError("not real")
    return r


def _funcs(angle):
    deg = angle == "deg"

    def to_rad(x):
        return math.radians(x) if deg else x

    def from_rad(x):
        return math.degrees(x) if deg else x
    return {
        "sin": lambda x: math.sin(to_rad(x)), "cos": lambda x: math.cos(to_rad(x)),
        "tan": lambda x: (math.tan(to_rad(x)) if abs(math.cos(to_rad(x))) > 1e-12 else float("nan")),
        "asin": lambda x: from_rad(math.asin(x)), "acos": lambda x: from_rad(math.acos(x)), "atan": lambda x: from_rad(math.atan(x)),
        "sqrt": math.sqrt, "abs": abs, "exp": math.exp, "ln": math.log, "log": math.log10,
    }


def _build(node, funcs, var):
    if isinstance(node, ast.Constant):
        v = node.value
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            raise CalcError("Check the expression")
        v = float(v)
        return lambda x: v
    if isinstance(node, ast.Name):
        if node.id == var:
            return lambda x: x
        if node.id == "pi":
            return lambda x: math.pi
        if node.id == "e":
            return lambda x: math.e
        raise CalcError("Check the expression")
    if isinstance(node, ast.BinOp):
        l, r = _build(node.left, funcs, var), _build(node.right, funcs, var)
        if isinstance(node.op, ast.Add):
            return lambda x: l(x) + r(x)
        if isinstance(node.op, ast.Sub):
            return lambda x: l(x) - r(x)
        if isinstance(node.op, ast.Mult):
            return lambda x: l(x) * r(x)
        if isinstance(node.op, ast.Div):
            return lambda x: l(x) / r(x)
        if isinstance(node.op, ast.Pow):
            return lambda x: _pow(l(x), r(x))
        raise CalcError("Check the expression")
    if isinstance(node, ast.UnaryOp):
        o = _build(node.operand, funcs, var)
        if isinstance(node.op, ast.USub):
            return lambda x: -o(x)
        if isinstance(node.op, ast.UAdd):
            return o
        raise CalcError("Check the expression")
    if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in funcs
            and len(node.args) == 1 and not node.keywords):
        f, a = funcs[node.func.id], _build(node.args[0], funcs, var)
        return lambda x: f(a(x))
    raise CalcError("Check the expression")


def compile_function(text, angle="rad", var="x", allow_var=True):
    """Returns f(x) -> float. Raises CalcError for text that is not a valid expression."""
    toks = _tokens(text, var, allow_var)
    src = "".join(("**" if v == "^" else v) for _, v in toks)
    try:
        tree = ast.parse(src, mode="eval")
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        raise CalcError("Check the expression (a bracket or sign is out of place)")
    if sum(1 for _ in ast.walk(tree)) > MAX_NODES:
        raise CalcError("The expression is too long")
    try:
        return _build(tree.body, _funcs(angle if angle in ("deg", "rad") else "rad"), var)
    except RecursionError:
        raise CalcError("The expression is too complicated")


def safe_value(fn, x):
    """f(x) as a float, or None when f is not defined there (division by zero, sqrt of a negative, ...)."""
    try:
        v = fn(x)
    except (ZeroDivisionError, ValueError, OverflowError, TypeError, RecursionError):
        return None
    if isinstance(v, complex) or v != v or v in (float("inf"), float("-inf")):
        return None
    return float(v)


def constant(text, angle="rad"):
    """A number typed as an expression, such as 2, -1.5, pi/2 or sqrt(2)."""
    v = safe_value(compile_function(text, angle, allow_var=False), 0.0)
    if v is None:
        raise CalcError("That is not a valid number")
    return v
