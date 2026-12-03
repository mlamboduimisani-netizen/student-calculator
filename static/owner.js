const msg = document.getElementById("msg");

async function load() {
  try {
    const res = await fetch("/api/settings");
    const data = await res.json();
    if (!res.ok) { msg.textContent = data.error || "Could not load the current settings."; return; }
    document.getElementById("vatRate").value = data.vat_rate;
    document.getElementById("symbol").value = data.currency_symbol;
    document.getElementById("home").value = data.home_currency;
  } catch (e) {
    msg.textContent = "Cannot reach the server.";
  }
}

document.getElementById("saveBtn").addEventListener("click", async function () {
  msg.className = "error";
  msg.textContent = "";
  try {
    const res = await fetch("/api/owner/settings", {
      method: "PUT",
      headers: { "Content-Type": "application/json", "X-Owner-Passcode": document.getElementById("passcode").value },
      body: JSON.stringify({
        vat_rate: document.getElementById("vatRate").value,
        currency_symbol: document.getElementById("symbol").value,
        home_currency: document.getElementById("home").value
      })
    });
    const data = await res.json();
    if (!res.ok) { msg.textContent = data.error || "Could not save."; return; }
    msg.className = "ok";
    msg.textContent = "Saved. Default VAT rate is now " + data.vat_rate + "%, home currency " + data.home_currency + ".";
  } catch (e) {
    msg.textContent = "Cannot reach the server.";
  }
});

load();
