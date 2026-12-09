const API = "http://127.0.0.1:5000/api";
const money = new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
  minimumFractionDigits: 2,
});

const form = document.getElementById("form");
const submitBtn = document.getElementById("submit");
const formMsg = document.getElementById("form-msg");

async function request(path, options = {}) {
  const response = await fetch(API + path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (response.status === 204) return null;
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const error = new Error(data.error || "Something went wrong.");
    error.details = data.details || {};
    throw error;
  }
  return data;
}

/* ---------- Rendering ---------- */

function renderSummary(summary) {
  const balance = document.getElementById("balance");
  balance.textContent = money.format(summary.balance);
  balance.classList.toggle("negative", summary.balance < 0);
  document.getElementById("income").textContent = money.format(summary.total_income);
  document.getElementById("expenses").textContent = money.format(summary.total_expenses);
  document.getElementById("warning").hidden = summary.balance >= 0;

  const list = document.getElementById("categories");
  list.replaceChildren();
  const max = Math.max(...summary.expenses_by_category.map((c) => c.total), 0);
  document.getElementById("categories-empty").hidden = summary.expenses_by_category.length > 0;

  for (const { category, total } of summary.expenses_by_category) {
    const li = document.createElement("li");
    const row = document.createElement("div");
    row.className = "row";
    const name = document.createElement("span");
    name.textContent = category;
    const amt = document.createElement("span");
    amt.className = "amt";
    amt.textContent = money.format(total);
    row.append(name, amt);

    const track = document.createElement("div");
    track.className = "track";
    const fill = document.createElement("div");
    fill.className = "fill";
    fill.style.width = `${(total / max) * 100}%`;
    track.append(fill);

    li.append(row, track);
    list.append(li);
  }
}

function renderTransactions(items) {
  const body = document.getElementById("rows");
  body.replaceChildren();
  document.getElementById("rows-empty").hidden = items.length > 0;

  for (const item of items) {
    const tr = document.createElement("tr");
    const cell = (text, className) => {
      const td = document.createElement("td");
      td.textContent = text;
      if (className) td.className = className;
      return td;
    };

    const typeCell = document.createElement("td");
    const tag = document.createElement("span");
    tag.className = `tag ${item.type}`;
    tag.textContent = item.type;
    typeCell.append(tag);

    const del = document.createElement("button");
    del.className = "delete";
    del.type = "button";
    del.textContent = "Delete";
    del.setAttribute("aria-label", `Delete ${item.category} transaction of ${money.format(item.amount)}`);
    del.addEventListener("click", () => removeTransaction(item.id));
    const actionCell = document.createElement("td");
    actionCell.append(del);

    tr.append(
      cell(item.date),
      typeCell,
      cell(item.category),
      cell(money.format(item.amount), "num"),
      cell(item.description || "-"),
      actionCell
    );
    body.append(tr);
  }
}

/* ---------- Data loading ---------- */

async function refresh() {
  try {
    const [transactions, summary] = await Promise.all([
      request("/transactions"),
      request("/summary"),
    ]);
    renderTransactions(transactions);
    renderSummary(summary);
  } catch (err) {
    showMessage("Could not load data. Is the Flask server running?", true);
  }
}

async function removeTransaction(id) {
  if (!window.confirm("Delete this transaction?")) return;
  try {
    await request(`/transactions/${id}`, { method: "DELETE" });
    await refresh();
  } catch (err) {
    showMessage(err.message, true);
  }
}

/* ---------- Form ---------- */

function showMessage(text, isError = false) {
  formMsg.textContent = text;
  formMsg.classList.toggle("error", isError);
}

function showFieldErrors(details = {}) {
  form.querySelectorAll(".err").forEach((el) => {
    const message = details[el.dataset.for] || "";
    el.textContent = message;
    form.elements[el.dataset.for].classList.toggle("invalid", Boolean(message));
  });
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  showFieldErrors();
  showMessage("");

  const data = new FormData(form);
  const payload = {
    type: data.get("type"),
    category: data.get("category"),
    amount: data.get("amount") === "" ? null : Number(data.get("amount")),
    description: data.get("description"),
  };

  submitBtn.disabled = true;
  try {
    const saved = await request("/transactions", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    form.reset();
    showMessage(`${saved.type} of ${money.format(saved.amount)} saved.`);
    await refresh();
  } catch (err) {
    showFieldErrors(err.details);
    showMessage(Object.keys(err.details).length ? "Fix the highlighted fields." : err.message, true);
  } finally {
    submitBtn.disabled = false;
  }
});

refresh();