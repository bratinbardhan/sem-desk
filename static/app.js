const gridEl = document.getElementById("subjectGrid");
const sumAtt = document.getElementById("sumAtt");
const sumSub = document.getElementById("sumSub");
const sumSgpa = document.getElementById("sumSgpa");

let subjects = [];
function esc(v) { return String(v).replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;","\"":"&quot;"}[c])); }

async function api(url, opts = {}) {
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...opts,
  });
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || "Request failed");
  return data;
}

function renderSummary() {
  sumSub.textContent = String(subjects.length);
  const att = subjects.reduce((acc, s) => acc + s.attended, 0);
  const tot = subjects.reduce((acc, s) => acc + s.total_classes, 0);
  sumAtt.textContent = tot > 0 ? `${((att / tot) * 100).toFixed(1)}%` : "100%";
}

function renderSubjects() {
  const q = (document.getElementById("subSearch")?.value || "").trim().toLowerCase();
  const shown = subjects.filter(s => !q || s.code.toLowerCase().includes(q) || s.name.toLowerCase().includes(q));
  if (!shown.length) {
    gridEl.innerHTML = `<p style="color:#6c675e">No subjects added yet.</p>`;
    return;
  }
  gridEl.innerHTML = shown.map(s => `
    <article class="card" data-id="${s.id}">
      <div class="card-top">
        <strong>${esc(s.code)}</strong>
        <span class="pill ${s.band}">${s.pct}%</span>
      </div>
      <div class="sub-name">${esc(s.name)} <small>(${s.credits} cr)</small></div>
      <div class="bar-track"><div class="bar-fill ${s.band}" style="width:${Math.min(100, s.pct)}%"></div></div>
      <small class="hint">${s.attended}/${s.total_classes} classes &middot; ${s.hint}</small>
      <div class="card-actions">
        <div>
          <button type="button" data-att="1" data-id="${s.id}">+Present</button>
          <button type="button" data-att="0" data-id="${s.id}">+Absent</button>
          <button type="button" data-undo="${s.id}" title="Undo last">Undo</button>
        </div>
        <div>
          <button type="button" data-units="${s.id}">Syllabus</button>
          <button type="button" data-del="${s.id}" title="Delete">x</button>
        </div>
      </div>
    </article>
  `).join("");
}

async function loadSubjects() {
  subjects = await api("/api/subjects");
  renderSummary();
  renderSubjects();
  if (window.refreshSgpaPanel) window.refreshSgpaPanel();
}

loadSubjects();

document.getElementById("addSubjectForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const payload = {
    code: document.getElementById("subCode").value.trim(),
    name: document.getElementById("subName").value.trim(),
    credits: parseFloat(document.getElementById("subCredits").value),
  };
  try {
    await api("/api/subjects", { method: "POST", body: JSON.stringify(payload) });
    e.target.reset();
    document.getElementById("subCredits").value = "3";
    await loadSubjects();
  } catch (err) {
    alert(err.message);
  }
});

gridEl.addEventListener("click", async (e) => {
  const btn = e.target.closest("button");
  if (!btn) return;
  try {
    if (btn.dataset.att !== undefined) {
      const updated = await api(`/api/subjects/${btn.dataset.id}/attend`, {
        method: "POST",
        body: JSON.stringify({ present: btn.dataset.att === "1" }),
      });
      subjects = subjects.map(s => (s.id === updated.id ? updated : s));
      renderSummary();
      renderSubjects();
    } else if (btn.dataset.undo) {
      const updated = await api(`/api/subjects/${btn.dataset.undo}/undo`, { method: "POST" });
      subjects = subjects.map(s => (s.id === updated.id ? updated : s));
      renderSummary();
      renderSubjects();
    } else if (btn.dataset.units) {
      openUnitDrawer(Number(btn.dataset.units));
    } else if (btn.dataset.del) {
      if (!confirm("Delete this subject and its syllabus units?")) return;
      await api(`/api/subjects/${btn.dataset.del}`, { method: "DELETE" });
      await loadSubjects();
    }
  } catch (err) {
    alert(err.message);
  }
});

const drawer = document.getElementById("unitDrawer");
const drawerTitle = document.getElementById("drawerTitle");
const drawerProg = document.getElementById("drawerProg");
const unitList = document.getElementById("unitList");
let drawerSubId = null;

async function openUnitDrawer(subId) {
  drawerSubId = subId;
  const sub = subjects.find(s => s.id === subId);
  drawerTitle.textContent = sub ? `${sub.code} — Syllabus` : "Syllabus";
  drawer.classList.remove("hidden");
  await refreshUnits();
}

async function refreshUnits() {
  if (!drawerSubId) return;
  const units = await api(`/api/subjects/${drawerSubId}/units`);
  const done = units.filter(u => u.done).length;
  drawerProg.textContent = units.length ? `${done} of ${units.length} units completed` : "No units added yet.";
  unitList.innerHTML = units.map(u => `
    <li class="${u.done ? "done" : ""}">
      <label>
        <input type="checkbox" data-utog="${u.id}" ${u.done ? "checked" : ""}>
        <span>${esc(u.title)}</span>
      </label>
      <button type="button" data-udel="${u.id}">x</button>
    </li>
  `).join("");
}

document.getElementById("closeDrawer").onclick = () => drawer.classList.add("hidden");

document.getElementById("addUnitForm").onsubmit = async (e) => {
  e.preventDefault();
  const inp = document.getElementById("unitTitle");
  if (!inp.value.trim() || !drawerSubId) return;
  await api(`/api/subjects/${drawerSubId}/units`, {
    method: "POST",
    body: JSON.stringify({ title: inp.value.trim() }),
  });
  inp.value = "";
  await refreshUnits();
};

unitList.addEventListener("click", async (e) => {
  if (e.target.dataset.utog) {
    await api(`/api/units/${e.target.dataset.utog}`, { method: "PATCH" });
    await refreshUnits();
  } else if (e.target.dataset.udel) {
    await api(`/api/units/${e.target.dataset.udel}`, { method: "DELETE" });
    await refreshUnits();
  }
});

document.getElementById("subSearch").addEventListener("input", renderSubjects);

document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") drawer.classList.add("hidden");
  if (e.key === "/" && !["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement.tagName)) {
    e.preventDefault();
    document.getElementById("subSearch").focus();
  }
});
