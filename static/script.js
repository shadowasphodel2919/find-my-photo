// static/script.js
const saEmailEl = document.getElementById("sa-email");
const statTotal = document.getElementById("stat-total");
const statLast = document.getElementById("stat-last");
const statNew = document.getElementById("stat-new");
const fileInput = document.getElementById("file-input");
const searchBtn = document.getElementById("search-btn");
const reindexBtn = document.getElementById("reindex-btn");
const folderInput = document.getElementById("folder-id");
const resultsEl = document.getElementById("results");
const progress = document.getElementById("progress");
const progressBar = document.getElementById("progress-bar");
const uploadHint = document.getElementById("upload-hint");

// show service account email (fast)
fetch("/api/stats").then(r => r.json()).then(stats => {
  // if service email is returned via reindex start, we'll show stat; else show placeholder
  statTotal.textContent = stats.total_indexed || 0;
  statLast.textContent = stats.last_index_time || "—";
  statNew.textContent = stats.new_images_last_run || 0;
});

// fetch the service account email from reindex call by making a dummy request? 
// Instead show known instruction (hard-coded)
saEmailEl.textContent = "python-face-api-v2@ultimate-vigil-390314.iam.gserviceaccount.com";

// file selection UI
fileInput.addEventListener("change", () => {
  uploadHint.textContent = fileInput.files[0].name;
});

// search
searchBtn.addEventListener("click", async () => {
  if (!fileInput.files.length) { alert("Please upload a photo to search with."); return; }
  const form = new FormData();
  form.append("file", fileInput.files[0]);

  progress.classList.remove("hidden");
  progressBar.style.width = "20%";

  const res = await fetch("/api/search", { method: "POST", body: form });
  progressBar.style.width = "60%";
  const json = await res.json();
  progressBar.style.width = "100%";
  setTimeout(()=>{ progress.classList.add("hidden"); progressBar.style.width = "0%"; }, 400);

  if (json.matches && json.matches.length) {
    renderResults(json.matches);
  } else {
    resultsEl.innerHTML = "<div style='padding:14px;color:#666'>No matches found.</div>";
  }
});

// reindex trigger
reindexBtn.addEventListener("click", async () => {
  const folderId = folderInput.value.trim();
  if (!folderId) { alert("Enter folder ID (must be shared with service account)"); return; }
  reindexBtn.disabled = true;
  reindexBtn.textContent = "Starting...";
  const form = new FormData();
  form.append("folder_id", folderId);
  const res = await fetch("/api/reindex", { method: "POST", body: form });
  const j = await res.json();
  alert("Reindex started. Service account: " + j.service_account_email);
  reindexBtn.disabled = false;
  reindexBtn.textContent = "Re-index folder";
});

// render results
function renderResults(matches) {
  resultsEl.innerHTML = "";
  for (const m of matches) {
    const col = document.createElement("div");
    col.className = "card";
    const imgWrap = document.createElement("div");
    imgWrap.className = "card-image";
    const img = document.createElement("img");

    // If we have a drive link in metadata, show it via Drive view link
    const meta = m.metadata || {};
    if (meta.drive_id) {
      img.src = `https://drive.google.com/uc?export=view&id=${meta.drive_id}`;
    } else if (meta.path) {
      img.src = `/static/${meta.path}`;
    } else {
      img.src = "";
    }
    imgWrap.appendChild(img);

    const caption = document.createElement("div");
    caption.style.padding = "8px";
    caption.innerHTML = `<div style="font-weight:600">${meta.name || "Unknown"}</div>
                         <div style="color:#6b7280;font-size:13px">Similarity: ${(m.similarity*100).toFixed(2)}%</div>`;

    col.appendChild(imgWrap);
    col.appendChild(caption);
    resultsEl.appendChild(col);
  }
}
