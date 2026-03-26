(function () {
  const form = document.getElementById("dlForm");
  const listEl = document.getElementById("dlList");
  const filterBar = document.getElementById("dlFilter");
  let rows = [];
  let filter = "all";

  function todayIso() { return new Date().toISOString().slice(0, 10); }

  function render() {
    const shown = rows.filter(r =>
      filter === "all" || (filter === "open" && !r.done) || (filter === "done" && r.done)
    );
    if (!shown.length) {
      listEl.innerHTML = `<li class="hint">No deadlines in this view.</li>`;
      return;
    }
    const today = todayIso();
    listEl.innerHTML = shown.map(r => {
      const overdue = !r.done && r.due_date < today;
      return `
        <li class="${r.done ? "done" : ""} ${overdue ? "overdue" : ""}">
          <label>
            <input type="checkbox" data-dltog="${r.id}" ${r.done ? "checked" : ""}>
            <span><strong>${esc(r.subject_code)}</strong> &middot; ${esc(r.title)}</span>
          </label>
          <span>
            <small>${r.due_date}${overdue ? " (overdue)" : ""}</small>
            <button type="button" data-dldel="${r.id}">x</button>
          </span>
        </li>
      `;
    }).join("");
  }

  async function load() {
    rows = await api("/api/deadlines");
    render();
  }

  form.onsubmit = async (e) => {
    e.preventDefault();
    await api("/api/deadlines", {
      method: "POST",
      body: JSON.stringify({
        subject_code: document.getElementById("dlSub").value.trim() || "GEN",
        title: document.getElementById("dlTitle").value.trim(),
        due_date: document.getElementById("dlDate").value,
      }),
    });
    document.getElementById("dlTitle").value = "";
    await load();
  };

  listEl.onclick = async (e) => {
    if (e.target.dataset.dltog) {
      await api(`/api/deadlines/${e.target.dataset.dltog}`, { method: "PATCH" });
      await load();
    } else if (e.target.dataset.dldel) {
      await api(`/api/deadlines/${e.target.dataset.dldel}`, { method: "DELETE" });
      await load();
    }
  };

  filterBar.onclick = (e) => {
    const b = e.target.closest("button[data-f]");
    if (!b) return;
    filter = b.dataset.f;
    filterBar.querySelectorAll("button").forEach(x => x.classList.toggle("active", x === b));
    render();
  };

  load();
})();
