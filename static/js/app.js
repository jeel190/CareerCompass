// CareerCompass Shared Frontend Utilities

function toggleSidebar() {
  const sb = document.getElementById("ccSidebar");
  if (sb) sb.classList.toggle("show");
}

function showToast(message, type = "success") {
  const container = document.getElementById("ccToastContainer");
  if (!container) return;
  const bg =
    type === "danger"
      ? "text-bg-danger"
      : type === "warning"
      ? "text-bg-warning"
      : "text-bg-success";
  const el = document.createElement("div");
  el.className = `toast align-items-center ${bg} border-0 show mb-2`;
  el.setAttribute("role", "alert");
  el.innerHTML = `
    <div class="d-flex">
      <div class="toast-body">${escapeHtml(message)}</div>
      <button type="button" class="btn-close btn-close-white me-2 m-auto" onclick="this.closest('.toast').remove()"></button>
    </div>
  `;
  container.appendChild(el);
  setTimeout(() => el.remove(), 4500);
}

function escapeHtml(str) {
  if (str === null || str === undefined) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

async function apiFetch(url, options = {}) {
  const config = {
    headers: { "Content-Type": "application/json" },
    ...options,
  };
  const res = await fetch(url, config);
  const data = await res.json().catch(() => ({}));
  if (!res.ok || data.success === false) {
    throw new Error(data.error || `Request failed (${res.status})`);
  }
  return data;
}

async function populateStudentSelect(selectId, preselectId = null) {
  const select = document.getElementById(selectId);
  if (!select) return [];
  const res = await apiFetch("/api/students");
  const students = res.students || [];
  select.innerHTML = `<option value="">-- Select Student --</option>`;
  students.forEach((s) => {
    const opt = document.createElement("option");
    opt.value = s.id;
    opt.textContent = `${s.name} (${s.department}${s.is_demo ? " - Demo" : ""})`;
    opt.dataset.role = s.preferred_job_role || "";
    if (preselectId && String(preselectId) === String(s.id)) {
      opt.selected = true;
    }
    select.appendChild(opt);
  });
  return students;
}

function renderModeBadge(isDemoMode, label) {
  if (isDemoMode) {
    return `<span class="badge badge-demo px-3 py-2 rounded-pill"><i class="fa-solid fa-flask me-1"></i>${escapeHtml(label || "DEMO MODE")}</span>`;
  }
  return `<span class="badge badge-ai px-3 py-2 rounded-pill"><i class="fa-solid fa-sparkles me-1"></i>${escapeHtml(label || "Google Gemini AI")}</span>`;
}
