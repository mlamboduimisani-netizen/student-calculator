"""Turns a calculation into Answer / Working / Learn for students.
Only text is built here; the maths itself lives in calc_engine.py."""
import re
from decimal import Decimal

import calc_engine as ce

_fmt = ce._fmt


def _result(answer, working, sections, summary):
    return {"answer": answer, "working": working,
            "learn": {"title": "Learn", "sections": sections}, "summary": summary}


# ------------------------------------------------------------------ basic
_BASIC = {
    "+": ("addition", "Addition combines two amounts into one total.", "a + b = total"),
    "-": ("subtraction", "Subtraction finds the difference between two numbers.", "a \u2212 b = difference"),
    "*": ("multiplication", "Multiplication is repeated addition: a \u00d7 b means adding a to itself b times.",
          "a \u00d7 b = product"),
    "/": ("division", "Division shares an amount into equal parts, or asks how many times one number fits "
          "into another.", "a \u00f7 b = quotient"),
}


def basic(num1, op, num2, result):
    a, b = float(num1), float(num2)
    name, text, formula = _BASIC[op]
    calc = "%s %s %s" % (_fmt(a), ce.SYMBOLS[op], _fmt(b))
    working = ["Operation: " + name, "%s = %s" % (calc, _fmt(result))]
    if op == "/":
        working.append("Check: %s \u00d7 %s = %s" % (_fmt(result), _fmt(b), _fmt(round(result * b, 10) + 0.0)))
    if a != int(a) or b != int(b):
        working.append("Computers store decimals approximately, so answers are rounded to 10 decimal places.")
    sections = [{"heading": name.capitalize(), "text": text, "formula": formula}]
    if op == "/":
        sections.append({"heading": "Dividing by zero",
                         "text": "Nothing multiplied by zero gives a non-zero number, so dividing by zero has no "
                                 "answer. The calculator shows an error instead."})
    return _result([["Calculation", calc], ["Answer", _fmt(result)]], working, sections,
                   "%s = %s" % (calc, _fmt(result)))


# ------------------------------------------------------------- scientific
_NAMES = r"asin|acos|atan|sin|cos|tan|log|ln|sqrt|abs|exp|fact"
_CALL = re.compile(r"\b(%s)\(\s*(-?\d+(?:\.\d+)?|pi)\s*\)" % _NAMES)
_USED = re.compile(r"\b(%s)\b" % _NAMES)
_TRIG = {"sin", "cos", "tan", "asin", "acos", "atan"}

_FUNC = {
    "sin": ("sin (sine)", "In a right-angled triangle, sin of an angle is the opposite side divided by the "
            "hypotenuse.", "sin \u03b8 = opposite \u00f7 hypotenuse"),
    "cos": ("cos (cosine)", "cos of an angle is the adjacent side divided by the hypotenuse.",
            "cos \u03b8 = adjacent \u00f7 hypotenuse"),
    "tan": ("tan (tangent)", "tan of an angle is the opposite side divided by the adjacent side. It is also "
            "sin \u00f7 cos.", "tan \u03b8 = opposite \u00f7 adjacent"),
    "asin": ("sin\u207b\u00b9 (inverse sine)", "Inverse functions work backwards: they take a ratio and give "
             "the angle.", "if sin \u03b8 = 0.5 then \u03b8 = sin\u207b\u00b9(0.5) = 30\u00b0"),
    "acos": ("cos\u207b\u00b9 (inverse cosine)", "Gives the angle whose cosine is the number you enter.",
             "if cos \u03b8 = 0.5 then \u03b8 = 60\u00b0"),
    "atan": ("tan\u207b\u00b9 (inverse tangent)", "Gives the angle whose tangent is the number you enter.",
             "if tan \u03b8 = 1 then \u03b8 = 45\u00b0"),
    "log": ("log (base 10 logarithm)", "log asks: 10 to what power gives this number?",
            "log(1000) = 3 because 10\u00b3 = 1000"),
    "ln": ("ln (natural logarithm)", "ln is the logarithm to the base e (about 2.71828).",
           "ln(e) = 1 because e\u00b9 = e"),
    "sqrt": ("\u221a (square root)", "The square root of x is the number that gives x when multiplied by itself.",
             "\u221a16 = 4 because 4 \u00d7 4 = 16"),
    "abs": ("|x| (absolute value)", "The absolute value is the distance from zero, so it is never negative.",
            "|\u22123| = 3"),
    "exp": ("e\u02e3 (exponential)", "e\u02e3 means e (about 2.71828) raised to the power x.", "e\u2070 = 1"),
    "fact": ("n! (factorial)", "n! multiplies all whole numbers from n down to 1.",
             "5! = 5 \u00d7 4 \u00d7 3 \u00d7 2 \u00d7 1 = 120"),
}


def scientific(expression, angle, result):
    expr = expression.strip()
    deg = angle == "deg"
    used = []
    for m in _USED.finditer(expr):
        if m.group(1) not in used:
            used.append(m.group(1))
    working = ["Expression: " + expr]
    if any(u in _TRIG for u in used):
        working.append("Angle mode: " + ("degrees" if deg else "radians"))
    shown = 0
    for m in _CALL.finditer(expr):
        if shown >= 5:
            break
        try:
            value = ce.scientific_evaluate(m.group(0), angle)
        except ce.CalcError:
            continue
        working.append("%s = %s" % (m.group(0).replace(" ", ""), _fmt(value)))
        shown += 1
    working.append("Order of operations (BODMAS): Brackets, Orders (powers and roots), Division and "
                   "Multiplication, then Addition and Subtraction.")
    working.append("Result: " + _fmt(result))

    sections = []
    for u in used:
        heading, text, formula = _FUNC[u]
        sections.append({"heading": heading, "text": text, "formula": formula})
    if "^" in expr:
        sections.append({"heading": "Powers", "text": "x\u02b8 means x multiplied by itself y times.",
                         "formula": "2\u00b3 = 2 \u00d7 2 \u00d7 2 = 8"})
    if "pi" in expr or "\u03c0" in expr:
        sections.append({"heading": "\u03c0 (pi)", "text": "\u03c0 is the circumference of any circle divided by "
                         "its diameter, about 3.14159.", "formula": "C = \u03c0 \u00d7 d"})
    sections.append({"heading": "BODMAS", "text": "Work out brackets first, then powers and roots, then "
                     "division and multiplication from left to right, then addition and subtraction.",
                     "formula": "2 + 3 \u00d7 4 = 2 + 12 = 14"})
    return _result([["Expression", expr], ["Answer", _fmt(result)]], working, sections,
                   "%s = %s" % (expr, _fmt(result)))


# -------------------------------------------------------------------- VAT
def _money(symbol, text):
    return symbol + format(Decimal(text), ",.2f")


def vat(out, symbol=""):
    rate = out["rate"]
    net, vat_amt, total = out["net"], out["vat"], out["total"]
    n, v, t = _money(symbol, net), _money(symbol, vat_amt), _money(symbol, total)
    divisor = format((Decimal(1) + Decimal(rate) / 100).normalize(), "f")
    if out["mode"] == "add":
        working = [
            "VAT rate: %s%%" % rate,
            "VAT amount = exclusive amount \u00d7 rate \u00f7 100 = %s \u00d7 %s \u00f7 100 = %s" % (n, rate, v),
            "Inclusive amount = exclusive amount + VAT = %s + %s = %s" % (n, v, t),
            "Amounts are rounded to the nearest cent.",
        ]
    else:
        working = [
            "VAT rate: %s%%" % rate,
            "Divisor = 1 + rate \u00f7 100 = 1 + %s \u00f7 100 = %s" % (rate, divisor),
            "Exclusive amount = inclusive amount \u00f7 divisor = %s \u00f7 %s = %s" % (t, divisor, n),
            "VAT amount = inclusive amount \u2212 exclusive amount = %s \u2212 %s = %s" % (t, n, v),
            "Amounts are rounded to the nearest cent.",
        ]
    sections = [
        {"heading": "What is VAT?",
         "text": "Value-Added Tax is a percentage added to the price of goods and services. The rate is set "
                 "by the government and can change, so you can edit the rate in this calculator."},
        {"heading": "Add VAT (exclusive \u2192 inclusive)",
         "text": "Work out the VAT on the price without VAT, then add it.",
         "formula": "VAT = exclusive \u00d7 rate \u00f7 100\nInclusive = exclusive + VAT"},
        {"heading": "Remove VAT (inclusive \u2192 exclusive)",
         "text": "Divide the VAT-inclusive price by 1 plus the rate as a decimal.",
         "formula": "Exclusive = inclusive \u00f7 (1 + rate \u00f7 100)\nVAT = inclusive \u2212 exclusive"},
        {"heading": "Why divide instead of taking a percentage off?",
         "text": "The VAT was worked out on the smaller, exclusive price. Taking the rate off the inclusive price "
                 "would take off too much, so we divide instead."},
    ]
    answer = [["VAT rate", rate + "%"], ["VAT-exclusive amount", n], ["VAT amount", v],
              ["VAT-inclusive amount", t]]
    given = t if out["mode"] == "remove" else n
    return _result(answer, working, sections, "%s (VAT %s%%): excl. %s, VAT %s, incl. %s" % (given, rate, n, v, t))


# ------------------------------------------------------------------ units
_TO_K = {"\u00b0C": "K = \u00b0C + 273.15", "\u00b0F": "K = (\u00b0F \u2212 32) \u00d7 5/9 + 273.15",
         "K": "K stays the same"}
_FROM_K = {"\u00b0C": "\u00b0C = K \u2212 273.15", "\u00b0F": "\u00b0F = (K \u2212 273.15) \u00d7 9/5 + 32",
           "K": "K stays the same"}


def unit(category, amount, unit_from, unit_to, result):
    v = float(amount)
    answer = [["Value", "%s %s" % (_fmt(v), unit_from)], ["Converted", "%s %s" % (_fmt(result), unit_to)]]
    summary = "%s %s = %s %s" % (_fmt(v), unit_from, _fmt(result), unit_to)
    if unit_from == unit_to:
        return _result(answer, ["Both units are the same, so the value does not change."],
                       [{"heading": "Unit conversion", "text": "Choose two different units to see a conversion."}],
                       summary)
    sections = [{"heading": "Unit conversion",
                 "text": "To convert, change the value into a common base unit, then into the unit you want. "
                         "Going from a bigger unit to a smaller one gives a bigger number.",
                 "formula": "new value = old value \u00d7 (old unit \u00f7 new unit)"}]
    if category == "temperature":
        k = ce._to_kelvin(v, unit_from)
        working = [
            "Temperature scales do not convert with one simple factor, so we go through Kelvin (K).",
            "Step 1, to Kelvin: " + _TO_K[unit_from],
            "%s %s = %s K" % (_fmt(v), unit_from, _fmt(float("%.10g" % k))),
            "Step 2, from Kelvin: " + _FROM_K[unit_to],
            "%s K = %s %s" % (_fmt(float("%.10g" % k)), _fmt(result), unit_to),
        ]
        sections.append({"heading": "Temperature", "text": "0 \u00b0C is 273.15 K. A change of 1 \u00b0C equals a "
                         "change of 1 K, but a change of 1 \u00b0C equals 1.8 \u00b0F.",
                         "formula": "\u00b0F = \u00b0C \u00d7 9/5 + 32"})
    else:
        table = ce._FACTORS[category]
        base = [k for k, f in table.items() if f == 1][0]
        ff, ft = table[unit_from], table[unit_to]
        x = v * ff
        working = [
            "Every %s unit is compared with a base unit: %s." % (category, base),
            "1 %s = %s %s" % (unit_from, _fmt(ff), base),
            "1 %s = %s %s" % (unit_to, _fmt(ft), base),
            "Step 1, to %s: %s \u00d7 %s = %s" % (base, _fmt(v), _fmt(ff), _fmt(float("%.10g" % x))),
            "Step 2, to %s: %s \u00f7 %s = %s" % (unit_to, _fmt(float("%.10g" % x)), _fmt(ft), _fmt(result)),
        ]
    return _result(answer, working, sections, summary)


# --------------------------------------------------------------- currency
def _rate_text(d):
    return format(d.quantize(Decimal("0.00000001")).normalize(), "f")


def _date_text(snap):
    stamp = snap.get("provider_updated") or snap.get("fetched_at")
    return stamp.strftime("%Y-%m-%d") if stamp else "unknown date"


def currency(amount, code_from, code_to, rates, out, snap):
    amt = Decimal(str(amount))
    rf, rt = rates[code_from], rates[code_to]
    usd = amt / rf
    result = format(Decimal(out["result"]), ",.2f")
    unit_rate = format(Decimal(out["rate"]).normalize(), "f")
    amt_text = format(amt.normalize(), ",f")
    if snap.get("status") == "live":
        when = "Live rates, updated %s" % _date_text(snap)
    else:
        when = "Saved rates from %s (the live service could not be reached)" % _date_text(snap)
    answer = [["Amount", "%s %s" % (amt_text, code_from)], ["Converted", "%s %s" % (result, code_to)],
              ["Exchange rate", "1 %s = %s %s" % (code_from, unit_rate, code_to)],
              ["Rates", when], ["Source", snap.get("source", "")]]
    working = [
        "Rates are quoted against one base currency, the US dollar (USD).",
        "1 USD = %s %s" % (_rate_text(rf), code_from),
        "1 USD = %s %s" % (_rate_text(rt), code_to),
        "Step 1, to USD: %s \u00f7 %s = %s USD" % (amt_text, _rate_text(rf), _rate_text(usd)),
        "Step 2, to %s: %s \u00d7 %s = %s %s" % (code_to, _rate_text(usd), _rate_text(rt), result, code_to),
        "Exchange rate: 1 %s = %s %s" % (code_from, unit_rate, code_to),
        "The answer is rounded to 2 decimal places.",
    ]
    sections = [
        {"heading": "What is an exchange rate?",
         "text": "An exchange rate says how much of one currency you get for one unit of another.",
         "formula": "1 USD = %s %s" % (_rate_text(rt), code_to)},
        {"heading": "Converting between two currencies",
         "text": "Divide by the rate of the currency you have to get US dollars, then multiply by the rate of "
                 "the currency you want.",
         "formula": "result = amount \u00f7 rate(from) \u00d7 rate(to)"},
        {"heading": "Why do the rates change?",
         "text": "Rates move with trade, interest rates and the news. These values are updated about once a day, "
                 "so they are not tick-by-tick."},
        {"heading": "Why is my bank's rate different?",
         "text": "These are reference (mid-market) rates. Banks and exchange bureaus add a margin or a fee, so "
                 "treat the answer as a guide."},
    ]
    return _result(answer, working, sections, "%s %s = %s %s" % (amt_text, code_from, result, code_to))


# ------------------------------------------------------- accounting (Phase 3)
def _mm(symbol, d):
    """Money with a symbol; negatives show as -R20.00."""
    return ("-" if d < 0 else "") + symbol + format(abs(d), ",.2f")


def _pc(d):
    return format(d.normalize(), "f") + "%"


def discount(r, symbol=""):
    S = symbol
    price, saving, final, pct = r["price"], r["saving"], r["final"], r["percent"]
    if r["mode"] == "percent":
        working = [
            "Discount amount = original price \u00d7 discount %% \u00f7 100 = %s \u00d7 %s \u00f7 100 = %s"
            % (_mm(S, price), format(pct.normalize(), "f"), _mm(S, saving)),
            "Final price = original price \u2212 discount = %s \u2212 %s = %s"
            % (_mm(S, price), _mm(S, saving), _mm(S, final)),
            "Check: the final price is %s of the original price." % _pc(100 - pct),
            "Amounts are rounded to the nearest cent.",
        ]
    else:
        working = [
            "Discount amount = original price \u2212 sale price = %s \u2212 %s = %s"
            % (_mm(S, price), _mm(S, final), _mm(S, saving)),
            "Discount %% = discount \u00f7 original price \u00d7 100 = %s \u00f7 %s \u00d7 100 = %s"
            % (_mm(S, saving), _mm(S, price), _pc(pct)),
            "The percentage is rounded to 2 decimal places.",
        ]
    answer = [["Original price", _mm(S, price)], ["Discount", _pc(pct)],
              ["Discount amount (you save)", _mm(S, saving)], ["Final price", _mm(S, final)]]
    sections = [
        {"heading": "What is a discount?",
         "text": "A discount is an amount taken off a price. It is usually given as a percentage of the original price.",
         "formula": "Discount = original price \u00d7 discount % \u00f7 100\nFinal price = original price \u2212 discount"},
        {"heading": "Finding the discount percentage",
         "text": "Divide the amount saved by the original price and multiply by 100.",
         "formula": "Discount % = (original \u2212 sale price) \u00f7 original \u00d7 100"},
        {"heading": "Trade discount and cash discount",
         "text": "A trade discount is taken off the list price, for example for buying in bulk. A cash discount is "
                 "offered for paying quickly. In accounting they are recorded differently."},
        {"heading": "Discount and VAT",
         "text": "Work out the discount first. If VAT must be added, use the VAT calculator on the final price."},
    ]
    return _result(answer, working, sections, "%s less %s = %s" % (_mm(S, price), _pc(pct), _mm(S, final)))


def markup_margin(r, symbol=""):
    S = symbol
    cost, selling, profit = r["cost"], r["selling"], r["profit"]
    markup, margin, entered = r["markup"], r["margin"], r["entered"]
    if r["mode"] == "cost-markup":
        factor = format((1 + entered / 100).normalize(), "f")
        working = ["Selling price = cost \u00d7 (1 + mark-up %% \u00f7 100) = %s \u00d7 (1 + %s \u00f7 100) = %s \u00d7 %s = %s"
                   % (_mm(S, cost), format(entered.normalize(), "f"), _mm(S, cost), factor, _mm(S, selling))]
    elif r["mode"] == "selling-margin":
        factor = format((1 - entered / 100).normalize(), "f")
        working = ["Cost price = selling price \u00d7 (1 \u2212 margin %% \u00f7 100) = %s \u00d7 (1 \u2212 %s \u00f7 100) = %s \u00d7 %s = %s"
                   % (_mm(S, selling), format(entered.normalize(), "f"), _mm(S, selling), factor, _mm(S, cost))]
    else:
        working = []
    label = "Profit" if profit >= 0 else "Loss"
    working += [
        "%s = selling price \u2212 cost price = %s \u2212 %s = %s" % (label, _mm(S, selling), _mm(S, cost), _mm(S, profit)),
        "Mark-up %% = profit \u00f7 cost price \u00d7 100 = %s \u00f7 %s \u00d7 100 = %s" % (_mm(S, profit), _mm(S, cost), _pc(markup)),
        "Margin %% = profit \u00f7 selling price \u00d7 100 = %s \u00f7 %s \u00d7 100 = %s" % (_mm(S, profit), _mm(S, selling), _pc(margin)),
        "Amounts are rounded to the nearest cent and percentages to 2 decimal places.",
    ]
    if profit < 0:
        working.append("The selling price is below the cost price, so this is a loss.")
    answer = [["Cost price", _mm(S, cost)], ["Selling price", _mm(S, selling)],
              [label, _mm(S, abs(profit))], ["Mark-up on cost", _pc(markup)],
              ["Margin on selling price", _pc(margin)]]
    sections = [
        {"heading": "Mark-up",
         "text": "Mark-up is the profit shown as a percentage of the cost price.",
         "formula": "Mark-up % = profit \u00f7 cost price \u00d7 100\nSelling price = cost \u00d7 (1 + mark-up % \u00f7 100)"},
        {"heading": "Margin (gross profit percentage)",
         "text": "Margin is the profit shown as a percentage of the selling price.",
         "formula": "Margin % = profit \u00f7 selling price \u00d7 100\nCost price = selling price \u00d7 (1 \u2212 margin % \u00f7 100)"},
        {"heading": "Why mark-up and margin differ",
         "text": "They describe the same profit but use different bases: cost for mark-up and selling price for margin. "
                 "When there is a profit, the margin is always the smaller percentage."},
        {"heading": "Converting between them",
         "text": "If you know one percentage you can work out the other.",
         "formula": "Margin % = mark-up % \u00f7 (100 + mark-up %) \u00d7 100\nMark-up % = margin % \u00f7 (100 \u2212 margin %) \u00d7 100"},
    ]
    return _result(answer, working, sections, "Cost %s, selling %s: mark-up %s, margin %s"
                   % (_mm(S, cost), _mm(S, selling), _pc(markup), _pc(margin)))


def profit(r, symbol=""):
    S = symbol
    g, n = r["gross"], r["net"]
    glabel = "Gross profit" if g >= 0 else "Gross loss"
    nlabel = "Net profit" if n >= 0 else "Net loss"
    working = [
        "Net sales = sales \u2212 sales returns = %s \u2212 %s = %s" % (_mm(S, r["sales"]), _mm(S, r["returns"]), _mm(S, r["net_sales"])),
        "Gross profit = net sales \u2212 cost of sales = %s \u2212 %s = %s" % (_mm(S, r["net_sales"]), _mm(S, r["cost_of_sales"]), _mm(S, g)),
        "Gross profit %% on sales = gross profit \u00f7 net sales \u00d7 100 = %s \u00f7 %s \u00d7 100 = %s"
        % (_mm(S, g), _mm(S, r["net_sales"]), _pc(r["gross_pct"])),
    ]
    if r["markup_pct"] is not None:
        working.append("Mark-up %% on cost of sales = gross profit \u00f7 cost of sales \u00d7 100 = %s \u00f7 %s \u00d7 100 = %s"
                       % (_mm(S, g), _mm(S, r["cost_of_sales"]), _pc(r["markup_pct"])))
    working += [
        "Total income = gross profit + other income = %s + %s = %s" % (_mm(S, g), _mm(S, r["other_income"]), _mm(S, r["total_income"])),
        "Total expenses = operating expenses + finance costs = %s + %s = %s"
        % (_mm(S, r["operating_expenses"]), _mm(S, r["finance_costs"]), _mm(S, r["total_expenses"])),
        "Net profit = total income \u2212 total expenses = %s \u2212 %s = %s" % (_mm(S, r["total_income"]), _mm(S, r["total_expenses"]), _mm(S, n)),
        "Net profit %% = net profit \u00f7 net sales \u00d7 100 = %s \u00f7 %s \u00d7 100 = %s" % (_mm(S, n), _mm(S, r["net_sales"]), _pc(r["net_pct"])),
    ]
    if g < 0 or n < 0:
        working.append("A negative answer means a loss.")
    answer = [["Net sales", _mm(S, r["net_sales"])], ["Cost of sales", _mm(S, r["cost_of_sales"])],
              [glabel, _mm(S, abs(g))], ["Gross profit % on sales", _pc(r["gross_pct"])]]
    if r["markup_pct"] is not None:
        answer.append(["Mark-up % on cost of sales", _pc(r["markup_pct"])])
    answer += [["Total expenses", _mm(S, r["total_expenses"])], [nlabel, _mm(S, abs(n))],
               ["Net profit % of net sales", _pc(r["net_pct"])]]
    sections = [
        {"heading": "Gross profit",
         "text": "Gross profit is what is left from sales after paying for the goods that were sold.",
         "formula": "Gross profit = net sales \u2212 cost of sales"},
        {"heading": "Net profit",
         "text": "Net profit is what is left after the other income is added and all the expenses of running the "
                 "business are taken off. This is the profit before income tax.",
         "formula": "Net profit = gross profit + other income \u2212 operating expenses \u2212 finance costs"},
        {"heading": "Percentages",
         "text": "Gross profit % and net profit % are both shown as a percentage of net sales, so you can compare "
                 "businesses of different sizes.",
         "formula": "Gross profit % = gross profit \u00f7 net sales \u00d7 100\nNet profit % = net profit \u00f7 net sales \u00d7 100"},
        {"heading": "Sales returns",
         "text": "Goods that customers send back reduce sales, so they are taken off before the profit is worked out."},
    ]
    return _result(answer, working, sections, "Net sales %s: gross %s %s, net %s %s"
                   % (_mm(S, r["net_sales"]), glabel.split()[1], _mm(S, g), nlabel.split()[1], _mm(S, n)))


def cost_of_sales(r, symbol=""):
    S = symbol
    working = [
        "Net purchases = purchases + carriage on purchases \u2212 purchases returns = %s + %s \u2212 %s = %s"
        % (_mm(S, r["purchases"]), _mm(S, r["carriage"]), _mm(S, r["returns"]), _mm(S, r["net_purchases"])),
        "Goods available for sale = opening stock + net purchases = %s + %s = %s"
        % (_mm(S, r["opening"]), _mm(S, r["net_purchases"]), _mm(S, r["available"])),
        "Cost of sales = goods available for sale \u2212 closing stock = %s \u2212 %s = %s"
        % (_mm(S, r["available"]), _mm(S, r["closing"]), _mm(S, r["cost_of_sales"])),
    ]
    answer = [["Net purchases", _mm(S, r["net_purchases"])], ["Goods available for sale", _mm(S, r["available"])],
              ["Closing stock", _mm(S, r["closing"])], ["Cost of sales", _mm(S, r["cost_of_sales"])]]
    sections = [
        {"heading": "Cost of sales",
         "text": "Cost of sales is the cost of the goods that were actually sold during the period.",
         "formula": "Cost of sales = opening stock + net purchases \u2212 closing stock"},
        {"heading": "Net purchases",
         "text": "Purchases are increased by carriage on purchases (the cost of bringing the goods to the business) "
                 "and reduced by goods returned to suppliers.",
         "formula": "Net purchases = purchases + carriage on purchases \u2212 purchases returns"},
        {"heading": "Why subtract closing stock?",
         "text": "Opening stock plus net purchases is everything the business could have sold. Whatever is still on "
                 "the shelf at the end was not sold, so it is taken off."},
        {"heading": "Carriage on sales",
         "text": "Delivering goods to customers (carriage on sales) is a selling expense. It is not part of cost of sales."},
    ]
    return _result(answer, working, sections, "Cost of sales %s (opening %s, closing %s)"
                   % (_mm(S, r["cost_of_sales"]), _mm(S, r["opening"]), _mm(S, r["closing"])))


# ----------------------------------------- accounting II + finance (Phase 4)
def _n(d):
    """Plain number: 100.00 -> 100, 7.50 -> 7.5"""
    return format(d.normalize(), "f")


def _num(d):
    """Number with thousands separators and no trailing zeros."""
    return format(d.normalize(), ",f")


def _unit_cost(symbol, d):
    two = d.quantize(Decimal("0.01"))
    return symbol + format(two if two == d else d.normalize(), ",f")


def _ratio_text(d):
    return _n(d) + " : 1"


# ------------------------------------------------------------ depreciation
def depreciation(r, symbol=""):
    S = symbol
    rows = r["rows"]
    last = rows[-1]
    if r["mode"] == "straight-line":
        working = [
            "Depreciable amount = cost \u2212 residual value = %s \u2212 %s = %s"
            % (_mm(S, r["cost"]), _mm(S, r["residual"]), _mm(S, r["base"])),
            "Depreciation per year = depreciable amount \u00f7 useful life = %s \u00f7 %d = %s"
            % (_mm(S, r["base"]), r["years"], _mm(S, r["per_year"])),
        ]
        if r["adjusted"]:
            working.append("The last year is %s so that the rounded amounts add up exactly." % _mm(S, last[2]))
        answer = [["Cost price", _mm(S, r["cost"])], ["Residual value", _mm(S, r["residual"])],
                  ["Depreciable amount", _mm(S, r["base"])], ["Depreciation per year", _mm(S, r["per_year"])],
                  ["Accumulated depreciation", _mm(S, last[3])], ["Carrying amount at the end", _mm(S, last[4])]]
        summary = "Straight-line: %s a year over %d years" % (_mm(S, r["per_year"]), r["years"])
    else:
        working = ["Depreciation each year = carrying amount at the start of the year \u00d7 %s \u00f7 100" % _n(r["rate"])]
        answer = [["Cost price", _mm(S, r["cost"])], ["Rate on carrying amount", _n(r["rate"]) + "%"],
                  ["Depreciation in year 1", _mm(S, rows[0][2])],
                  ["Accumulated depreciation", _mm(S, last[3])], ["Carrying amount at the end", _mm(S, last[4])]]
        summary = "Reducing balance at %s%%: carrying amount %s after %d years" % (_n(r["rate"]), _mm(S, last[4]), r["years"])
    for y, opening, dep, acc, closing in rows:
        working.append("Year %d: depreciation %s, accumulated depreciation %s, carrying amount %s"
                       % (y, _mm(S, dep), _mm(S, acc), _mm(S, closing)))
    sections = [
        {"heading": "What is depreciation?",
         "text": "Depreciation spreads the cost of an asset, such as a vehicle or equipment, over the years it is used.",
         "formula": "Carrying amount = cost \u2212 accumulated depreciation"},
        {"heading": "Straight-line method",
         "text": "The same amount is written off every year. Residual value is what the asset is expected to be worth at the end.",
         "formula": "Depreciation per year = (cost \u2212 residual value) \u00f7 useful life"},
        {"heading": "Reducing balance method",
         "text": "A fixed percentage of the carrying amount is written off each year, so the amount is biggest in year 1 and gets smaller.",
         "formula": "Depreciation = carrying amount at the start of the year \u00d7 rate \u00f7 100"},
        {"heading": "Which method to choose?",
         "text": "Straight-line suits assets that wear out evenly. Reducing balance suits assets that lose most of their value early."},
    ]
    return _result(answer, working, sections, summary)


# ------------------------------------------------------------------ ratios
def ratio(r, symbol=""):
    S, i, val, m, ex = symbol, r["inputs"], r["value"], r["mode"], r["extra"]

    def M(key):
        return _mm(S, i[key])
    extra_rows = []
    if m == "current-ratio":
        name, shown = "Current ratio", _ratio_text(val)
        formula = "Current ratio = current assets : current liabilities"
        steps = ["%s \u00f7 %s = %s" % (M("current_assets"), M("current_liabilities"), shown)]
        meaning = "It shows whether the business can pay its short-term debts from its short-term assets."
        reading = "Above 1 : 1 means current assets cover current liabilities. Many textbooks use about 2 : 1 as a guide, but it depends on the business."
    elif m == "acid-test":
        name, shown = "Acid-test ratio", _ratio_text(val)
        formula = "Acid-test ratio = (current assets \u2212 inventory) : current liabilities"
        steps = ["Current assets without inventory = %s \u2212 %s = %s" % (M("current_assets"), M("inventory"), _mm(S, ex["quick_assets"])),
                 "%s \u00f7 %s = %s" % (_mm(S, ex["quick_assets"]), M("current_liabilities"), shown)]
        meaning = "A stricter test: inventory is left out because it can take time to turn into cash."
        reading = "About 1 : 1 or more is often seen as comfortable."
    elif m == "gross-profit-pct":
        name, shown = "Gross profit % on sales", _n(val) + "%"
        formula = "Gross profit % = gross profit \u00f7 sales \u00d7 100"
        steps = ["%s \u00f7 %s \u00d7 100 = %s" % (M("gross_profit"), M("sales"), shown)]
        meaning = "It shows how many cents of every rand of sales are left after paying for the goods sold."
        reading = "A higher percentage is better. Compare with earlier years or similar businesses."
    elif m == "net-profit-pct":
        name, shown = "Net profit % on sales", _n(val) + "%"
        formula = "Net profit % = net profit \u00f7 sales \u00d7 100"
        steps = ["%s \u00f7 %s \u00d7 100 = %s" % (M("net_profit"), M("sales"), shown)]
        meaning = "It shows how much of every rand of sales is left as profit after all expenses."
        reading = "A higher percentage is better. A negative answer means a loss."
    elif m == "operating-expense-pct":
        name, shown = "Operating expenses % on sales", _n(val) + "%"
        formula = "Operating expenses % = operating expenses \u00f7 sales \u00d7 100"
        steps = ["%s \u00f7 %s \u00d7 100 = %s" % (M("operating_expenses"), M("sales"), shown)]
        meaning = "It shows how much of every rand of sales is used up by the cost of running the business."
        reading = "A lower percentage is usually better, if sales are not hurt."
    elif m == "stock-turnover":
        name, shown = "Stock turnover rate", _n(val) + " times"
        formula = "Stock turnover = cost of sales \u00f7 average stock\nAverage stock = (opening stock + closing stock) \u00f7 2"
        steps = ["Average stock = (%s + %s) \u00f7 2 = %s" % (M("opening_stock"), M("closing_stock"), _mm(S, ex["average"])),
                 "%s \u00f7 %s = %s" % (M("cost_of_sales"), _mm(S, ex["average"]), shown)]
        if ex["days"] is not None:
            extra_rows.append(["Stock held for about", _n(ex["days"]) + " days"])
            steps.append("Days stock is held = 365 \u00f7 %s = %s days" % (_n(val), _n(ex["days"])))
        meaning = "It shows how many times the average stock was sold and replaced during the year."
        reading = "A higher number means stock sells faster. Too high may mean stock runs out."
    elif m == "debtors-days":
        name, shown = "Debtors' collection period", _n(val) + " days"
        formula = "Collection period = average debtors \u00f7 credit sales \u00d7 365"
        steps = ["Average debtors = (%s + %s) \u00f7 2 = %s" % (M("opening_debtors"), M("closing_debtors"), _mm(S, ex["average"])),
                 "%s \u00f7 %s \u00d7 365 = %s" % (_mm(S, ex["average"]), M("credit_sales"), shown)]
        meaning = "It shows how many days customers take, on average, to pay what they owe."
        reading = "Shorter is better for cash flow. Compare it with the number of days the business allows for payment."
    elif m == "creditors-days":
        name, shown = "Creditors' payment period", _n(val) + " days"
        formula = "Payment period = average creditors \u00f7 credit purchases \u00d7 365"
        steps = ["Average creditors = (%s + %s) \u00f7 2 = %s" % (M("opening_creditors"), M("closing_creditors"), _mm(S, ex["average"])),
                 "%s \u00f7 %s \u00d7 365 = %s" % (_mm(S, ex["average"]), M("credit_purchases"), shown)]
        meaning = "It shows how many days the business takes, on average, to pay its suppliers."
        reading = "Paying too slowly can harm supplier relationships. Paying too fast uses up cash."
    elif m == "debt-equity":
        name, shown = "Debt-equity ratio", _ratio_text(val)
        formula = "Debt-equity ratio = total liabilities : owner's equity"
        steps = ["%s \u00f7 %s = %s" % (M("liabilities"), M("equity"), shown)]
        meaning = "It compares what the business owes with what the owner has invested."
        reading = "A higher ratio means more borrowing and more risk. Some textbooks use only non-current liabilities."
    else:
        name, shown = "Return on average equity", _n(val) + "%"
        formula = "Return on equity = net profit \u00f7 average equity \u00d7 100\nAverage equity = (opening equity + closing equity) \u00f7 2"
        steps = ["Average equity = (%s + %s) \u00f7 2 = %s" % (M("opening_equity"), M("closing_equity"), _mm(S, ex["average"])),
                 "%s \u00f7 %s \u00d7 100 = %s" % (M("net_profit"), _mm(S, ex["average"]), shown)]
        meaning = "It shows the profit the owner earned for every rand invested in the business."
        reading = "A higher percentage is better. Compare it with what the owner could earn elsewhere, such as in a bank."
    working = [formula.replace("\n", ". ")] + steps + ["Rounded to 2 decimal places (days to 1 decimal place)."]
    answer = [[name, shown]] + extra_rows
    sections = [
        {"heading": name, "text": meaning, "formula": formula},
        {"heading": "How to read it", "text": reading},
        {"heading": "Why use ratios?",
         "text": "Ratios turn big money amounts into simple numbers, so you can compare years and businesses of different sizes."},
    ]
    return _result(answer, working, sections, "%s = %s" % (name, shown))


# ------------------------------------------------------------- break-even
def breakeven(r, symbol=""):
    S = symbol
    units = _num(r["units"])
    working = [
        "Contribution per unit = selling price \u2212 variable cost = %s \u2212 %s = %s"
        % (_mm(S, r["price"]), _mm(S, r["variable"]), _mm(S, r["contribution"])),
        "Break-even units = fixed costs \u00f7 contribution per unit = %s \u00f7 %s = %s"
        % (_mm(S, r["fixed"]), _mm(S, r["contribution"]), _num(r["exact_units"].quantize(Decimal("0.01")))),
        "Whole units cannot be part sold, so round up to %s units." % units,
        "Break-even sales = units \u00d7 selling price = %s \u00d7 %s = %s" % (units, _mm(S, r["price"]), _mm(S, r["sales"])),
        "Contribution margin %% = contribution \u00f7 selling price \u00d7 100 = %s \u00f7 %s \u00d7 100 = %s"
        % (_mm(S, r["contribution"]), _mm(S, r["price"]), _n(r["cm_pct"]) + "%"),
    ]
    answer = [["Contribution per unit", _mm(S, r["contribution"])], ["Break-even point (units)", units],
              ["Break-even sales", _mm(S, r["sales"])], ["Contribution margin", _n(r["cm_pct"]) + "%"]]
    if r["target_units"] is not None:
        tu = _num(r["target_units"])
        working.append("Units for a target profit of %s = (fixed costs + target profit) \u00f7 contribution = (%s + %s) \u00f7 %s = %s units"
                       % (_mm(S, r["target"]), _mm(S, r["fixed"]), _mm(S, r["target"]), _mm(S, r["contribution"]), tu))
        answer.append(["Units for the target profit", tu])
    if r["mos_units"] is not None:
        mu = _num(r["mos_units"])
        working.append("Margin of safety = expected sales \u2212 break-even units = %s \u2212 %s = %s units"
                       % (_num(r["expected"]), units, mu))
        working.append("Margin of safety %% = margin of safety \u00f7 expected sales \u00d7 100 = %s \u00f7 %s \u00d7 100 = %s"
                       % (mu, _num(r["expected"]), _n(r["mos_pct"]) + "%"))
        answer.append(["Margin of safety", "%s units (%s%%)" % (mu, _n(r["mos_pct"]))])
        if r["mos_units"] < 0:
            working.append("A negative margin of safety means the expected sales are below the break-even point, so there would be a loss.")
    sections = [
        {"heading": "Break-even point",
         "text": "The break-even point is the number of units where total income equals total costs, so there is no profit and no loss.",
         "formula": "Break-even units = fixed costs \u00f7 (selling price \u2212 variable cost per unit)"},
        {"heading": "Fixed and variable costs",
         "text": "Fixed costs, such as rent, stay the same however many units are made. Variable costs, such as materials, change with each unit."},
        {"heading": "Contribution",
         "text": "Each unit sold contributes its selling price minus its variable cost towards paying the fixed costs. After the fixed costs are covered, it becomes profit."},
        {"heading": "Margin of safety",
         "text": "It shows how far sales can fall before the business starts making a loss.",
         "formula": "Margin of safety = expected sales \u2212 break-even sales"},
    ]
    return _result(answer, working, sections, "Break-even: %s units, %s of sales" % (units, _mm(S, r["sales"])))


# --------------------------------------------------------------- inventory
def inventory(r, symbol=""):
    S = symbol
    working = ["The stock available came in these batches:"]
    for idx, (units, cost, total) in enumerate(r["layers"], 1):
        working.append("Batch %d: %s units \u00d7 %s = %s" % (idx, _num(units), _unit_cost(S, cost), _mm(S, total)))
    working.append("Total available: %s units costing %s. Units sold: %s."
                   % (_num(r["total_units"]), _mm(S, r["total_cost"]), _num(r["sold"])))
    working.append("FIFO (first in, first out): the oldest stock is sold first.")
    if not r["fifo_steps"]:
        working.append("No units were sold, so the cost of sales is nothing.")
    for idx, take, cost, amount in r["fifo_steps"]:
        working.append("Sell %s units from batch %d: %s \u00d7 %s = %s" % (_num(take), idx, _num(take), _unit_cost(S, cost), _mm(S, amount)))
    working += [
        "FIFO cost of sales = %s. FIFO closing inventory = %s \u2212 %s = %s"
        % (_mm(S, r["fifo_cos"]), _mm(S, r["total_cost"]), _mm(S, r["fifo_cos"]), _mm(S, r["fifo_closing"])),
        "Weighted average: all units share one average cost.",
        "Average cost per unit = total cost \u00f7 total units = %s \u00f7 %s = %s (rounded to the nearest cent)"
        % (_mm(S, r["total_cost"]), _num(r["total_units"]), _mm(S, r["avg"])),
        "Cost of sales = units sold \u00d7 average cost = %s \u00d7 %s = %s" % (_num(r["sold"]), _mm(S, r["avg"]), _mm(S, r["wa_cos"])),
        "Closing inventory = total cost \u2212 cost of sales = %s \u2212 %s = %s"
        % (_mm(S, r["total_cost"]), _mm(S, r["wa_cos"]), _mm(S, r["wa_closing"])),
    ]
    diff = r["fifo_cos"] - r["wa_cos"]
    answer = [["Units available", _num(r["total_units"])], ["Total cost available", _mm(S, r["total_cost"])],
              ["Units sold", _num(r["sold"])],
              ["FIFO: cost of sales", _mm(S, r["fifo_cos"])], ["FIFO: closing inventory", _mm(S, r["fifo_closing"])],
              ["Average cost per unit", _mm(S, r["avg"])],
              ["Weighted average: cost of sales", _mm(S, r["wa_cos"])],
              ["Weighted average: closing inventory", _mm(S, r["wa_closing"])],
              ["FIFO cost of sales minus average", _mm(S, diff)]]
    sections = [
        {"heading": "FIFO (first in, first out)",
         "text": "The first goods bought are assumed to be the first sold. Closing inventory is made up of the newest purchases.",
         "formula": "Cost of sales = cost of the oldest batches, until all units sold are covered"},
        {"heading": "Weighted average",
         "text": "All the stock is given one average cost per unit.",
         "formula": "Average cost = total cost \u00f7 total units\nCost of sales = units sold \u00d7 average cost"},
        {"heading": "Why do the answers differ?",
         "text": "When prices rise, FIFO gives a lower cost of sales and so a higher profit than weighted average. When prices fall it is the other way round."},
        {"heading": "About this calculator",
         "text": "It uses the periodic method: all purchases for the period are counted first, then the sales. A perpetual weighted average, which updates after every purchase, can give slightly different answers. LIFO is not allowed under IFRS, so it is not shown."},
    ]
    return _result(answer, working, sections, "Sold %s units: FIFO cost of sales %s, average %s"
                   % (_num(r["sold"]), _mm(S, r["fifo_cos"]), _mm(S, r["wa_cos"])))


# --------------------------------------------------------- simple interest
def simple_interest(r, symbol=""):
    S, m = symbol, r["mode"]
    P, A, rate, yrs, I = r["principal"], r["amount"], r["rate"], r["years"], r["interest"]
    if m == "amount":
        working = ["Interest = principal \u00d7 rate \u00f7 100 \u00d7 years = %s \u00d7 %s \u00f7 100 \u00d7 %s = %s"
                   % (_mm(S, P), _n(rate), _n(yrs), _mm(S, I)),
                   "Final amount = principal + interest = %s + %s = %s" % (_mm(S, P), _mm(S, I), _mm(S, A))]
    elif m == "principal":
        working = ["Principal = final amount \u00f7 (1 + rate \u00f7 100 \u00d7 years) = %s \u00f7 (1 + %s \u00f7 100 \u00d7 %s) = %s"
                   % (_mm(S, A), _n(rate), _n(yrs), _mm(S, P)),
                   "Interest = final amount \u2212 principal = %s \u2212 %s = %s" % (_mm(S, A), _mm(S, P), _mm(S, I))]
    elif m == "rate":
        working = ["Rate = (final amount \u00f7 principal \u2212 1) \u00f7 years \u00d7 100 = (%s \u00f7 %s \u2212 1) \u00f7 %s \u00d7 100 = %s%%"
                   % (_mm(S, A), _mm(S, P), _n(yrs), _n(rate)),
                   "Interest = final amount \u2212 principal = %s \u2212 %s = %s" % (_mm(S, A), _mm(S, P), _mm(S, I))]
    else:
        working = ["Years = (final amount \u00f7 principal \u2212 1) \u00f7 (rate \u00f7 100) = (%s \u00f7 %s \u2212 1) \u00f7 (%s \u00f7 100) = %s"
                   % (_mm(S, A), _mm(S, P), _n(rate), _n(yrs)),
                   "Interest = final amount \u2212 principal = %s \u2212 %s = %s" % (_mm(S, A), _mm(S, P), _mm(S, I))]
    working.append("Amounts are rounded to the nearest cent and rates and times to 2 decimal places.")
    answer = [["Principal", _mm(S, P)], ["Interest rate (per year)", _n(rate) + "%"], ["Time", _n(yrs) + " years"],
              ["Interest", _mm(S, I)], ["Final amount", _mm(S, A)]]
    sections = [
        {"heading": "Simple interest",
         "text": "Simple interest is worked out on the original amount only. The same interest is earned every year.",
         "formula": "Interest = P \u00d7 i \u00d7 n\nA = P (1 + i \u00d7 n)"},
        {"heading": "What the letters mean",
         "text": "P is the principal (the amount invested or borrowed), i is the yearly rate as a decimal (8% = 0.08), n is the number of years and A is the final amount."},
        {"heading": "Finding P, i or n",
         "text": "Rearrange the formula to find the unknown.",
         "formula": "P = A \u00f7 (1 + i \u00d7 n)\ni = (A \u00f7 P \u2212 1) \u00f7 n\nn = (A \u00f7 P \u2212 1) \u00f7 i"},
    ]
    return _result(answer, working, sections, "Simple interest: %s becomes %s" % (_mm(S, P), _mm(S, A)))


# ------------------------------------------------------- compound interest
_FREQ = {1: "yearly", 2: "half-yearly", 4: "quarterly", 12: "monthly", 52: "weekly", 365: "daily"}


def _dp(d, places=6):
    return format(d.quantize(Decimal(1).scaleb(-places)), "f")


def compound_interest(r, symbol=""):
    S, m, mode = symbol, r["freq"], r["mode"]
    P, A, rate, yrs, I = r["principal"], r["amount"], r["rate"], r["years"], r["interest"]
    ex = r["extras"]
    periods = _n(m * yrs)
    working = ["Interest is added %s, so m = %d times a year." % (_FREQ[m], m)]
    if mode in ("amount", "principal"):
        working += ["Rate per period = rate \u00f7 100 \u00f7 m = %s \u00f7 100 \u00f7 %d = %s" % (_n(rate), m, _dp(r["periodic"], 8)),
                    "Number of periods = m \u00d7 n = %d \u00d7 %s = %s" % (m, _n(yrs), periods),
                    "Growth factor = (1 + %s)^%s = %s" % (_dp(r["periodic"], 8), periods, _dp(r["factor"], 8))]
        if mode == "amount":
            working.append("A = P \u00d7 growth factor = %s \u00d7 %s = %s" % (_mm(S, P), _dp(r["factor"], 8), _mm(S, A)))
        else:
            working.append("P = A \u00f7 growth factor = %s \u00f7 %s = %s" % (_mm(S, A), _dp(r["factor"], 8), _mm(S, P)))
    elif mode == "rate":
        working += ["A \u00f7 P = %s \u00f7 %s = %s" % (_mm(S, A), _mm(S, P), _dp(ex["growth"])),
                    "Take the %s-th root: (A \u00f7 P)^(1 \u00f7 (m \u00d7 n)) = %s^(1 \u00f7 %s) = %s" % (periods, _dp(ex["growth"]), periods, _dp(ex["root"], 8)),
                    "Rate = (root \u2212 1) \u00d7 m \u00d7 100 = (%s \u2212 1) \u00d7 %d \u00d7 100 = %s%%" % (_dp(ex["root"], 8), m, _n(rate))]
    else:
        working += ["ln(A \u00f7 P) = ln(%s \u00f7 %s) = %s" % (_mm(S, A), _mm(S, P), _dp(ex["ln_growth"])),
                    "ln(1 + rate \u00f7 100 \u00f7 m) = ln(1 + %s) = %s" % (_dp(r["periodic"], 8), _dp(ex["ln_base"], 8)),
                    "n = ln(A \u00f7 P) \u00f7 (m \u00d7 ln(1 + rate \u00f7 100 \u00f7 m)) = %s \u00f7 (%d \u00d7 %s) = %s years"
                    % (_dp(ex["ln_growth"]), m, _dp(ex["ln_base"], 8), _n(yrs))]
    working.append("Interest = A \u2212 P = %s \u2212 %s = %s" % (_mm(S, A), _mm(S, P), _mm(S, I)))
    working.append("Amounts are rounded to the nearest cent and rates and times to 2 decimal places.")
    answer = [["Principal", _mm(S, P)], ["Interest rate (per year)", _n(rate) + "%"],
              ["Time", _n(yrs) + " years"], ["Compounded", _FREQ[m]],
              ["Interest earned", _mm(S, I)], ["Final amount", _mm(S, A)]]
    sections = [
        {"heading": "Compound interest",
         "text": "Interest is added to the amount, and then earns interest too. This is why money grows faster than with simple interest.",
         "formula": "A = P (1 + i \u00f7 m)^(m \u00d7 n)"},
        {"heading": "What the letters mean",
         "text": "P is the principal, i is the yearly rate as a decimal, m is how many times a year interest is added, n is the number of years and A is the final amount."},
        {"heading": "Finding P, i or n",
         "text": "Rearrange the formula. Finding the time uses logarithms (ln).",
         "formula": "P = A \u00f7 (1 + i \u00f7 m)^(m \u00d7 n)\ni = m \u00d7 ((A \u00f7 P)^(1 \u00f7 (m \u00d7 n)) \u2212 1)\nn = ln(A \u00f7 P) \u00f7 (m \u00d7 ln(1 + i \u00f7 m))"},
        {"heading": "Compound or simple?",
         "text": "Over one year with yearly interest they are the same. Over longer times compound interest earns more."},
    ]
    return _result(answer, working, sections, "Compound interest: %s becomes %s" % (_mm(S, P), _mm(S, A)))


# -------------------------------------------------------------------- loan
def loan(r, symbol=""):
    S = symbol
    mr, n = r["monthly_rate"], r["months"]
    working = ["Monthly interest rate = annual rate \u00f7 12 \u00f7 100 = %s \u00f7 12 \u00f7 100 = %s" % (_n(r["rate"]), _dp(mr, 8))]
    if r["rate"] == 0:
        working.append("There is no interest, so instalment = loan amount \u00f7 months = %s \u00f7 %d = %s"
                       % (_mm(S, r["principal"]), n, _mm(S, r["payment"])))
    else:
        working += ["Instalment = P \u00d7 i \u00f7 (1 \u2212 (1 + i)^\u2212n)",
                    "= %s \u00d7 %s \u00f7 (1 \u2212 (1 + %s)^\u2212%d) = %s"
                    % (_mm(S, r["principal"]), _dp(mr, 8), _dp(mr, 8), n, _mm(S, r["payment"]))]
    shown = r["rows"][:12]
    working.append("Repayment table (first %d of %d months): interest = opening balance \u00d7 monthly rate." % (len(shown), n))
    for m, opening, interest, paid, closing in shown:
        working.append("Month %d: opening %s, interest %s, paid %s, closing %s"
                       % (m, _mm(S, opening), _mm(S, interest), _mm(S, paid), _mm(S, closing)))
    if n > 12:
        working.append("The last instalment is %s. Instalments are rounded to the cent, so the last one is adjusted "
                       "slightly to make the loan end at exactly %s." % (_mm(S, r["last_payment"]), _mm(S, Decimal(0))))
    working += ["Total repaid = sum of all instalments = %s" % _mm(S, r["total_repaid"]),
                "Total interest = total repaid \u2212 loan amount = %s \u2212 %s = %s"
                % (_mm(S, r["total_repaid"]), _mm(S, r["principal"]), _mm(S, r["total_interest"]))]
    answer = [["Loan amount", _mm(S, r["principal"])], ["Interest rate (per year)", _n(r["rate"]) + "%"],
              ["Number of months", str(n)], ["Monthly instalment", _mm(S, r["payment"])]]
    if r["last_payment"] != r["payment"]:
        answer.append(["Last instalment", _mm(S, r["last_payment"])])
    answer += [["Total repaid", _mm(S, r["total_repaid"])], ["Total interest", _mm(S, r["total_interest"])]]
    sections = [
        {"heading": "How a loan is repaid",
         "text": "Each month interest is charged on the amount still owed. Your instalment pays that interest first, and the rest reduces the loan.",
         "formula": "Instalment = P \u00d7 i \u00f7 (1 \u2212 (1 + i)^\u2212n)"},
        {"heading": "What the letters mean",
         "text": "P is the loan amount, i is the monthly interest rate as a decimal (annual rate \u00f7 12 \u00f7 100) and n is the number of months."},
        {"heading": "Why the interest goes down",
         "text": "The balance gets smaller every month, so the interest charged gets smaller too. More of each instalment then goes to the loan itself."},
        {"heading": "Longer loans cost more",
         "text": "A longer term gives a smaller instalment but a larger total interest. Try the same loan with fewer months to compare."},
    ]
    return _result(answer, working, sections, "Loan %s: instalment %s for %d months" % (_mm(S, r["principal"]), _mm(S, r["payment"]), n))
