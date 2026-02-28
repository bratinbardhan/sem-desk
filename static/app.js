const gridEl = document.getElementById("subjectGrid");
const sumAtt = document.getElementById("sumAtt");
const sumSub = document.getElementById("sumSub");
const sumSgpa = document.getElementById("sumSgpa");

let subjects = [];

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
  if (!subjects.length) {
    gridEl.innerHTML = `<p style="color:#6c675e">No subjects added yet.</p>`;
    return;
  }
  gridEl.innerHTML = subjects.map(s => `
    <article class="card" data-id="${s.id}">
      <div class="card-top">
        <strong>${s.code}</strong>
        <span class="pill ${s.band}">${s.pct}%</span>
      </div>
      <div class="sub-name">${s.name} <small>(${s.credits} cr)</small></div>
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
    } else if (btn.dataset.del) {
      if (!confirm("Delete this subject and its syllabus units?")) return;
      await api(`/api/subjects/${btn.dataset.del}`, { method: "DELETE" });
      await loadSubjects();
    }
  } catch (err) {
    alert(err.message);
  }
});
