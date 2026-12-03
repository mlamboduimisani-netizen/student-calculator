"""All calculator maths. Pure functions, no database, no Flask (easy to test)."""
import ast
import math
import operator
from decimal import Decimal, InvalidOperation, Overflow, ROUND_CEILING, ROUND_HALF_UP, localcontext

MAX_EXPR_LEN = 200
SYMBOLS = {"+": "+", "-": "−", "*": "×", "/": "÷"}


class CalcError(Exception):
    """A user-friendly calculation error (safe to show on screen)."""


def _finish(value):
    if not isinstance(value, float) or not math.isfinite(value):
        raise CalcError("Result is not a valid number")
    return round(value, 10) + 0.0  # + 0.0 turns -0.0 into 0.0


def _fmt(x):
    s = repr(float(x))
    return s[:-2] if s.endswith(".0") else s


# ---------------------------------------------------------------- BASIC
def _num(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        raise CalcError("Invalid numbers")
    if not math.isfinite(v):
        raise CalcError("Invalid numbers")
    return v


def basic_calculate(num1, op, num2):
    """Same behaviour as the original calculator (+ - * /)."""
    a = _num(num1)
    b = _num(num2)
    if op == "+":
        r = a + b
    elif op == "-":
        r = a - b
    elif op == "*":
        r = a * b
    elif op == "/":
        if b == 0:
            raise CalcError("Cannot divide by zero")
        r = a / b
    else:
        raise CalcError("Invalid operator")
    return _finish(r)


def basic_expression(num1, op, num2):
    return "%s %s %s" % (_fmt(num1), SYMBOLS.get(op, op), _fmt(num2))


# ----------------------------------------------------------- SCIENTIFIC
_CONSTANTS = {"pi": math.pi, "e": math.e}


def _safe_pow(a, b):
    if abs(b) > 10000:
        raise CalcError("Exponent is too large")
    r = a ** b
    if isinstance(r, complex):
        raise CalcError("Math error")
    return r


_BINOPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Mod: operator.mod,
    ast.Pow: _safe_pow,
}
_UNARY = {ast.UAdd: operator.pos, ast.USub: operator.neg}


def _fact(x):
    if x < 0 or x != math.floor(x) or x > 170:
        raise CalcError("Factorial needs a whole number from 0 to 170")
    return float(math.factorial(int(x)))


def _functions(angle):
    deg = angle == "deg"

    def to_rad(x):
        return math.radians(x) if deg else x

    def from_rad(x):
        return math.degrees(x) if deg else x

    def tan(x):
        r = to_rad(x)
        if abs(math.cos(r)) < 1e-12:
            raise CalcError("tan is undefined for this angle")
        return math.tan(r)

    return {
        "sin": lambda x: math.sin(to_rad(x)),
        "cos": lambda x: math.cos(to_rad(x)),
        "tan": tan,
        "asin": lambda x: from_rad(math.asin(x)),
        "acos": lambda x: from_rad(math.acos(x)),
        "atan": lambda x: from_rad(math.atan(x)),
        "log": math.log10,
        "ln": math.log,
        "sqrt": math.sqrt,
        "abs": abs,
        "exp": math.exp,
        "fact": _fact,
    }


def scientific_evaluate(expression, angle="deg"):
    if not isinstance(expression, str) or not expression.strip():
        raise CalcError("Enter an expression")
    expression = expression.strip()
    if len(expression) > MAX_EXPR_LEN:
        raise CalcError("Expression is too long")
    if angle not in ("deg", "rad"):
        raise CalcError("Invalid angle mode")

    cleaned = (expression.replace("×", "*").replace("÷", "/").replace("−", "-")
               .replace("^", "**").replace("π", "pi").replace("√", "sqrt"))
    try:
        tree = ast.parse(cleaned, mode="eval")
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        raise CalcError("Check your expression")

    funcs = _functions(angle)

    def ev(node):
        if isinstance(node, ast.Constant):
            v = node.value
            if isinstance(v, bool) or not isinstance(v, (int, float)):
                raise CalcError("Check your expression")
            return float(v)
        if isinstance(node, ast.Name):
            if node.id in _CONSTANTS:
                return _CONSTANTS[node.id]
            raise CalcError("Unknown name: " + node.id)
        if isinstance(node, ast.BinOp) and type(node.op) in _BINOPS:
            return _BINOPS[type(node.op)](ev(node.left), ev(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY:
            return _UNARY[type(node.op)](ev(node.operand))
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id in funcs and len(node.args) == 1 and not node.keywords):
            return funcs[node.func.id](ev(node.args[0]))
        raise CalcError("Check your expression")

    try:
        value = ev(tree.body)
    except CalcError:
        raise
    except ZeroDivisionError:
        raise CalcError("Cannot divide by zero")
    except (ValueError, ArithmeticError, RecursionError):
        raise CalcError("Math error")
    return _finish(float(value))


# ------------------------------------------------------------------ VAT
_CENT = Decimal("0.01")


def _money(x):
    return x.quantize(_CENT, rounding=ROUND_HALF_UP)


def validate_rate(rate):
    try:
        r = Decimal(str(rate))
    except (InvalidOperation, ValueError):
        raise CalcError("Invalid VAT rate")
    if not r.is_finite() or r < 0 or r > 100:
        raise CalcError("VAT rate must be between 0 and 100")
    return r


def vat_calculate(amount, rate, mode):
    r = validate_rate(rate)
    try:
        amt = Decimal(str(amount))
    except (InvalidOperation, ValueError):
        raise CalcError("Invalid amount")
    if not amt.is_finite() or amt < 0 or amt > Decimal("1000000000000"):
        raise CalcError("Amount must be between 0 and 1,000,000,000,000")
    try:
        if mode == "add":
            net = _money(amt)
            vat = _money(net * r / 100)
            total = net + vat
        elif mode == "remove":
            total = _money(amt)
            net = _money(total / (1 + r / 100))
            vat = total - net
        else:
            raise CalcError("Invalid VAT mode")
    except InvalidOperation:
        raise CalcError("Amount is out of range")
    rate_text = format(r.normalize(), "f")
    if mode == "add":
        expression = "%s + %s%% VAT" % (net, rate_text)
        result = float(total)
    else:
        expression = "%s less %s%% VAT" % (total, rate_text)
        result = float(net)
    return {
        "net": str(net), "vat": str(vat), "total": str(total),
        "rate": rate_text, "mode": mode,
        "expression": expression, "result": result,
    }


# ------------------------------------------------------ shared Decimal helpers
def _dec(value, label, lo, hi):
    try:
        d = Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise CalcError("Invalid " + label)
    if not d.is_finite() or d < Decimal(str(lo)) or d > Decimal(str(hi)):
        raise CalcError("%s must be between %s and %s" % (label, lo, hi))
    return d


def _plain(d):
    return format(d.normalize(), "f")


def _comma(d):
    return format(d, ",.2f")


# ------------------------------------------------------------- CURRENCY
def convert_currency(amount, code_from, code_to, rates):
    """rates = {"USD": Decimal(1), "ZAR": Decimal("18"), ...} (units per 1 USD)."""
    amt = _dec(amount, "Amount", 0, 10 ** 12)
    code_from = str(code_from or "").upper()
    code_to = str(code_to or "").upper()
    if code_from not in rates or code_to not in rates:
        raise CalcError("Unknown currency")
    rf, rt = rates[code_from], rates[code_to]
    if rf <= 0 or rt <= 0:
        raise CalcError("Invalid exchange rate")
    try:
        with localcontext() as ctx:
            ctx.prec = 60
            result = _money(amt / rf * rt)
            unit_rate = (rt / rf).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)
    except InvalidOperation:
        raise CalcError("Amount is out of range")
    return {
        "result": str(result), "rate": format(unit_rate, "f"),
        "from": code_from, "to": code_to,
        "expression": "%s %s \u2192 %s" % (_plain(amt), code_from, code_to),
        "value": float(result),
    }


def validate_fx_rate(rate):
    return _dec(rate, "Exchange rate", "0.00000001", 10 ** 9)


# ---------------------------------------------------------------- UNITS
_FACTORS = {
    "length": {"m": 1, "km": 1000, "cm": 0.01, "mm": 0.001, "mi": 1609.344,
               "yd": 0.9144, "ft": 0.3048, "in": 0.0254},
    "mass": {"kg": 1, "g": 0.001, "mg": 1e-6, "t": 1000, "lb": 0.45359237, "oz": 0.028349523125},
    "speed": {"m/s": 1, "km/h": 1 / 3.6, "mph": 0.44704, "knot": 1852 / 3600},
    "area": {"m\u00b2": 1, "cm\u00b2": 1e-4, "km\u00b2": 1e6, "ha": 1e4,
             "ft\u00b2": 0.09290304, "acre": 4046.8564224},
    "volume": {"L": 1, "mL": 0.001, "m\u00b3": 1000, "gal (US)": 3.785411784,
               "cup (US)": 0.2365882365, "fl oz (US)": 0.0295735295625},
    "time": {"s": 1, "min": 60, "h": 3600, "day": 86400, "week": 604800},
}
_TEMPS = ("\u00b0C", "\u00b0F", "K")


def units_catalog():
    cat = {k: list(v.keys()) for k, v in _FACTORS.items()}
    cat["temperature"] = list(_TEMPS)
    return cat


def _to_kelvin(v, u):
    if u == "\u00b0C":
        return v + 273.15
    if u == "\u00b0F":
        return (v - 32) * 5 / 9 + 273.15
    return v


def _from_kelvin(k, u):
    if u == "\u00b0C":
        return k - 273.15
    if u == "\u00b0F":
        return (k - 273.15) * 9 / 5 + 32
    return k


def unit_convert(category, amount, unit_from, unit_to):
    v = _num(amount)
    if abs(v) > 1e15:
        raise CalcError("Value is too large")
    if category == "temperature":
        if unit_from not in _TEMPS or unit_to not in _TEMPS:
            raise CalcError("Unknown unit")
        k = _to_kelvin(v, unit_from)
        if k < -1e-9:
            raise CalcError("That is below absolute zero")
        r = _from_kelvin(k, unit_to)
    else:
        table = _FACTORS.get(category)
        if table is None or unit_from not in table or unit_to not in table:
            raise CalcError("Unknown unit")
        r = v * table[unit_from] / table[unit_to]
    r = float("%.10g" % r) + 0.0
    return {"result": r, "expression": "%s %s \u2192 %s" % (_fmt(v), unit_from, unit_to)}


# -------------------------------------------------------------- FINANCE
_MAX_MONEY = Decimal(10 ** 15)


def _rows(*pairs):
    return [[a, b] for a, b in pairs]


def finance_calculate(kind, v):
    v = v if isinstance(v, dict) else {}
    with localcontext() as ctx:
        ctx.prec = 60
        try:
            return _finance(kind, v)
        except InvalidOperation:
            raise CalcError("Numbers are out of range")


def _finance(kind, v):
    if kind == "simple":
        p = _dec(v.get("principal"), "Amount", 0, 10 ** 12)
        r = _dec(v.get("rate"), "Interest rate", 0, 100)
        y = _dec(v.get("years"), "Years", 0, 100)
        interest = _money(p * r / 100 * y)
        total = _money(p) + interest
        return {"rows": _rows(("Interest earned", _comma(interest)), ("Total amount", _comma(total))),
                "expression": "Simple interest %s @ %s%% for %s yrs" % (_comma(p), _plain(r), _plain(y)),
                "result": float(total),
                "details": {"interest": str(interest), "total": str(total)}}

    if kind == "compound":
        p = _dec(v.get("principal"), "Amount", 0, 10 ** 12)
        r = _dec(v.get("rate"), "Interest rate", 0, 100)
        y = _dec(v.get("years"), "Years", 0, 100)
        n = _dec(v.get("freq"), "Compounding", 1, 365)
        if n not in (1, 2, 4, 12, 52, 365):
            raise CalcError("Invalid compounding")
        factor = (1 + r / 100 / n) ** (n * y)
        total = _money(p * factor)
        if total > _MAX_MONEY:
            raise CalcError("Result is too large")
        interest = total - _money(p)
        return {"rows": _rows(("Interest earned", _comma(interest)), ("Total amount", _comma(total))),
                "expression": "Compound %s @ %s%% for %s yrs (%sx/yr)" % (_comma(p), _plain(r), _plain(y), _plain(n)),
                "result": float(total),
                "details": {"interest": str(interest), "total": str(total)}}

    if kind == "loan":
        p = _dec(v.get("principal"), "Loan amount", "0.01", 10 ** 12)
        r = _dec(v.get("rate"), "Interest rate", 0, 100)
        n = _dec(v.get("months"), "Months", 1, 600)
        if n != n.to_integral_value():
            raise CalcError("Months must be a whole number")
        if r == 0:
            pay = _money(p / n)
        else:
            mr = r / 1200
            pay = _money(p * mr / (1 - (1 + mr) ** (-int(n))))
        paid = pay * n
        interest = paid - _money(p)
        return {"rows": _rows(("Monthly payment", _comma(pay)), ("Total paid", _comma(paid)),
                              ("Total interest", _comma(interest))),
                "expression": "Loan %s @ %s%% / %s months" % (_comma(p), _plain(r), _plain(n)),
                "result": float(pay),
                "details": {"monthly": str(pay), "total_paid": str(paid), "interest": str(interest)}}

    if kind == "discount":
        price = _dec(v.get("price"), "Price", 0, 10 ** 12)
        pct = _dec(v.get("percent"), "Discount", 0, 100)
        saving = _money(price * pct / 100)
        final = _money(price) - saving
        return {"rows": _rows(("You save", _comma(saving)), ("Final price", _comma(final))),
                "expression": "%s less %s%% discount" % (_comma(price), _plain(pct)),
                "result": float(final),
                "details": {"saving": str(saving), "final": str(final)}}

    if kind == "profit":
        cost = _dec(v.get("cost"), "Cost price", "0.01", 10 ** 12)
        sell = _dec(v.get("selling"), "Selling price", "0.01", 10 ** 12)
        profit = _money(sell) - _money(cost)
        markup = (profit / _money(cost) * 100).quantize(_CENT, rounding=ROUND_HALF_UP)
        margin = (profit / _money(sell) * 100).quantize(_CENT, rounding=ROUND_HALF_UP)
        label = "Profit" if profit >= 0 else "Loss"
        return {"rows": _rows((label, _comma(abs(profit))), ("Markup on cost (%)", str(markup)),
                              ("Margin on selling price (%)", str(margin))),
                "expression": "Cost %s, sold for %s" % (_comma(cost), _comma(sell)),
                "result": float(profit),
                "details": {"profit": str(profit), "markup": str(markup), "margin": str(margin)}}

    raise CalcError("Unknown finance calculation")


# ----------------------------------------------------------- ACCOUNTING (Phase 3)
_BIG = 10 ** 12
_PCT = Decimal("0.01")


def _opt(value, label):
    """Optional money field: blank means 0."""
    if value is None or (isinstance(value, str) and not value.strip()):
        return Decimal(0)
    return _dec(value, label, 0, _BIG)


def _pct(numerator, denominator):
    return (numerator / denominator * 100).quantize(_PCT, rounding=ROUND_HALF_UP)


def _guarded(fn, v):
    v = v if isinstance(v, dict) else {}
    with localcontext() as ctx:
        ctx.prec = 60
        try:
            return fn(v)
        except (InvalidOperation, Overflow):
            raise CalcError("Numbers are out of range")


def discount_calculate(v):
    return _guarded(_discount, v)


def _discount(v):
    mode = v.get("mode")
    if mode == "percent":
        price = _money(_dec(v.get("price"), "Original price", 0, _BIG))
        pct = _dec(v.get("percent"), "Discount (%)", 0, 100)
        saving = _money(price * pct / 100)
        return {"mode": mode, "price": price, "percent": pct, "saving": saving, "final": price - saving}
    if mode == "find-percent":
        price = _money(_dec(v.get("price"), "Original price", "0.01", _BIG))
        final = _money(_dec(v.get("final"), "Sale price", 0, _BIG))
        if final > price:
            raise CalcError("The sale price cannot be higher than the original price")
        saving = price - final
        return {"mode": mode, "price": price, "percent": _pct(saving, price), "saving": saving, "final": final}
    raise CalcError("Invalid discount mode")


def markup_margin_calculate(v):
    return _guarded(_markup_margin, v)


def _markup_margin(v):
    mode = v.get("mode")
    entered = None
    if mode == "cost-markup":
        cost = _money(_dec(v.get("cost"), "Cost price", "0.01", _BIG))
        entered = _dec(v.get("markup"), "Mark-up (%)", 0, 10000)
        selling = _money(cost * (1 + entered / 100))
    elif mode == "cost-selling":
        cost = _money(_dec(v.get("cost"), "Cost price", "0.01", _BIG))
        selling = _money(_dec(v.get("selling"), "Selling price", "0.01", _BIG))
    elif mode == "selling-margin":
        selling = _money(_dec(v.get("selling"), "Selling price", "0.01", _BIG))
        entered = _dec(v.get("margin"), "Gross profit margin (%)", 0, "99.99")
        cost = _money(selling * (1 - entered / 100))
        if cost <= 0:
            raise CalcError("The cost price works out to zero. Use a smaller margin or a larger selling price")
    else:
        raise CalcError("Invalid mark-up mode")
    profit = selling - cost
    return {"mode": mode, "cost": cost, "selling": selling, "profit": profit, "entered": entered,
            "markup": _pct(profit, cost), "margin": _pct(profit, selling)}


def profit_calculate(v):
    return _guarded(_profit, v)


def _profit(v):
    sales = _money(_dec(v.get("sales"), "Sales", "0.01", _BIG))
    returns = _money(_opt(v.get("returns"), "Sales returns"))
    cos = _money(_dec(v.get("cost_of_sales"), "Cost of sales", 0, _BIG))
    other = _money(_opt(v.get("other_income"), "Other income"))
    opex = _money(_opt(v.get("operating_expenses"), "Operating expenses"))
    fin = _money(_opt(v.get("finance_costs"), "Finance costs"))
    if returns > sales:
        raise CalcError("Sales returns cannot be more than sales")
    net_sales = sales - returns
    if net_sales <= 0:
        raise CalcError("Net sales must be above zero")
    gross = net_sales - cos
    total_income = gross + other
    total_expenses = opex + fin
    net = total_income - total_expenses
    return {"sales": sales, "returns": returns, "net_sales": net_sales, "cost_of_sales": cos,
            "gross": gross, "gross_pct": _pct(gross, net_sales),
            "markup_pct": _pct(gross, cos) if cos > 0 else None,
            "other_income": other, "total_income": total_income,
            "operating_expenses": opex, "finance_costs": fin, "total_expenses": total_expenses,
            "net": net, "net_pct": _pct(net, net_sales)}


def cost_of_sales_calculate(v):
    return _guarded(_cost_of_sales, v)


def _cost_of_sales(v):
    opening = _money(_dec(v.get("opening_stock"), "Opening stock", 0, _BIG))
    purchases = _money(_dec(v.get("purchases"), "Purchases", 0, _BIG))
    carriage = _money(_opt(v.get("carriage"), "Carriage on purchases"))
    returns = _money(_opt(v.get("returns"), "Purchases returns"))
    closing = _money(_dec(v.get("closing_stock"), "Closing stock", 0, _BIG))
    if returns > purchases:
        raise CalcError("Purchases returns cannot be more than purchases")
    net_purchases = purchases + carriage - returns
    available = opening + net_purchases
    if closing > available:
        raise CalcError("Closing stock cannot be more than the goods available for sale")
    return {"opening": opening, "purchases": purchases, "carriage": carriage, "returns": returns,
            "net_purchases": net_purchases, "available": available, "closing": closing,
            "cost_of_sales": available - closing}


# ------------------------------------------- ACCOUNTING II + FINANCE (Phase 4)
def _int(value, label, lo, hi):
    d = _dec(value, label, lo, hi)
    if d != d.to_integral_value():
        raise CalcError(label + " must be a whole number")
    return int(d)


def _signed(value, label):
    return _dec(value, label, -_BIG, _BIG)


_Q1 = Decimal("0.1")
_MAX_RESULT = Decimal(10 ** 15)


# ----------------------------------------------------------- depreciation
def depreciation_calculate(v):
    return _guarded(_depreciation, v)


def _depreciation(v):
    mode = v.get("mode")
    cost = _money(_dec(v.get("cost"), "Cost price", "0.01", _BIG))
    rows = []
    if mode == "straight-line":
        residual = _money(_opt(v.get("residual"), "Residual value"))
        years = _int(v.get("years"), "Useful life (years)", 1, 50)
        if residual >= cost:
            raise CalcError("Residual value must be less than the cost price")
        base = cost - residual
        per_year = _money(base / years)
        acc = Decimal(0)
        for y in range(1, years + 1):
            opening = cost - acc
            dep = per_year if y < years else base - acc
            acc += dep
            rows.append((y, opening, dep, acc, cost - acc))
        return {"mode": mode, "cost": cost, "residual": residual, "years": years, "base": base,
                "per_year": per_year, "adjusted": rows[-1][2] != per_year, "rate": None, "rows": rows}
    if mode == "reducing-balance":
        rate = _dec(v.get("rate"), "Depreciation rate (%)", "0.01", 100)
        years = _int(v.get("years"), "Years to show", 1, 50)
        carrying = cost
        acc = Decimal(0)
        for y in range(1, years + 1):
            dep = _money(carrying * rate / 100)
            acc += dep
            rows.append((y, carrying, dep, acc, carrying - dep))
            carrying -= dep
        return {"mode": mode, "cost": cost, "residual": None, "years": years, "base": None,
                "per_year": None, "adjusted": False, "rate": rate, "rows": rows}
    raise CalcError("Invalid depreciation mode")


# ----------------------------------------------------------------- ratios
def ratio_calculate(v):
    return _guarded(_ratio, v)


def _q2(d):
    return d.quantize(_PCT, rounding=ROUND_HALF_UP)


def _ratio(v):
    mode = v.get("mode")

    def money(key, label):
        return _money(_dec(v.get(key), label, 0, _BIG))

    def signed(key, label):
        return _money(_signed(v.get(key), label))

    def above_zero(key, label):
        d = money(key, label)
        if d <= 0:
            raise CalcError(label + " must be above zero")
        return d

    inputs, extra = {}, {}
    if mode == "current-ratio":
        ca, cl = money("current_assets", "Current assets"), above_zero("current_liabilities", "Current liabilities")
        inputs = {"current_assets": ca, "current_liabilities": cl}
        value, kind = _q2(ca / cl), "ratio"
    elif mode == "acid-test":
        ca, inv = money("current_assets", "Current assets"), money("inventory", "Inventory")
        cl = above_zero("current_liabilities", "Current liabilities")
        if inv > ca:
            raise CalcError("Inventory cannot be more than current assets")
        inputs = {"current_assets": ca, "inventory": inv, "current_liabilities": cl}
        extra = {"quick_assets": ca - inv}
        value, kind = _q2((ca - inv) / cl), "ratio"
    elif mode == "gross-profit-pct":
        gp, sales = signed("gross_profit", "Gross profit"), above_zero("sales", "Sales")
        inputs = {"gross_profit": gp, "sales": sales}
        value, kind = _pct(gp, sales), "percent"
    elif mode == "net-profit-pct":
        np_, sales = signed("net_profit", "Net profit"), above_zero("sales", "Sales")
        inputs = {"net_profit": np_, "sales": sales}
        value, kind = _pct(np_, sales), "percent"
    elif mode == "operating-expense-pct":
        ex, sales = money("operating_expenses", "Operating expenses"), above_zero("sales", "Sales")
        inputs = {"operating_expenses": ex, "sales": sales}
        value, kind = _pct(ex, sales), "percent"
    elif mode == "stock-turnover":
        cos = money("cost_of_sales", "Cost of sales")
        o, c = money("opening_stock", "Opening stock"), money("closing_stock", "Closing stock")
        avg = (o + c) / 2
        if avg <= 0:
            raise CalcError("Average stock must be above zero")
        times = cos / avg
        inputs = {"cost_of_sales": cos, "opening_stock": o, "closing_stock": c}
        extra = {"average": _money(avg), "days": _q2(365 / times) if times > 0 else None}
        value, kind = _q2(times), "times"
    elif mode == "debtors-days":
        o, c = money("opening_debtors", "Opening debtors"), money("closing_debtors", "Closing debtors")
        sales = above_zero("credit_sales", "Credit sales")
        avg = (o + c) / 2
        inputs = {"opening_debtors": o, "closing_debtors": c, "credit_sales": sales}
        extra = {"average": _money(avg)}
        value, kind = (avg / sales * 365).quantize(_Q1, rounding=ROUND_HALF_UP), "days"
    elif mode == "creditors-days":
        o, c = money("opening_creditors", "Opening creditors"), money("closing_creditors", "Closing creditors")
        pur = above_zero("credit_purchases", "Credit purchases")
        avg = (o + c) / 2
        inputs = {"opening_creditors": o, "closing_creditors": c, "credit_purchases": pur}
        extra = {"average": _money(avg)}
        value, kind = (avg / pur * 365).quantize(_Q1, rounding=ROUND_HALF_UP), "days"
    elif mode == "debt-equity":
        li, eq = money("liabilities", "Total liabilities"), above_zero("equity", "Owner's equity")
        inputs = {"liabilities": li, "equity": eq}
        value, kind = _q2(li / eq), "ratio"
    elif mode == "return-on-equity":
        net = signed("net_profit", "Net profit")
        o, c = money("opening_equity", "Opening equity"), money("closing_equity", "Closing equity")
        avg = (o + c) / 2
        if avg <= 0:
            raise CalcError("Average equity must be above zero")
        inputs = {"net_profit": net, "opening_equity": o, "closing_equity": c}
        extra = {"average": _money(avg)}
        value, kind = _pct(net, avg), "percent"
    else:
        raise CalcError("Invalid ratio")
    return {"mode": mode, "inputs": inputs, "extra": extra, "value": value, "kind": kind}


# ------------------------------------------------------------- break-even
def breakeven_calculate(v):
    return _guarded(_breakeven, v)


def _breakeven(v):
    fixed = _money(_dec(v.get("fixed_costs"), "Fixed costs", 0, _BIG))
    price = _money(_dec(v.get("price"), "Selling price per unit", "0.01", _BIG))
    var = _money(_dec(v.get("variable_cost"), "Variable cost per unit", 0, _BIG))
    target = _money(_opt(v.get("target_profit"), "Target profit"))
    expected = _opt(v.get("expected_units"), "Expected sales (units)")
    contribution = price - var
    if contribution <= 0:
        raise CalcError("The selling price must be higher than the variable cost per unit")
    exact = fixed / contribution
    units = exact.to_integral_value(rounding=ROUND_CEILING)
    out = {"fixed": fixed, "price": price, "variable": var, "contribution": contribution,
           "cm_pct": _pct(contribution, price), "exact_units": exact, "units": units,
           "sales": _money(units * price), "target": target, "target_units": None,
           "expected": expected, "mos_units": None, "mos_pct": None}
    if target > 0:
        out["target_units"] = ((fixed + target) / contribution).to_integral_value(rounding=ROUND_CEILING)
    if expected > 0:
        out["mos_units"] = expected - units
        out["mos_pct"] = _pct(expected - units, expected)
    return out


# -------------------------------------------------------------- inventory
def inventory_calculate(v):
    return _guarded(_inventory, v)


def _inventory(v):
    raw = v.get("layers")
    if not isinstance(raw, list) or not raw:
        raise CalcError("Enter at least one batch of stock")
    if len(raw) > 20:
        raise CalcError("A maximum of 20 batches is allowed")
    layers = []
    for i, item in enumerate(raw, 1):
        if not isinstance(item, dict):
            raise CalcError("Batch %d is not valid" % i)
        units = _dec(item.get("units"), "Batch %d units" % i, "0.001", _BIG)
        cost = _dec(item.get("cost"), "Batch %d cost per unit" % i, "0.0001", _BIG)
        layers.append((units, cost, _money(units * cost)))
    sold = _dec(v.get("sold"), "Units sold", 0, _BIG)
    total_units = sum((l[0] for l in layers), Decimal(0))
    total_cost = sum((l[2] for l in layers), Decimal(0))
    if sold > total_units:
        raise CalcError("You cannot sell more units than were available")
    remaining, steps, fifo_cos = sold, [], Decimal(0)
    for idx, (units, cost, total) in enumerate(layers, 1):
        if remaining <= 0:
            break
        take = min(remaining, units)
        amount = total if take == units else _money(take * cost)
        steps.append((idx, take, cost, amount))
        fifo_cos += amount
        remaining -= take
    avg = _money(total_cost / total_units)
    wa_cos = _money(sold * avg)
    return {"layers": layers, "sold": sold, "total_units": total_units, "total_cost": total_cost,
            "fifo_steps": steps, "fifo_cos": fifo_cos, "fifo_closing": total_cost - fifo_cos,
            "avg": avg, "wa_cos": wa_cos, "wa_closing": total_cost - wa_cos}


# ---------------------------------------------------------- simple interest
def simple_interest_calculate(v):
    return _guarded(_simple, v)


def _simple(v):
    mode = v.get("mode")
    rate = years = principal = amount = None
    if mode == "amount":
        principal = _money(_dec(v.get("principal"), "Principal", "0.01", _BIG))
        rate = _dec(v.get("rate"), "Interest rate (%)", 0, 100)
        years = _dec(v.get("years"), "Time (years)", 0, 100)
        amount = principal + _money(principal * rate / 100 * years)
    elif mode == "principal":
        amount = _money(_dec(v.get("amount"), "Final amount", "0.01", _BIG))
        rate = _dec(v.get("rate"), "Interest rate (%)", 0, 100)
        years = _dec(v.get("years"), "Time (years)", 0, 100)
        principal = _money(amount / (1 + rate / 100 * years))
    elif mode == "rate":
        principal = _money(_dec(v.get("principal"), "Principal", "0.01", _BIG))
        amount = _money(_dec(v.get("amount"), "Final amount", "0.01", _BIG))
        years = _dec(v.get("years"), "Time (years)", "0.0001", 100)
        if amount < principal:
            raise CalcError("The final amount cannot be less than the principal")
        rate = ((amount / principal - 1) / years * 100).quantize(_PCT, rounding=ROUND_HALF_UP)
    elif mode == "time":
        principal = _money(_dec(v.get("principal"), "Principal", "0.01", _BIG))
        amount = _money(_dec(v.get("amount"), "Final amount", "0.01", _BIG))
        rate = _dec(v.get("rate"), "Interest rate (%)", "0.01", 100)
        if amount < principal:
            raise CalcError("The final amount cannot be less than the principal")
        years = ((amount / principal - 1) / (rate / 100)).quantize(_PCT, rounding=ROUND_HALF_UP)
    else:
        raise CalcError("Invalid simple interest mode")
    return {"mode": mode, "principal": principal, "amount": amount, "rate": rate, "years": years,
            "interest": amount - principal}


# ------------------------------------------------------- compound interest
def compound_interest_calculate(v):
    return _guarded(_compound, v)


def _too_big(d):
    if d > _MAX_RESULT:
        raise CalcError("Result is too large")
    return d


def _compound(v):
    mode = v.get("mode")
    m = _int(v.get("freq"), "Compounding", 1, 365)
    if m not in (1, 2, 4, 12, 52, 365):
        raise CalcError("Invalid compounding")
    rate = years = principal = amount = factor = None
    extras = {}
    if mode == "amount":
        principal = _money(_dec(v.get("principal"), "Principal", "0.01", _BIG))
        rate = _dec(v.get("rate"), "Interest rate (%)", 0, 100)
        years = _dec(v.get("years"), "Time (years)", 0, 100)
        factor = (1 + rate / 100 / m) ** (m * years)
        amount = _money(_too_big(principal * factor))
    elif mode == "principal":
        amount = _money(_dec(v.get("amount"), "Final amount", "0.01", _BIG))
        rate = _dec(v.get("rate"), "Interest rate (%)", 0, 100)
        years = _dec(v.get("years"), "Time (years)", 0, 100)
        factor = (1 + rate / 100 / m) ** (m * years)
        principal = _money(amount / factor)
    elif mode == "rate":
        principal = _money(_dec(v.get("principal"), "Principal", "0.01", _BIG))
        amount = _money(_dec(v.get("amount"), "Final amount", "0.01", _BIG))
        years = _dec(v.get("years"), "Time (years)", "0.0001", 100)
        if amount < principal:
            raise CalcError("The final amount cannot be less than the principal")
        growth = amount / principal
        root = growth ** (1 / (m * years))
        extras = {"growth": growth, "root": root}
        rate = ((root - 1) * m * 100).quantize(_PCT, rounding=ROUND_HALF_UP)
    elif mode == "time":
        principal = _money(_dec(v.get("principal"), "Principal", "0.01", _BIG))
        amount = _money(_dec(v.get("amount"), "Final amount", "0.01", _BIG))
        rate = _dec(v.get("rate"), "Interest rate (%)", "0.01", 100)
        if amount < principal:
            raise CalcError("The final amount cannot be less than the principal")
        ln_growth = (amount / principal).ln()
        ln_base = (1 + rate / 100 / m).ln()
        extras = {"ln_growth": ln_growth, "ln_base": ln_base}
        years = (ln_growth / (m * ln_base)).quantize(_PCT, rounding=ROUND_HALF_UP)
    else:
        raise CalcError("Invalid compound interest mode")
    return {"mode": mode, "freq": m, "principal": principal, "amount": amount, "rate": rate, "years": years,
            "interest": amount - principal, "factor": factor, "periodic": (rate / 100 / m),
            "extras": extras}


# -------------------------------------------------------------------- loan
def loan_calculate(v):
    return _guarded(_loan, v)


def _loan(v):
    principal = _money(_dec(v.get("principal"), "Loan amount", "0.01", _BIG))
    rate = _dec(v.get("rate"), "Interest rate (%)", 0, 100)
    n = _int(v.get("months"), "Number of months", 1, 600)
    mr = rate / 1200
    pay = _money(principal / n) if rate == 0 else _money(principal * mr / (1 - (1 + mr) ** (-n)))
    rows, opening, total = [], principal, Decimal(0)
    for m in range(1, n + 1):
        interest = _money(opening * mr)
        due = opening + interest
        paid = due if m == n else min(pay, due)
        rows.append((m, opening, interest, paid, due - paid))
        total += paid
        opening = due - paid
    return {"principal": principal, "rate": rate, "months": n, "monthly_rate": mr, "payment": pay,
            "last_payment": rows[-1][3], "total_repaid": total, "total_interest": total - principal,
            "rows": rows}
