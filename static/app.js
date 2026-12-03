"use strict";

const view = document.getElementById("view");
const titleEl = document.getElementById("title");
const backBtn = document.getElementById("backBtn");
const navHome = document.getElementById("navHome");
const navHistory = document.getElementById("navHistory");

// ---------------------------------------------------------------- helpers
function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
}
function clear(node) { while (node.firstChild) node.removeChild(node.firstChild); }
function sleep(ms) { return new Promise(function (r) { setTimeout(r, ms); }); }

async function api(path, options, retries) {
  const opts = Object.assign({ headers: { "Content-Type": "application/json" } }, options || {});
  const tries = (retries || 0) + 1;
  for (let i = 0; i < tries; i++) {
    if (navigator.onLine === false) break;
    try {
      const res = await fetch(path, opts);
      let data = {};
      try { data = await res.json(); } catch (e) { data = {}; }
      if ([502, 503, 504].indexOf(res.status) >= 0 && i < tries - 1) { await sleep(2500); continue; }
      return { ok: res.ok, status: res.status, data: data };
    } catch (e) {
      if (i < tries - 1) await sleep(2500);
    }
  }
  return { ok: false, status: 0, data: { error: "Cannot reach the server. Check your internet and try again." } };
}

// ---------------------------------------------------- history (this device)
const HKEY = "student_calc_history_v1";
function loadHistory() {
  try { return JSON.parse(localStorage.getItem(HKEY)) || []; } catch (e) { return []; }
}
function saveHistory(entry) {
  try {
    const list = loadHistory();
    list.unshift(entry);
    localStorage.setItem(HKEY, JSON.stringify(list.slice(0, 30)));
  } catch (e) { /* storage may be blocked; history is optional */ }
}
function clearHistory() {
  try { localStorage.removeItem(HKEY); } catch (e) { /* ignore */ }
}

// ------------------------------------------- Answer / Working / Learn card
function renderResult(host, data, meta) {
  clear(host);
  const card = el("section", "result");
  const seg = el("div", "seg");
  seg.setAttribute("role", "tablist");
  const panes = {};

  const answer = el("div", "pane");
  (data.answer || []).forEach(function (row) {
    const r = el("div", "arow");
    r.appendChild(el("span", "k2", row[0]));
    r.appendChild(el("b", "", row[1]));
    answer.appendChild(r);
  });
  const working = el("ol", "steps hidden");
  (data.working || []).forEach(function (line) { working.appendChild(el("li", "", line)); });
  const learn = el("div", "pane hidden");
  ((data.learn || {}).sections || []).forEach(function (s) {
    learn.appendChild(el("h3", "", s.heading));
    learn.appendChild(el("p", "", s.text));
    if (s.formula) learn.appendChild(el("div", "formula", s.formula));
  });
  panes.answer = answer; panes.working = working; panes.learn = learn;
  let tabsDef = [["answer", "Answer"], ["working", "Working"], ["learn", "Learn"]];
  let graphPane = null;
  if (data.plot) {
    graphPane = el("div", "pane plot-pane");
    panes.graph = graphPane;
    tabsDef = [["graph", "Graph"]].concat(tabsDef);
    answer.classList.add("hidden");
  }
  tabsDef.forEach(function (t, i) {
    const b = el("button", i === 0 ? "seg-btn active" : "seg-btn", t[1]);
    b.type = "button";
    b.setAttribute("role", "tab");
    b.setAttribute("aria-selected", i === 0 ? "true" : "false");
    b.addEventListener("click", function () {
      seg.querySelectorAll(".seg-btn").forEach(function (x) { x.setAttribute("aria-selected", x === b ? "true" : "false"); });
      Object.keys(panes).forEach(function (k) { panes[k].classList.toggle("hidden", k !== t[0]); });
      seg.querySelectorAll(".seg-btn").forEach(function (x) { x.classList.toggle("active", x === b); });
    });
    seg.appendChild(b);
  });
  card.appendChild(seg);
  if (graphPane) card.appendChild(graphPane);
  card.appendChild(answer);
  card.appendChild(working);
  card.appendChild(learn);
  host.appendChild(card);
  if (graphPane) buildGraph(graphPane, data.plot, meta && meta.onRange);
  if (meta && data.summary && meta.save !== false) {
    saveHistory({ title: meta.title, summary: data.summary, ts: Date.now() });
  }
}

let fieldCounter = 0;
function field(labelText, input) {
  const wrap = el("div");
  const label = el("label", "", labelText);
  fieldCounter += 1;
  input.id = "f" + fieldCounter;
  label.htmlFor = input.id;
  wrap.appendChild(label);
  wrap.appendChild(input);
  return wrap;
}
function numberInput(step) {
  const i = el("input");
  i.type = "number";
  i.step = step || "any";
  i.inputMode = "decimal";
  return i;
}
function fillSelect(sel, items) {
  clear(sel);
  items.forEach(function (it) { const o = el("option", "", it); o.value = it; sel.appendChild(o); });
}

// ------------------------------------------------------------- graph drawing
function niceStep(range) {
  const raw = range / 8;
  const pow = Math.pow(10, Math.floor(Math.log10(raw)));
  const n = raw / pow;
  return (n < 1.5 ? 1 : n < 3 ? 2 : n < 7 ? 5 : 10) * pow;
}
function fmtNum(v) { return String(parseFloat(v.toPrecision(6))); }

function drawPlot(canvas, v, series) {
  const w = canvas.parentElement.clientWidth - 20 || 320;
  const h = Math.round(w * 0.92);
  const dpr = window.devicePixelRatio || 1;
  canvas.style.width = w + "px";
  canvas.style.height = h + "px";
  canvas.width = Math.round(w * dpr);
  canvas.height = Math.round(h * dpr);
  const ctx = canvas.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  const cs = getComputedStyle(document.documentElement);
  const text = cs.getPropertyValue("--text").trim() || "#222";
  const muted = cs.getPropertyValue("--muted").trim() || "#777";
  const line = cs.getPropertyValue("--line").trim() || "#ddd";
  ctx.clearRect(0, 0, w, h);
  const X = function (x) { return (x - v.xmin) / (v.xmax - v.xmin) * w; };
  const Y = function (y) { return h - (y - v.ymin) / (v.ymax - v.ymin) * h; };
  ctx.font = "11px system-ui, sans-serif";
  const sx = niceStep(v.xmax - v.xmin), sy = niceStep(v.ymax - v.ymin);
  const axisY = (v.ymin < 0 && v.ymax > 0) ? Y(0) : h - 14;
  const axisX = (v.xmin < 0 && v.xmax > 0) ? X(0) : 4;
  ctx.lineWidth = 1;
  for (let i = Math.ceil(v.xmin / sx); i <= Math.floor(v.xmax / sx); i++) {
    const x = i * sx, px = X(x);
    ctx.strokeStyle = line; ctx.beginPath(); ctx.moveTo(px, 0); ctx.lineTo(px, h); ctx.stroke();
    if (i !== 0 || axisX === 4) { ctx.fillStyle = muted; ctx.fillText(fmtNum(x), px + 2, Math.min(h - 3, axisY + 12)); }
  }
  for (let i = Math.ceil(v.ymin / sy); i <= Math.floor(v.ymax / sy); i++) {
    const y = i * sy, py = Y(y);
    ctx.strokeStyle = line; ctx.beginPath(); ctx.moveTo(0, py); ctx.lineTo(w, py); ctx.stroke();
    if (i !== 0 || axisY === h - 14) { ctx.fillStyle = muted; ctx.fillText(fmtNum(y), axisX + 3, py - 2); }
  }
  ctx.strokeStyle = text; ctx.lineWidth = 1.5;
  if (v.ymin < 0 && v.ymax > 0) { ctx.beginPath(); ctx.moveTo(0, Y(0)); ctx.lineTo(w, Y(0)); ctx.stroke(); }
  if (v.xmin < 0 && v.xmax > 0) { ctx.beginPath(); ctx.moveTo(X(0), 0); ctx.lineTo(X(0), h); ctx.stroke(); }
  series.forEach(function (s) {
    ctx.strokeStyle = s.color; ctx.lineWidth = 2.2; ctx.beginPath();
    let pen = false;
    s.points.forEach(function (p) {
      if (p === null) { pen = false; return; }
      const px = X(p[0]), py = Math.max(-1e5, Math.min(1e5, Y(p[1])));
      if (!pen) { ctx.moveTo(px, py); pen = true; } else { ctx.lineTo(px, py); }
    });
    ctx.stroke();
  });
}

function buildGraph(pane, plot, onRange) {
  const canvas = el("canvas", "plot");
  pane.appendChild(canvas);
  const legend = el("div", "legend");
  plot.series.forEach(function (s) {
    const row = el("div", "lg");
    const sw = el("span", "sw");
    sw.style.background = s.color;
    row.appendChild(sw);
    row.appendChild(document.createTextNode(s.label));
    legend.appendChild(row);
  });
  pane.appendChild(legend);
  pane.appendChild(el("div", "muted", "Drag the graph to move it. Use the mouse wheel, or the Zoom buttons, to zoom."));
  let view = { xmin: plot.xmin, xmax: plot.xmax, ymin: plot.ymin, ymax: plot.ymax };
  let drag = null, timer = null;
  function redraw() { drawPlot(canvas, view, plot.series); }
  function changed() {
    return Math.abs(view.xmin - plot.xmin) > 1e-12 || Math.abs(view.xmax - plot.xmax) > 1e-12 ||
           Math.abs(view.ymin - plot.ymin) > 1e-12 || Math.abs(view.ymax - plot.ymax) > 1e-12;
  }
  function finish() { if (onRange && changed()) onRange(view); }
  canvas.addEventListener("pointerdown", function (e) {
    canvas.setPointerCapture(e.pointerId);
    drag = { x: e.clientX, y: e.clientY, v: Object.assign({}, view) };
  });
  canvas.addEventListener("pointermove", function (e) {
    if (!drag) return;
    const r = canvas.getBoundingClientRect();
    const dx = (e.clientX - drag.x) / r.width * (drag.v.xmax - drag.v.xmin);
    const dy = (e.clientY - drag.y) / r.height * (drag.v.ymax - drag.v.ymin);
    view = { xmin: drag.v.xmin - dx, xmax: drag.v.xmax - dx, ymin: drag.v.ymin + dy, ymax: drag.v.ymax + dy };
    redraw();
  });
  function end() { if (!drag) return; drag = null; finish(); }
  canvas.addEventListener("pointerup", end);
  canvas.addEventListener("pointercancel", end);
  canvas.addEventListener("wheel", function (e) {
    e.preventDefault();
    const r = canvas.getBoundingClientRect();
    const fx = (e.clientX - r.left) / r.width, fy = 1 - (e.clientY - r.top) / r.height;
    const k = e.deltaY > 0 ? 1.25 : 0.8;
    const cx = view.xmin + fx * (view.xmax - view.xmin), cy = view.ymin + fy * (view.ymax - view.ymin);
    view = { xmin: cx - (cx - view.xmin) * k, xmax: cx + (view.xmax - cx) * k, ymin: cy - (cy - view.ymin) * k, ymax: cy + (view.ymax - cy) * k };
    redraw();
    clearTimeout(timer);
    timer = setTimeout(finish, 300);
  }, { passive: false });
  redraw();
}

// ------------------------------------------------------------------ TOPICS
const TOPICS = {};

// ---- Basic calculator (keypad)
TOPICS.basic = {
  title: "Basic calculator",
  render: function (root) {
    const st = { current: "0", first: null, op: null, reset: false };
    const display = el("div", "display", "0");
    const err = el("div", "error");
    const host = el("div");
    const keys = el("div", "keys");
    function show() { display.textContent = st.current; }
    function clearAll() { st.current = "0"; st.first = null; st.op = null; st.reset = false; err.textContent = ""; clear(host); show(); }
    function num(n) {
      err.textContent = "";
      if (st.reset) { st.current = "0"; st.reset = false; }
      if (n === "." && st.current.indexOf(".") >= 0) return;
      st.current = (st.current === "0" && n !== ".") ? n : st.current + n;
      show();
    }
    async function calculate(nextOp) {
      if (st.op === null) return;
      const r = await api("/api/calculate", { method: "POST",
        body: JSON.stringify({ num1: st.first, operator: st.op, num2: parseFloat(st.current) }) });
      if (!r.ok) { err.textContent = r.data.error || "Something went wrong"; return; }
      st.current = String(r.data.result);
      show();
      renderResult(host, r.data, { title: "Basic" });
      if (nextOp) { st.first = r.data.result; st.op = nextOp; } else { st.first = null; st.op = null; }
      st.reset = true;
    }
    function operator(op) {
      err.textContent = "";
      if (st.op !== null && !st.reset) { calculate(op); return; }
      st.first = parseFloat(st.current);
      st.op = op;
      st.reset = true;
    }
    const layout = [
      ["C", "clear", "clear"], ["÷", "op", "/", "op"], ["×", "op", "*", "op"], ["−", "op", "-", "op"],
      ["7", "num", "7"], ["8", "num", "8"], ["9", "num", "9"], ["+", "op", "+", "op"],
      ["4", "num", "4"], ["5", "num", "5"], ["6", "num", "6"], ["=", "eq", "", "eq tall"],
      ["1", "num", "1"], ["2", "num", "2"], ["3", "num", "3"],
      [".", "num", "."], ["0", "num", "0", "span2"]
    ];
    layout.forEach(function (k) {
      const b = el("button", "k " + (k[3] || (k[1] === "clear" ? "clear" : "")), k[0]);
      b.type = "button";
      b.addEventListener("click", function () {
        if (k[1] === "num") num(k[2]);
        else if (k[1] === "op") operator(k[2]);
        else if (k[1] === "eq") calculate(null);
        else if (k[1] === "clear") clearAll();
      });
      keys.appendChild(b);
    });
    root.appendChild(display);
    root.appendChild(keys);
    root.appendChild(err);
    root.appendChild(host);
  }
};

// ---- Scientific calculator
TOPICS.scientific = {
  title: "Scientific calculator",
  render: function (root) {
    let angle = "deg";
    const input = el("input", "expr");
    input.type = "text";
    input.placeholder = "e.g. sin(30) + sqrt(16)";
    input.setAttribute("autocomplete", "off");
    input.setAttribute("autocapitalize", "off");
    input.setAttribute("inputmode", "none");
    input.spellcheck = false;
    const display = el("div", "display small", "0");
    const err = el("div", "error");
    const host = el("div");
    const pad = el("div", "sci");

    function insert(text) {
      const s = input.selectionStart == null ? input.value.length : input.selectionStart;
      const e = input.selectionEnd == null ? s : input.selectionEnd;
      input.value = input.value.slice(0, s) + text + input.value.slice(e);
      input.setSelectionRange(s + text.length, s + text.length);
    }
    function back() {
      const s = input.selectionStart == null ? input.value.length : input.selectionStart;
      const e = input.selectionEnd == null ? s : input.selectionEnd;
      if (s !== e) { insert(""); return; }
      if (s === 0) return;
      input.value = input.value.slice(0, s - 1) + input.value.slice(e);
      input.setSelectionRange(s - 1, s - 1);
    }
    async function equals() {
      err.textContent = "";
      const r = await api("/api/evaluate", { method: "POST",
        body: JSON.stringify({ expression: input.value, angle: angle }) });
      if (!r.ok) { err.textContent = r.data.error || "Something went wrong"; return; }
      display.textContent = String(r.data.result);
      renderResult(host, r.data, { title: "Scientific" });
    }
    const keys = [
      ["DEG", "angle", "fn"], ["sin", "sin(", "fn"], ["cos", "cos(", "fn"], ["tan", "tan(", "fn"], ["C", "clear", "clear"],
      ["sin⁻¹", "asin(", "fn"], ["cos⁻¹", "acos(", "fn"], ["tan⁻¹", "atan(", "fn"], ["log", "log(", "fn"], ["⌫", "back", ""],
      ["ln", "ln(", "fn"], ["√", "sqrt(", "fn"], ["x²", "^2", "fn"], ["xʸ", "^", "fn"], ["n!", "fact(", "fn"],
      ["π", "pi", "fn"], ["e", "e", "fn"], ["eˣ", "exp(", "fn"], ["|x|", "abs(", "fn"], ["mod", "%", "fn"],
      ["(", "(", ""], [")", ")", ""], ["7", "7", ""], ["8", "8", ""], ["9", "9", ""],
      ["÷", "÷", "op"], ["4", "4", ""], ["5", "5", ""], ["6", "6", ""], ["×", "×", "op"],
      ["−", "−", "op"], ["1", "1", ""], ["2", "2", ""], ["3", "3", ""], ["+", "+", "op"],
      ["0", "0", ""], [".", ".", ""], ["=", "equals", "eq span3"]
    ];
    keys.forEach(function (k) {
      const b = el("button", "k " + k[2], k[0]);
      b.type = "button";
      b.addEventListener("click", function () {
        err.textContent = "";
        if (k[1] === "angle") { angle = angle === "deg" ? "rad" : "deg"; b.textContent = angle.toUpperCase(); }
        else if (k[1] === "clear") { input.value = ""; display.textContent = "0"; clear(host); }
        else if (k[1] === "back") back();
        else if (k[1] === "equals") equals();
        else insert(k[1]);
      });
      pad.appendChild(b);
    });
    input.addEventListener("keydown", function (e) { if (e.key === "Enter") equals(); });
    root.appendChild(input);
    root.appendChild(display);
    root.appendChild(pad);
    root.appendChild(err);
    root.appendChild(host);
  }
};

// ---- VAT calculator (rate is editable and comes from the database default)
TOPICS.vat = {
  title: "VAT calculator",
  render: function (root) {
    const card = el("div", "card");
    const amount = numberInput("0.01");
    amount.min = "0";
    amount.placeholder = "0.00";
    const rate = numberInput("0.01");
    rate.min = "0";
    rate.max = "100";
    const note = el("div", "muted");
    const radios = el("div", "radios");
    [["remove", "My amount INCLUDES VAT (find the VAT)"], ["add", "My amount EXCLUDES VAT (add the VAT)"]]
      .forEach(function (o, i) {
        const l = el("label");
        const r = el("input");
        r.type = "radio"; r.name = "vatMode"; r.value = o[0]; r.checked = i === 0;
        l.appendChild(r);
        l.appendChild(document.createTextNode(o[1]));
        radios.appendChild(l);
      });
    const btn = el("button", "primary", "Calculate");
    btn.type = "button";
    const err = el("div", "error");
    const host = el("div");
    card.appendChild(field("Amount", amount));
    card.appendChild(field("VAT rate (%) – you can change this", rate));
    card.appendChild(note);
    card.appendChild(radios);
    card.appendChild(btn);
    card.appendChild(err);
    root.appendChild(card);
    root.appendChild(host);

    let defaultRate = null;
    api("/api/settings", null, 3).then(function (r) {
      if (r.ok) {
        defaultRate = r.data.vat_rate;
        rate.value = defaultRate;
        note.textContent = "Default rate: " + defaultRate + "% (set by the owner of this site). Type a different rate if yours is different.";
      } else {
        note.textContent = "Could not load the default rate. Type the VAT rate you need.";
      }
    });
    btn.addEventListener("click", async function () {
      err.textContent = "";
      const mode = card.querySelector("input[name=vatMode]:checked").value;
      const r = await api("/api/vat", { method: "POST",
        body: JSON.stringify({ amount: amount.value, rate: rate.value, mode: mode }) });
      if (!r.ok) { err.textContent = r.data.error || "Something went wrong"; clear(host); return; }
      renderResult(host, r.data, { title: "VAT" });
    });
  }
};

// ---- Unit converter
TOPICS.units = {
  title: "Unit converter",
  render: function (root) {
    const card = el("div", "card");
    const cat = el("select");
    const amount = numberInput();
    amount.placeholder = "0";
    const from = el("select");
    const to = el("select");
    const swap = el("button", "small", "⇄");
    swap.type = "button";
    const btn = el("button", "primary", "Convert");
    btn.type = "button";
    const err = el("div", "error");
    const host = el("div");
    const row = el("div", "row2");
    row.appendChild(field("From", from));
    row.appendChild(swap);
    row.appendChild(field("To", to));
    card.appendChild(field("Type", cat));
    card.appendChild(field("Value", amount));
    card.appendChild(row);
    card.appendChild(btn);
    card.appendChild(err);
    root.appendChild(card);
    root.appendChild(host);

    let catalog = {};
    function fillUnits() {
      const list = catalog[cat.value] || [];
      fillSelect(from, list);
      fillSelect(to, list);
      if (list.length > 1) to.value = list[1];
    }
    api("/api/units", null, 2).then(function (r) {
      if (!r.ok) { err.textContent = r.data.error || "Could not load units"; return; }
      catalog = r.data;
      fillSelect(cat, Object.keys(catalog));
      fillUnits();
    });
    cat.addEventListener("change", fillUnits);
    swap.addEventListener("click", function () { const a = from.value; from.value = to.value; to.value = a; });
    btn.addEventListener("click", async function () {
      err.textContent = "";
      const r = await api("/api/unit/convert", { method: "POST",
        body: JSON.stringify({ category: cat.value, amount: amount.value, from: from.value, to: to.value }) });
      if (!r.ok) { err.textContent = r.data.error || "Something went wrong"; clear(host); return; }
      renderResult(host, r.data, { title: "Units" });
    });
  }
};

// ---- Currency converter (live rates)
TOPICS.currency = {
  title: "Currency converter",
  render: function (root) {
    const card = el("div", "card");
    const amount = numberInput("0.01");
    amount.min = "0";
    amount.placeholder = "0.00";
    const from = el("select");
    const to = el("select");
    const swap = el("button", "small", "⇄");
    swap.type = "button";
    const btn = el("button", "primary", "Convert");
    btn.type = "button";
    const status = el("div", "muted", "Getting the latest exchange rates…");
    const err = el("div", "error");
    const host = el("div");
    const row = el("div", "row2");
    row.appendChild(field("From", from));
    row.appendChild(swap);
    row.appendChild(field("To", to));
    card.appendChild(field("Amount", amount));
    card.appendChild(row);
    card.appendChild(btn);
    card.appendChild(status);
    card.appendChild(err);
    root.appendChild(card);
    root.appendChild(host);

    let names = null;
    try { names = new Intl.DisplayNames(["en"], { type: "currency" }); } catch (e) { names = null; }
    function label(code) {
      let n = "";
      try { n = names ? names.of(code) : ""; } catch (e) { n = ""; }
      return n && n !== code ? code + " – " + n : code;
    }
    function fillCurrencies(codes) {
      [from, to].forEach(function (sel) {
        clear(sel);
        codes.forEach(function (c) { const o = el("option", "", label(c)); o.value = c; sel.appendChild(o); });
      });
    }
    Promise.all([api("/api/currencies", null, 6), api("/api/settings", null, 3)]).then(function (res) {
      const list = res[0];
      if (!list.ok) { status.textContent = ""; err.textContent = list.data.error || "Could not load exchange rates."; return; }
      const codes = list.data.currencies;
      fillCurrencies(codes);
      const home = res[1].ok ? res[1].data.home_currency : "USD";
      from.value = codes.indexOf(home) >= 0 ? home : "USD";
      to.value = from.value === "USD" ? (codes.indexOf("EUR") >= 0 ? "EUR" : codes[0]) : "USD";
      status.textContent = (list.data.status === "live"
        ? "Live rates, updated " + list.data.updated + "."
        : "Saved rates from " + list.data.updated + ". The live service could not be reached.")
        + " Source: " + list.data.source + ". Rates are updated about once a day.";
    });
    swap.addEventListener("click", function () { const a = from.value; from.value = to.value; to.value = a; });
    btn.addEventListener("click", async function () {
      err.textContent = "";
      const r = await api("/api/currency/convert", { method: "POST",
        body: JSON.stringify({ amount: amount.value, from: from.value, to: to.value }) });
      if (!r.ok) { err.textContent = r.data.error || "Something went wrong"; clear(host); return; }
      renderResult(host, r.data, { title: "Currency" });
    });
  }
};

// ---- Accounting forms (one generic builder)
function formTopic(def) {
  return {
    title: def.title,
    render: function (root) {
      const card = el("div", "card");
      const note = el("div", "muted");
      const err = el("div", "error");
      const host = el("div");
      const inputs = [];
      let mode = def.modes ? def.modes[0].value : null;
      if (def.intro) card.appendChild(el("div", "muted", def.intro));

      function applyMode() {
        inputs.forEach(function (x) {
          x.wrap.classList.toggle("hidden", !!(x.modes && x.modes.indexOf(mode) < 0));
        });
      }
      if (def.modes && def.modeSelect) {
        const sel = el("select");
        def.modes.forEach(function (m) { const o = el("option", "", m.label); o.value = m.value; sel.appendChild(o); });
        sel.addEventListener("change", function () { mode = sel.value; applyMode(); });
        card.appendChild(field(def.modeLabel || "What do you want to work out?", sel));
      } else if (def.modes) {
        const radios = el("div", "radios");
        def.modes.forEach(function (m, i) {
          const l = el("label");
          const r = el("input");
          r.type = "radio"; r.name = "mode"; r.value = m.value; r.checked = i === 0;
          r.addEventListener("change", function () { mode = m.value; applyMode(); });
          l.appendChild(r);
          l.appendChild(document.createTextNode(m.label));
          radios.appendChild(l);
        });
        card.appendChild(radios);
      }
      def.fields.forEach(function (f) {
        let input;
        if (f.options) {
          input = el("select");
          f.options.forEach(function (o) { const opt = el("option", "", o[1]); opt.value = o[0]; input.appendChild(opt); });
        } else if (f.text) {
          input = el("input");
          input.type = "text";
          input.setAttribute("autocomplete", "off");
          input.setAttribute("autocapitalize", "off");
          input.spellcheck = false;
          if (f.value !== undefined) input.value = f.value;
          if (f.placeholder) input.placeholder = f.placeholder;
        } else {
          input = numberInput(f.step || "0.01");
          if (!f.allowNegative) input.min = "0";
          if (f.max) input.max = f.max;
        }
        const wrap = field(f.label + (f.optional ? " (optional)" : ""), input);
        card.appendChild(wrap);
        inputs.push({ key: f.key, wrap: wrap, input: input, modes: f.modes });
      });
      const btn = el("button", "primary", "Calculate");
      btn.type = "button";
      card.appendChild(btn);
      card.appendChild(note);
      card.appendChild(err);
      root.appendChild(card);
      root.appendChild(host);
      applyMode();

      api("/api/settings", null, 2).then(function (r) {
        if (r.ok) note.textContent = "Enter amounts in " + r.data.currency_symbol + ".";
      });
      btn.addEventListener("click", async function () {
        err.textContent = "";
        const body = {};
        if (mode) body.mode = mode;
        inputs.forEach(function (x) {
          if (!x.modes || x.modes.indexOf(mode) >= 0) body[x.key] = x.input.value;
        });
        const r = await api(def.endpoint, { method: "POST", body: JSON.stringify(body) });
        if (!r.ok) { err.textContent = r.data.error || "Something went wrong"; clear(host); return; }
        renderResult(host, r.data, { title: def.history });
      });
    }
  };
}

TOPICS.discounts = formTopic({
  title: "Discounts", endpoint: "/api/discount", history: "Discount",
  modes: [{ value: "percent", label: "I know the discount % (find the final price)" },
          { value: "find-percent", label: "I know the sale price (find the discount %)" }],
  fields: [{ key: "price", label: "Original price" },
           { key: "percent", label: "Discount (%)", step: "any", max: "100", modes: ["percent"] },
           { key: "final", label: "Sale price after discount", modes: ["find-percent"] }]
});

TOPICS["markup-margin"] = formTopic({
  title: "Mark-up and margin", endpoint: "/api/markup", history: "Mark-up",
  modes: [{ value: "cost-markup", label: "Cost price + mark-up % → selling price" },
          { value: "cost-selling", label: "Cost price + selling price → mark-up % and margin" },
          { value: "selling-margin", label: "Selling price + margin % → cost price" }],
  fields: [{ key: "cost", label: "Cost price", modes: ["cost-markup", "cost-selling"] },
           { key: "markup", label: "Mark-up on cost (%)", step: "any", modes: ["cost-markup"] },
           { key: "selling", label: "Selling price", modes: ["cost-selling", "selling-margin"] },
           { key: "margin", label: "Margin on selling price (%)", step: "any", max: "99.99", modes: ["selling-margin"] }]
});

TOPICS.profit = formTopic({
  title: "Gross and net profit", endpoint: "/api/profit", history: "Profit",
  fields: [{ key: "sales", label: "Sales" },
           { key: "returns", label: "Sales returns", optional: true },
           { key: "cost_of_sales", label: "Cost of sales" },
           { key: "other_income", label: "Other income", optional: true },
           { key: "operating_expenses", label: "Operating expenses (total)", optional: true },
           { key: "finance_costs", label: "Finance costs (interest paid)", optional: true }]
});

TOPICS["cost-of-sales"] = formTopic({
  title: "Cost of sales", endpoint: "/api/cost-of-sales", history: "Cost of sales",
  fields: [{ key: "opening_stock", label: "Opening stock" },
           { key: "purchases", label: "Purchases" },
           { key: "carriage", label: "Carriage on purchases", optional: true },
           { key: "returns", label: "Purchases returns", optional: true },
           { key: "closing_stock", label: "Closing stock" }]
});

const RATE = { key: "rate", label: "Interest rate (% per year)", step: "any", max: "100" };
const FREQ = { key: "freq", label: "Interest is added", options: [["12", "Monthly"], ["1", "Yearly"], ["2", "Half-yearly"],
  ["4", "Quarterly"], ["52", "Weekly"], ["365", "Daily"]] };
const INT_MODES = [{ value: "amount", label: "Find the final amount" },
                   { value: "principal", label: "Find the principal (amount invested)" },
                   { value: "rate", label: "Find the interest rate" },
                   { value: "time", label: "Find the time (years)" }];

TOPICS.depreciation = formTopic({
  title: "Depreciation", endpoint: "/api/depreciation", history: "Depreciation",
  modes: [{ value: "straight-line", label: "Straight-line method" },
          { value: "reducing-balance", label: "Reducing balance method" }],
  fields: [{ key: "cost", label: "Cost price" },
           { key: "residual", label: "Residual value", optional: true, modes: ["straight-line"] },
           { key: "years", label: "Useful life (years)", step: "1", modes: ["straight-line"] },
           { key: "rate", label: "Depreciation rate (% of carrying amount)", step: "any", max: "100", modes: ["reducing-balance"] },
           { key: "years", label: "Number of years to show", step: "1", modes: ["reducing-balance"] }]
});

TOPICS.ratios = formTopic({
  title: "Ratios", endpoint: "/api/ratio", history: "Ratio", modeSelect: true, modeLabel: "Which ratio?",
  modes: [{ value: "current-ratio", label: "Current ratio" },
          { value: "acid-test", label: "Acid-test ratio" },
          { value: "gross-profit-pct", label: "Gross profit % on sales" },
          { value: "net-profit-pct", label: "Net profit % on sales" },
          { value: "operating-expense-pct", label: "Operating expenses % on sales" },
          { value: "stock-turnover", label: "Stock turnover rate" },
          { value: "debtors-days", label: "Debtors' collection period" },
          { value: "creditors-days", label: "Creditors' payment period" },
          { value: "debt-equity", label: "Debt-equity ratio" },
          { value: "return-on-equity", label: "Return on average equity" }],
  fields: [
    { key: "current_assets", label: "Current assets", modes: ["current-ratio", "acid-test"] },
    { key: "inventory", label: "Inventory (stock)", modes: ["acid-test"] },
    { key: "current_liabilities", label: "Current liabilities", modes: ["current-ratio", "acid-test"] },
    { key: "gross_profit", label: "Gross profit", allowNegative: true, modes: ["gross-profit-pct"] },
    { key: "net_profit", label: "Net profit", allowNegative: true, modes: ["net-profit-pct", "return-on-equity"] },
    { key: "operating_expenses", label: "Operating expenses", modes: ["operating-expense-pct"] },
    { key: "sales", label: "Sales", modes: ["gross-profit-pct", "net-profit-pct", "operating-expense-pct"] },
    { key: "cost_of_sales", label: "Cost of sales", modes: ["stock-turnover"] },
    { key: "opening_stock", label: "Opening stock", modes: ["stock-turnover"] },
    { key: "closing_stock", label: "Closing stock", modes: ["stock-turnover"] },
    { key: "opening_debtors", label: "Opening debtors", modes: ["debtors-days"] },
    { key: "closing_debtors", label: "Closing debtors", modes: ["debtors-days"] },
    { key: "credit_sales", label: "Credit sales", modes: ["debtors-days"] },
    { key: "opening_creditors", label: "Opening creditors", modes: ["creditors-days"] },
    { key: "closing_creditors", label: "Closing creditors", modes: ["creditors-days"] },
    { key: "credit_purchases", label: "Credit purchases", modes: ["creditors-days"] },
    { key: "liabilities", label: "Total liabilities", modes: ["debt-equity"] },
    { key: "equity", label: "Owner's equity", modes: ["debt-equity"] },
    { key: "opening_equity", label: "Opening equity", modes: ["return-on-equity"] },
    { key: "closing_equity", label: "Closing equity", modes: ["return-on-equity"] }
  ]
});

TOPICS["break-even"] = formTopic({
  title: "Break-even analysis", endpoint: "/api/breakeven", history: "Break-even",
  fields: [{ key: "fixed_costs", label: "Fixed costs (total)" },
           { key: "price", label: "Selling price per unit" },
           { key: "variable_cost", label: "Variable cost per unit" },
           { key: "target_profit", label: "Target profit", optional: true },
           { key: "expected_units", label: "Expected sales (units)", optional: true, step: "any" }]
});

TOPICS["simple-interest"] = formTopic({
  title: "Simple interest", endpoint: "/api/simple-interest", history: "Simple interest",
  modes: INT_MODES, modeSelect: true,
  fields: [{ key: "principal", label: "Principal (amount invested or borrowed)", modes: ["amount", "rate", "time"] },
           { key: "amount", label: "Final amount (A)", modes: ["principal", "rate", "time"] },
           Object.assign({ modes: ["amount", "principal", "time"] }, RATE),
           { key: "years", label: "Time (years)", step: "any", modes: ["amount", "principal", "rate"] }]
});

TOPICS["compound-interest"] = formTopic({
  title: "Compound interest", endpoint: "/api/compound-interest", history: "Compound interest",
  modes: INT_MODES, modeSelect: true,
  fields: [{ key: "principal", label: "Principal (amount invested or borrowed)", modes: ["amount", "rate", "time"] },
           { key: "amount", label: "Final amount (A)", modes: ["principal", "rate", "time"] },
           Object.assign({ modes: ["amount", "principal", "time"] }, RATE),
           { key: "years", label: "Time (years)", step: "any", modes: ["amount", "principal", "rate"] },
           FREQ]
});

TOPICS.loans = formTopic({
  title: "Loans", endpoint: "/api/loan", history: "Loan",
  fields: [{ key: "principal", label: "Loan amount" }, RATE,
           { key: "months", label: "Number of months", step: "1" }]
});

// ---- Inventory valuation (a list of stock batches)
TOPICS.inventory = {
  title: "Inventory valuation",
  render: function (root) {
    const card = el("div", "card");
    const rowsHost = el("div");
    const rows = [];
    const err = el("div", "error");
    const host = el("div");
    function addRow() {
      if (rows.length >= 20) return;
      const u = numberInput("any");
      u.min = "0";
      const c = numberInput("0.01");
      c.min = "0";
      const wrap = el("div", "row2");
      wrap.appendChild(field("Batch " + (rows.length + 1) + " units", u));
      wrap.appendChild(field("Cost per unit", c));
      rowsHost.appendChild(wrap);
      rows.push({ wrap: wrap, u: u, c: c });
    }
    function removeRow() {
      if (rows.length <= 1) return;
      rowsHost.removeChild(rows.pop().wrap);
    }
    const sold = numberInput("any");
    sold.min = "0";
    const add = el("button", "small", "Add a batch");
    add.type = "button";
    add.addEventListener("click", addRow);
    const rem = el("button", "small", "Remove last batch");
    rem.type = "button";
    rem.addEventListener("click", removeRow);
    const btn = el("button", "primary", "Calculate FIFO and weighted average");
    btn.type = "button";
    card.appendChild(el("div", "muted", "Enter your opening stock as batch 1, then each purchase in the order it was bought (oldest first)."));
    card.appendChild(rowsHost);
    const bar = el("div", "row2");
    bar.appendChild(add);
    bar.appendChild(rem);
    card.appendChild(bar);
    card.appendChild(field("Units sold", sold));
    card.appendChild(btn);
    card.appendChild(err);
    root.appendChild(card);
    root.appendChild(host);
    addRow();
    addRow();
    btn.addEventListener("click", async function () {
      err.textContent = "";
      const layers = rows.filter(function (r) { return r.u.value !== "" || r.c.value !== ""; })
        .map(function (r) { return { units: r.u.value, cost: r.c.value }; });
      const r = await api("/api/inventory", { method: "POST", body: JSON.stringify({ layers: layers, sold: sold.value }) });
      if (!r.ok) { err.textContent = r.data.error || "Something went wrong"; clear(host); return; }
      renderResult(host, r.data, { title: "Inventory" });
    });
  }
};

// ---- Maths I
TOPICS.fractions = formTopic({
  title: "Fractions", endpoint: "/api/fractions", history: "Fractions", modeSelect: true, modeLabel: "What do you want to do?",
  modes: [{ value: "add", label: "Add" }, { value: "subtract", label: "Subtract" },
          { value: "multiply", label: "Multiply" }, { value: "divide", label: "Divide" },
          { value: "simplify", label: "Simplify" }, { value: "convert", label: "Convert (mixed number, decimal, percentage)" }],
  fields: [{ key: "a", label: "First fraction", text: true, placeholder: "e.g. 3/4, 1 1/2, 2 or 0.75" },
           { key: "b", label: "Second fraction", text: true, placeholder: "e.g. 5/6", modes: ["add", "subtract", "multiply", "divide"] }]
});

TOPICS["powers-roots"] = formTopic({
  title: "Powers and roots", endpoint: "/api/powers", history: "Powers",
  modes: [{ value: "power", label: "Power (a raised to n)" }, { value: "root", label: "Root (square root, cube root...)" }],
  fields: [{ key: "base", label: "Base (a)", text: true, placeholder: "e.g. 2, -3, 3/4 or 0.5", modes: ["power"] },
           { key: "exponent", label: "Exponent (n, a whole number)", text: true, placeholder: "e.g. 5 or -2", modes: ["power"] },
           { key: "radicand", label: "Number", text: true, placeholder: "e.g. 72", modes: ["root"] },
           { key: "index", label: "Which root? (2 = square root, 3 = cube root)", text: true, value: "2", modes: ["root"] }]
});

TOPICS.logarithms = formTopic({
  title: "Logarithms", endpoint: "/api/logs", history: "Logarithms",
  modes: [{ value: "log", label: "Find the logarithm: log_b(x) = ?" }, { value: "antilog", label: "Find x from the logarithm: b^y = ?" }],
  fields: [{ key: "x", label: "Number (x)", text: true, placeholder: "e.g. 1000", modes: ["log"] },
           { key: "y", label: "Logarithm value (y)", text: true, placeholder: "e.g. 3 or -0.5", modes: ["antilog"] },
           { key: "base", label: "Base (10, 2, e or any number)", text: true, value: "10" }]
});

TOPICS.trigonometry = formTopic({
  title: "Trigonometry", endpoint: "/api/trig", history: "Trigonometry", modeSelect: true, modeLabel: "What do you want to do?",
  modes: [{ value: "ratios", label: "Sin, cos and tan of an angle" },
          { value: "two-sides", label: "Right-angled triangle: I know two sides" },
          { value: "angle-side", label: "Right-angled triangle: I know an angle and a side" },
          { value: "inverse", label: "Find an angle from a ratio (sin⁻¹, cos⁻¹, tan⁻¹)" }],
  fields: [{ key: "angle", label: "Angle (you can type things like 30 or pi/6)", text: true, placeholder: "e.g. 150", modes: ["ratios"] },
           { key: "unit", label: "The angle is in", options: [["deg", "Degrees"], ["rad", "Radians"]], modes: ["ratios"] },
           { key: "angle", label: "Angle A in degrees (between 0 and 90)", text: true, placeholder: "e.g. 40", modes: ["angle-side"] },
           { key: "opposite", label: "Side a, opposite angle A", optional: true, step: "any", modes: ["two-sides", "angle-side"] },
           { key: "adjacent", label: "Side b, next to angle A", optional: true, step: "any", modes: ["two-sides", "angle-side"] },
           { key: "hypotenuse", label: "Side c, the hypotenuse (longest side)", optional: true, step: "any", modes: ["two-sides", "angle-side"] },
           { key: "function", label: "Ratio", options: [["sin", "sin"], ["cos", "cos"], ["tan", "tan"]], modes: ["inverse"] },
           { key: "value", label: "Value of the ratio", text: true, placeholder: "e.g. 0.5 or 1/2", modes: ["inverse"] }]
});

// ---- Maths II
const T0 = function (key, label, extra) { return Object.assign({ key: key, label: label, text: true, value: "0" }, extra || {}); };

TOPICS["linear-equations"] = formTopic({
  title: "Linear equations", endpoint: "/api/linear", history: "Linear",
  intro: "Solve  a·x + b = c·x + d  (fractions and decimals are fine). Leave a box as 0 if that part is missing, for example 2x + 3 = 7 has c = 0.",
  modes: [{ value: "equation", label: "Solve an equation (=)" }, { value: "inequality", label: "Solve an inequality (<, ≤, >, ≥)" }],
  fields: [{ key: "a", label: "Number in front of x on the left (a)", text: true, placeholder: "e.g. 3" },
           T0("b", "Number on the left (b)"),
           T0("c", "Number in front of x on the right (c)"),
           T0("d", "Number on the right (d)"),
           { key: "op", label: "The sign between the two sides", options: [["lt", "<  (less than)"], ["le", "≤  (less than or equal to)"],
             ["gt", ">  (greater than)"], ["ge", "≥  (greater than or equal to)"]], modes: ["inequality"] }]
});

TOPICS["quadratic-equations"] = formTopic({
  title: "Quadratic equations", endpoint: "/api/quadratic", history: "Quadratic",
  intro: "Solve  ax² + bx + c = 0.  Write the equation with zero on the right first.",
  fields: [{ key: "a", label: "a (number in front of x²)", text: true, placeholder: "e.g. 1" },
           T0("b", "b (number in front of x)"), T0("c", "c (the number on its own)")]
});

(function () {
  const fields = [];
  for (let i = 1; i <= 3; i++) {
    ["x", "y", "z"].forEach(function (nm) {
      fields.push(T0("e" + i + "_" + nm, "Equation " + i + ": number in front of " + nm,
        { modes: nm === "z" ? ["3x3"] : (i === 3 ? ["3x3"] : ["2x2", "3x3"]) }));
    });
    fields.push(T0("e" + i + "_k", "Equation " + i + ": number on the right", { modes: i === 3 ? ["3x3"] : ["2x2", "3x3"] }));
  }
  fields.push(T0("m", "Line y = mx + c:  m", { modes: ["line-parabola"] }));
  fields.push(T0("c", "Line y = mx + c:  c", { modes: ["line-parabola"] }));
  fields.push({ key: "pa", label: "Parabola y = ax² + bx + d:  a", text: true, placeholder: "e.g. 1", modes: ["line-parabola"] });
  fields.push(T0("pb", "Parabola:  b", { modes: ["line-parabola"] }));
  fields.push(T0("pd", "Parabola:  d", { modes: ["line-parabola"] }));
  TOPICS.simultaneous = formTopic({
    title: "Simultaneous equations", endpoint: "/api/simultaneous", history: "Simultaneous", modeSelect: true, modeLabel: "What do you want to solve?",
    intro: "Write each equation as  (number)x + (number)y + (number)z = (number). Use 0 for a missing term.",
    modes: [{ value: "2x2", label: "Two equations with x and y" }, { value: "3x3", label: "Three equations with x, y and z" },
            { value: "line-parabola", label: "A line and a parabola: where do they meet?" }],
    fields: fields
  });
})();

TOPICS.statistics = formTopic({
  title: "Statistics", endpoint: "/api/statistics", history: "Statistics", modeSelect: true, modeLabel: "What data do you have?",
  modes: [{ value: "summary", label: "A list of numbers" }, { value: "frequency", label: "Values with their frequencies" },
          { value: "regression", label: "Two sets of data (regression line and correlation)" }],
  fields: [{ key: "data", label: "Your data (separate with commas or spaces)", text: true, placeholder: "e.g. 4, 8, 15, 16, 23, 42", modes: ["summary"] },
           { key: "pairs", label: "Pairs written value:frequency", text: true, placeholder: "e.g. 1:2, 2:3, 3:5", modes: ["frequency"] },
           { key: "xs", label: "x values (separate with commas)", text: true, placeholder: "e.g. 1, 2, 3, 4, 5", modes: ["regression"] },
           { key: "ys", label: "y values (same number as x)", text: true, placeholder: "e.g. 2, 4, 5, 4, 5", modes: ["regression"] },
           { key: "predict_x", label: "Predict y for this x", text: true, optional: true, placeholder: "e.g. 6", modes: ["regression"] }]
});

TOPICS["complex-numbers"] = formTopic({
  title: "Complex numbers", endpoint: "/api/complex", history: "Complex", modeSelect: true, modeLabel: "What do you want to do?",
  intro: "Type complex numbers like 3+4i, 2-i, 5 or -2i.",
  modes: [{ value: "add", label: "Add" }, { value: "subtract", label: "Subtract" }, { value: "multiply", label: "Multiply" },
          { value: "divide", label: "Divide" }, { value: "properties", label: "Conjugate, modulus, argument and polar form" },
          { value: "power", label: "Raise to a power" }],
  fields: [{ key: "z", label: "First number", text: true, placeholder: "e.g. 3+4i" },
           { key: "w", label: "Second number", text: true, placeholder: "e.g. 1-2i", modes: ["add", "subtract", "multiply", "divide"] },
           { key: "n", label: "Power (a whole number from -20 to 20)", text: true, placeholder: "e.g. 3", modes: ["power"] }]
});

// ---- Maths III
TOPICS.algebra = formTopic({
  title: "Algebraic calculations", endpoint: "/api/algebra", history: "Algebra", modeSelect: true, modeLabel: "What do you want to do?",
  intro: "Use any letters. Write powers with ^ (for example x^2) and use brackets. Examples: (2x - 1)(x + 4)   or   x^2 - 5x + 6",
  modes: [{ value: "expand", label: "Expand and simplify" }, { value: "factorise", label: "Factorise" },
          { value: "fraction", label: "Simplify an algebraic fraction" }],
  fields: [{ key: "expression", label: "The expression", text: true, placeholder: "e.g. (x+2)(x-3)", modes: ["expand", "factorise"] },
           { key: "top", label: "Top of the fraction", text: true, placeholder: "e.g. x^2 - 4", modes: ["fraction"] },
           { key: "bottom", label: "Bottom of the fraction", text: true, placeholder: "e.g. x + 2", modes: ["fraction"] }]
});

const ANGLE = { key: "angle", label: "Angles (for sin, cos, tan) are in", options: [["deg", "Degrees"], ["rad", "Radians"]] };
TOPICS.functions = formTopic({
  title: "Functions", endpoint: "/api/functions", history: "Functions", modeSelect: true, modeLabel: "What do you want to do?",
  intro: "Write functions with x, like 2x^2 - 3x + 1 or sin(x) or 1/x. Use ^ for powers.",
  modes: [{ value: "evaluate", label: "Work out f(x) for a value of x" }, { value: "table", label: "Make a table of values" },
          { value: "compose", label: "Composite functions: f(g(x)) and g(f(x))" },
          { value: "linear", label: "Straight line y = mx + c: features" }, { value: "quadratic", label: "Parabola y = ax² + bx + c: features" },
          { value: "hyperbola", label: "Hyperbola y = a/(x − p) + q: features" }, { value: "exponential", label: "Exponential y = a·b^(x − p) + q: features" }],
  fields: [{ key: "f", label: "f(x) =", text: true, placeholder: "e.g. 2x^2 - 3x + 1", modes: ["evaluate", "table"] },
           { key: "x", label: "Value of x", text: true, placeholder: "e.g. 3 or pi/2", modes: ["evaluate"] },
           { key: "start", label: "First x", text: true, placeholder: "e.g. -3", modes: ["table"] },
           { key: "end", label: "Last x", text: true, placeholder: "e.g. 3", modes: ["table"] },
           { key: "step", label: "Step", text: true, placeholder: "e.g. 1", modes: ["table"] },
           Object.assign({ modes: ["evaluate", "table"] }, ANGLE),
           { key: "f", label: "f(x) =", text: true, placeholder: "e.g. 2x + 1", modes: ["compose"] },
           { key: "g", label: "g(x) =", text: true, placeholder: "e.g. x^2", modes: ["compose"] },
           { key: "m", label: "Gradient m", text: true, placeholder: "e.g. 2", modes: ["linear"] },
           T0("c", "c (where it crosses the y-axis)", { modes: ["linear"] }),
           { key: "a", label: "a", text: true, placeholder: "e.g. 1", modes: ["quadratic"] },
           T0("b", "b", { modes: ["quadratic"] }), T0("c", "c", { modes: ["quadratic"] }),
           { key: "a", label: "a", text: true, placeholder: "e.g. 2", modes: ["hyperbola", "exponential"] },
           { key: "b", label: "b (the base, above 0 and not 1)", text: true, placeholder: "e.g. 2", modes: ["exponential"] },
           T0("p", "p (shift to the right)", { modes: ["hyperbola", "exponential"] }),
           T0("q", "q (shift up)", { modes: ["hyperbola", "exponential"] })]
});

TOPICS["coordinate-geometry"] = formTopic({
  title: "Coordinate geometry", endpoint: "/api/coordinate", history: "Coordinate geometry", modeSelect: true, modeLabel: "What do you want to do?",
  intro: "Type each point as two numbers (fractions and decimals are fine).",
  modes: [{ value: "two-points", label: "Two points: distance, midpoint, gradient, line" },
          { value: "triangle", label: "Three points: triangle (sides, area, type)" },
          { value: "line", label: "Equation of a line through a point" },
          { value: "circle", label: "Circle from its centre and radius" },
          { value: "circle-general", label: "Circle from x² + y² + Dx + Ey + F = 0" }],
  fields: [{ key: "x1", label: "Point A: x", text: true, placeholder: "e.g. 1", modes: ["two-points", "triangle"] },
           { key: "y1", label: "Point A: y", text: true, placeholder: "e.g. 2", modes: ["two-points", "triangle"] },
           { key: "x2", label: "Point B: x", text: true, placeholder: "e.g. 4", modes: ["two-points", "triangle"] },
           { key: "y2", label: "Point B: y", text: true, placeholder: "e.g. 6", modes: ["two-points", "triangle"] },
           { key: "x3", label: "Point C: x", text: true, placeholder: "e.g. 0", modes: ["triangle"] },
           { key: "y3", label: "Point C: y", text: true, placeholder: "e.g. 3", modes: ["triangle"] },
           { key: "px", label: "The point: x", text: true, placeholder: "e.g. 1", modes: ["line"] },
           { key: "py", label: "The point: y", text: true, placeholder: "e.g. 2", modes: ["line"] },
           { key: "how", label: "The gradient is given as", options: [["gradient", "The gradient of the line itself"], ["parallel", "The gradient of a line it is parallel to"],
             ["perpendicular", "The gradient of a line it is perpendicular to"]], modes: ["line"] },
           { key: "m", label: "That gradient", text: true, placeholder: "e.g. 2", modes: ["line"] },
           T0("h", "Centre: x (h)", { modes: ["circle"] }), T0("k", "Centre: y (k)", { modes: ["circle"] }),
           { key: "r", label: "Radius (r)", text: true, placeholder: "e.g. 5", modes: ["circle"] },
           { key: "px", label: "Test a point: x", text: true, optional: true, placeholder: "e.g. 4", modes: ["circle"] },
           { key: "py", label: "Test a point: y", text: true, optional: true, placeholder: "e.g. 2", modes: ["circle"] },
           T0("D", "D (number in front of x)", { modes: ["circle-general"] }), T0("E", "E (number in front of y)", { modes: ["circle-general"] }),
           T0("F", "F (the number on its own)", { modes: ["circle-general"] })]
});

// ---- Graph plotting (custom screen: draw, drag, zoom)
TOPICS.graphing = {
  title: "Graph plotting",
  render: function (root) {
    const card = el("div", "card");
    card.appendChild(el("div", "muted", "Type up to three functions of x, like x^2 - 4, sin(x) or 1/x. Leave the y boxes empty to fit the graph automatically."));
    const f = [1, 2, 3].map(function (n) {
      const i = el("input");
      i.type = "text";
      i.setAttribute("autocomplete", "off");
      i.setAttribute("autocapitalize", "off");
      i.spellcheck = false;
      i.placeholder = n === 1 ? "e.g. x^2 - 4" : n === 2 ? "e.g. 2x + 1 (optional)" : "(optional)";
      card.appendChild(field("y = f" + n + "(x)", i));
      return i;
    });
    const angle = el("select");
    [["deg", "Degrees"], ["rad", "Radians"]].forEach(function (o) { const opt = el("option", "", o[1]); opt.value = o[0]; angle.appendChild(opt); });
    card.appendChild(field("Angles (for sin, cos, tan) are in", angle));
    function box(label, value) {
      const i = el("input");
      i.type = "text";
      i.setAttribute("autocomplete", "off");
      i.value = value;
      return { wrap: field(label, i), input: i };
    }
    const xmin = box("x from", "-10"), xmax = box("to", "10"), ymin = box("y from (optional)", ""), ymax = box("to (optional)", "");
    const r1 = el("div", "row2"), r2 = el("div", "row2");
    r1.appendChild(xmin.wrap); r1.appendChild(xmax.wrap);
    r2.appendChild(ymin.wrap); r2.appendChild(ymax.wrap);
    card.appendChild(r1);
    card.appendChild(r2);
    const btn = el("button", "primary", "Plot the graph");
    btn.type = "button";
    const bar = el("div", "zoombar");
    const err = el("div", "error");
    const host = el("div");
    function small(label, fn) {
      const b = el("button", "small", label);
      b.type = "button";
      b.addEventListener("click", fn);
      bar.appendChild(b);
    }
    card.appendChild(btn);
    card.appendChild(bar);
    card.appendChild(err);
    root.appendChild(card);
    root.appendChild(host);

    let last = null;
    async function plot(save) {
      err.textContent = "";
      const body = { f1: f[0].value, f2: f[1].value, f3: f[2].value, angle: angle.value,
                     xmin: xmin.input.value, xmax: xmax.input.value, ymin: ymin.input.value, ymax: ymax.input.value };
      const r = await api("/api/graph", { method: "POST", body: JSON.stringify(body) });
      if (!r.ok) { err.textContent = r.data.error || "Something went wrong"; clear(host); return; }
      last = r.data.plot;
      renderResult(host, r.data, { title: "Graph", save: save, onRange: setView });
    }
    function setView(v) {
      xmin.input.value = fmtNum(v.xmin); xmax.input.value = fmtNum(v.xmax);
      ymin.input.value = fmtNum(v.ymin); ymax.input.value = fmtNum(v.ymax);
      plot(false);
    }
    function zoom(k) {
      if (!last) return;
      const cx = (last.xmin + last.xmax) / 2, cy = (last.ymin + last.ymax) / 2;
      setView({ xmin: cx - (cx - last.xmin) * k, xmax: cx + (last.xmax - cx) * k, ymin: cy - (cy - last.ymin) * k, ymax: cy + (last.ymax - cy) * k });
    }
    small("Zoom in", function () { zoom(0.6); });
    small("Zoom out", function () { zoom(1.6); });
    small("Reset view", function () { xmin.input.value = "-10"; xmax.input.value = "10"; ymin.input.value = ""; ymax.input.value = ""; plot(false); });
    btn.addEventListener("click", function () { plot(true); });
  }
};

// ------------------------------------------------------------------ screens
function setScreen(title, isHome, nav) {
  titleEl.textContent = title;
  backBtn.classList.toggle("hidden", isHome);
  navHome.classList.toggle("active", nav === "home");
  navHistory.classList.toggle("active", nav === "history");
  window.scrollTo(0, 0);
}

const TKEY = "student_calc_topics_v1";
let installPrompt = null;
let installHost = null;

function isStandalone() {
  return (window.matchMedia && window.matchMedia("(display-mode: standalone)").matches) || window.navigator.standalone === true;
}
function refreshInstall() {
  if (!installHost) return;
  clear(installHost);
  if (isStandalone()) return;
  if (installPrompt) {
    const b = el("button", "small", "Install this app on your phone");
    b.type = "button";
    b.addEventListener("click", async function () {
      installPrompt.prompt();
      try { await installPrompt.userChoice; } catch (e) { /* ignore */ }
      installPrompt = null;
      refreshInstall();
    });
    installHost.appendChild(b);
  } else if (/iphone|ipad|ipod/i.test(navigator.userAgent)) {
    installHost.appendChild(el("div", "muted", "To put this on an iPhone or iPad: tap the Share button, then \"Add to Home Screen\"."));
  }
}
window.addEventListener("beforeinstallprompt", function (e) { e.preventDefault(); installPrompt = e; refreshInstall(); });
window.addEventListener("appinstalled", function () { installPrompt = null; refreshInstall(); });

async function showHome() {
  setScreen("Student Calculator", true, "home");
  clear(view);
  const loading = el("div", "loading", "Loading… if this is the first visit in a while, the server may need up to a minute to wake up.");
  view.appendChild(loading);
  const r = await api("/api/topics", null, 6);
  if (location.hash !== "" && location.hash !== "#/") return;
  clear(view);
  let topics = r.ok ? r.data : null;
  let offline = false;
  if (r.ok) {
    try { localStorage.setItem(TKEY, JSON.stringify(r.data)); } catch (e) { /* optional */ }
  } else if (r.status === 0) {
    try { topics = JSON.parse(localStorage.getItem(TKEY)); offline = !!topics; } catch (e) { topics = null; }
  }
  if (!topics) {
    view.appendChild(el("div", "error", r.data.error || "Could not load the calculators."));
    const retry = el("button", "primary", "Try again");
    retry.type = "button";
    retry.addEventListener("click", showHome);
    view.appendChild(retry);
    return;
  }
  if (offline) view.appendChild(el("div", "offline", "You are offline. The calculators need an internet connection, so reconnect to use them."));
  let group = null;
  let grid = null;
  topics.forEach(function (t) {
    if (t.group !== group) {
      group = t.group;
      view.appendChild(el("h2", "group", group));
      grid = el("div", "grid");
      view.appendChild(grid);
    }
    const live = t.active && TOPICS[t.slug];
    const tile = el(live ? "a" : "div", live ? "tile" : "tile soon");
    if (live) tile.href = "#/t/" + t.slug;
    tile.appendChild(el("b", "", t.title));
    tile.appendChild(el("span", "", t.description));
    grid.appendChild(tile);
  });
  installHost = el("div", "installbar");
  view.appendChild(installHost);
  refreshInstall();
  const about = el("a", "footlink", "About this calculator");
  about.href = "#/about";
  view.appendChild(about);
  const owner = el("a", "footlink", "Owner settings");
  owner.href = "/owner";
  view.appendChild(owner);
}

function showAbout() {
  setScreen("About", false, "home");
  clear(view);
  const card = el("div", "card about");
  [["What is this?", "A calculator for students. Instead of only giving an answer, it shows the working step by step and explains the idea behind it."],
   ["Answer, Working, Learn", "Every result has three tabs. Answer is the result. Working shows each step with your numbers. Learn explains the concept and the formula."],
   ["Typing tips", "Write powers with ^ (for example x^2). Use brackets. You can leave out the multiplication sign, so 2x means 2 times x. Fractions can be typed as 3/4 and mixed numbers as 1 1/2."],
   ["Privacy", "There are no accounts. Your history is saved only on this device, and you can clear it on the History screen."],
   ["Please check", "The methods follow common school conventions. If your teacher uses a different layout or rounding, follow your teacher. Exchange rates are daily reference rates, not what a bank will give you."],
   ["Version", "Student Calculator 1.0"]].forEach(function (s) {
    card.appendChild(el("h3", "", s[0]));
    card.appendChild(el("p", "", s[1]));
  });
  view.appendChild(card);
}

function showTopic(slug) {
  const topic = TOPICS[slug];
  if (!topic) { location.hash = "#/"; return; }
  setScreen(topic.title, false, "home");
  clear(view);
  topic.render(view);
}

function showHistory() {
  setScreen("History", false, "history");
  clear(view);
  const list = loadHistory();
  view.appendChild(el("p", "muted", "Saved on this device only. Nobody else can see it."));
  if (!list.length) {
    view.appendChild(el("div", "loading", "No calculations yet."));
    return;
  }
  const ul = el("ul", "hist");
  list.forEach(function (h) {
    const li = el("li");
    li.appendChild(el("span", "t", h.title + " · " + new Date(h.ts).toLocaleString()));
    li.appendChild(el("div", "", h.summary));
    ul.appendChild(li);
  });
  view.appendChild(ul);
  const b = el("button", "small", "Clear history");
  b.type = "button";
  b.addEventListener("click", function () { clearHistory(); showHistory(); });
  view.appendChild(b);
}

function route() {
  const h = location.hash || "#/";
  if (h.indexOf("#/t/") === 0) showTopic(h.slice(4));
  else if (h === "#/history") showHistory();
  else if (h === "#/about") showAbout();
  else showHome();
}

backBtn.addEventListener("click", function () { location.hash = "#/"; });
window.addEventListener("hashchange", route);
route();

if ("serviceWorker" in navigator && (location.protocol === "https:" || location.hostname === "localhost" || location.hostname === "127.0.0.1")) {
  window.addEventListener("load", function () { navigator.serviceWorker.register("/sw.js").catch(function () { /* optional */ }); });
}
