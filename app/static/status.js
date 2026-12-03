const databaseStatus = document.querySelector("#database-status");
const databaseDetail = document.querySelector("#database-detail");
const refreshButton = document.querySelector("#refresh-status");

async function refreshDatabaseStatus() {
  databaseStatus.innerHTML = '<span class="status-dot pending" aria-hidden="true"></span> CHECKING';
  databaseDetail.textContent = "Checking database connection…";

  try {
    const response = await fetch("/health", { cache: "no-store" });
    const result = await response.json();

    if (response.ok && result.status === "healthy") {
      databaseStatus.innerHTML = '<span class="status-dot good" aria-hidden="true"></span> ONLINE';
      databaseDetail.textContent = "Database connection is healthy";
      return;
    }

    databaseStatus.innerHTML = '<span class="status-dot bad" aria-hidden="true"></span> OFFLINE';
    databaseDetail.textContent = "The app is live, but the database check failed";
  } catch (_error) {
    databaseStatus.innerHTML = '<span class="status-dot bad" aria-hidden="true"></span> UNREACHABLE';
    databaseDetail.textContent = "Could not reach the health endpoint";
  }
}

refreshButton.addEventListener("click", refreshDatabaseStatus);
refreshDatabaseStatus();
window.setInterval(refreshDatabaseStatus, 30_000);
