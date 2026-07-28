const API_BASE = `http://${window.location.hostname}:8000`;
const POLL_INTERVAL_MS = 5000;

const form = document.getElementById("add-form");
const urlInput = document.getElementById("url-input");
const errorMessage = document.getElementById("error-message");
const monitorsBody = document.getElementById("monitors-body");

async function fetchMonitors() {
  try {
    const res = await fetch(`${API_BASE}/monitors`);
    if (!res.ok) throw new Error("Failed to load monitors");
    const monitors = await res.json();
    renderMonitors(monitors);
  } catch (err) {
    console.error(err);
  }
}

function renderMonitors(monitors) {
  if (monitors.length === 0) {
    monitorsBody.innerHTML = `<tr><td colspan="6" class="empty">No monitors yet. Add one above.</td></tr>`;
    return;
  }

  monitorsBody.innerHTML = monitors
    .map((monitor) => {
      const check = monitor.latest_check;
      const badge = !check
        ? `<span class="badge pending">Pending</span>`
        : check.is_up
        ? `<span class="badge up">Up</span>`
        : `<span class="badge down">Down</span>`;
      const statusCode = check?.status_code ?? "-";
      const responseTime = check?.response_time_ms != null ? `${check.response_time_ms} ms` : "-";
      const lastChecked = check?.checked_at ? new Date(check.checked_at + "Z").toLocaleString() : "-";

      return `
        <tr>
          <td>${escapeHtml(monitor.url)}</td>
          <td>${badge}</td>
          <td>${statusCode}</td>
          <td>${responseTime}</td>
          <td>${lastChecked}</td>
          <td><button class="remove-btn" data-id="${monitor.id}">✕</button></td>
        </tr>
      `;
    })
    .join("");

  document.querySelectorAll(".remove-btn").forEach((btn) => {
    btn.addEventListener("click", () => removeMonitor(btn.dataset.id));
  });
}

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str;
  return div.innerHTML;
}

async function removeMonitor(id) {
  await fetch(`${API_BASE}/monitors/${id}`, { method: "DELETE" });
  fetchMonitors();
}

form.addEventListener("submit", async (e) => {
  e.preventDefault();
  errorMessage.textContent = "";
  const url = urlInput.value.trim();

  try {
    const res = await fetch(`${API_BASE}/monitors`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url }),
    });

    if (!res.ok) {
      const body = await res.json().catch(() => ({}));
      throw new Error(body.detail || "Failed to add URL");
    }

    urlInput.value = "";
    fetchMonitors();
  } catch (err) {
    errorMessage.textContent = err.message;
  }
});

fetchMonitors();
setInterval(fetchMonitors, POLL_INTERVAL_MS);
