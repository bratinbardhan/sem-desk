window.refreshSgpaPanel = async function () {
  const host = document.getElementById("gradeGrid");
  const readout = document.getElementById("sgpaReadout");
  const grades = ["", "O", "E", "A", "B", "C", "D", "F"];

  host.innerHTML = subjects.map(s => `
    <div class="grade-row">
      <span><strong>${s.code}</strong> (${s.credits} cr)</span>
      <select data-gid="${s.id}">
        ${grades.map(g => `<option value="${g}" ${s.grade === g ? "selected" : ""}>${g || "--"}</option>`).join("")}
      </select>
    </div>
  `).join("");

  const res = await api("/api/sgpa");
  sumSgpa.textContent = res.sgpa.toFixed(2);
  readout.textContent = res.graded_credits > 0
    ? `SGPA ${res.sgpa.toFixed(2)} across ${res.graded_credits} credits`
    : "Pick expected grades to estimate SGPA";
};

document.getElementById("gradeGrid").addEventListener("change", async (e) => {
  if (!e.target.dataset.gid) return;
  const updated = await api(`/api/subjects/${e.target.dataset.gid}/grade`, {
    method: "PATCH",
    body: JSON.stringify({ grade: e.target.value }),
  });
  subjects = subjects.map(s => (s.id === updated.id ? updated : s));
  await window.refreshSgpaPanel();
});
