/* Interactive behaviors for SkillBridge AI Platform */

window.showToast = function (message, variant = "success") {
  const container = document.getElementById("toastContainer");
  if (!container) return;

  const bgClass =
    variant === "danger"
      ? "text-bg-danger"
      : variant === "warning"
      ? "text-bg-warning"
      : variant === "info"
      ? "text-bg-primary"
      : "text-bg-success";

  const toastEl = document.createElement("div");
  toastEl.className = `toast align-items-center ${bgClass} border-0 shadow`;
  toastEl.setAttribute("role", "alert");
  toastEl.innerHTML = `
    <div class="d-flex">
      <div class="toast-body fw-medium small">${message}</div>
      <button type="button" class="btn-close btn-close-white me-2 m-auto" data-bs-dismiss="toast" aria-label="Close"></button>
    </div>
  `;
  container.appendChild(toastEl);
  const toast = new bootstrap.Toast(toastEl, { delay: 2600 });
  toastEl.addEventListener("hidden.bs.toast", () => toastEl.remove());
  toast.show();
};

document.addEventListener("DOMContentLoaded", () => {
  // Mobile sidebar toggle & close on outside click
  const sidebarToggle = document.getElementById("sidebarToggle");
  const sidebar = document.getElementById("appSidebar");
  if (sidebarToggle && sidebar) {
    sidebarToggle.addEventListener("click", (e) => {
      e.stopPropagation();
      sidebar.classList.toggle("open");
    });
    document.addEventListener("click", (e) => {
      if (sidebar.classList.contains("open") && !sidebar.contains(e.target) && !sidebarToggle.contains(e.target)) {
        sidebar.classList.remove("open");
      }
    });
  }

  // Loading indicator on form submissions
  document.querySelectorAll("form[data-loading-text]").forEach((form) => {
    form.addEventListener("submit", () => {
      const btn = form.querySelector("button[type='submit']");
      if (btn && !btn.disabled) {
        const text = form.dataset.loadingText || "Processing...";
        btn.disabled = true;
        btn.innerHTML = `<span class="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>${text}`;
      }
    });
  });

  // Drag & Drop File Upload
  const dropzone = document.getElementById("uploadDropzone");
  const fileInput = document.getElementById("resumeFileInput");
  const fileNameLabel = document.getElementById("selectedFileName");

  if (dropzone && fileInput) {
    dropzone.addEventListener("click", () => fileInput.click());

    fileInput.addEventListener("change", () => {
      if (fileInput.files.length > 0 && fileNameLabel) {
        fileNameLabel.textContent = `Selected: ${fileInput.files[0].name}`;
        fileNameLabel.classList.remove("d-none");
      }
    });

    ["dragenter", "dragover"].forEach((evt) => {
      dropzone.addEventListener(evt, (e) => {
        e.preventDefault();
        dropzone.classList.add("dragover");
      });
    });

    ["dragleave", "drop"].forEach((evt) => {
      dropzone.addEventListener(evt, (e) => {
        e.preventDefault();
        dropzone.classList.remove("dragover");
      });
    });

    dropzone.addEventListener("drop", (e) => {
      const files = e.dataTransfer.files;
      if (files.length > 0) {
        fileInput.files = files;
        if (fileNameLabel) {
          fileNameLabel.textContent = `Selected: ${files[0].name}`;
          fileNameLabel.classList.remove("d-none");
        }
      }
    });
  }

  // Edit Skill Modal prefill
  const editSkillModal = document.getElementById("editSkillModal");
  if (editSkillModal) {
    editSkillModal.addEventListener("show.bs.modal", (event) => {
      const button = event.relatedTarget;
      if (!button) return;
      const skillName = button.getAttribute("data-skill-name") || "";
      const oldInput = document.getElementById("editOldSkillName");
      const newInput = document.getElementById("editNewSkillName");
      if (oldInput) oldInput.value = skillName;
      if (newInput) {
        newInput.value = skillName;
        setTimeout(() => newInput.focus(), 200);
      }
    });
  }

  // Interactive Roadmap Checkboxes (persisted via Flask API)
  const roadmapCheckboxes = document.querySelectorAll(".roadmap-toggle-checkbox");
  roadmapCheckboxes.forEach((checkbox) => {
    checkbox.addEventListener("change", async () => {
      const itemId = checkbox.dataset.itemId;
      const isCompleted = checkbox.checked;
      const card = checkbox.closest(".roadmap-task-card");

      checkbox.disabled = true;
      try {
        const res = await fetch(`/api/roadmap/${itemId}/toggle`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ is_completed: isCompleted }),
        });
        if (!res.ok) throw new Error("Failed to save progress");
        const data = await res.json();

        if (card) {
          card.classList.toggle("completed", isCompleted);
        }

        const overallPctEl = document.getElementById("roadmapOverallPct");
        const overallBarEl = document.getElementById("roadmapOverallBar");
        const completedCountEl = document.getElementById("roadmapCompletedCount");
        const completedHoursEl = document.getElementById("roadmapCompletedHours");

        if (data.summary) {
          if (overallPctEl) overallPctEl.textContent = `${data.summary.progress_percentage}%`;
          if (overallBarEl) overallBarEl.style.width = `${data.summary.progress_percentage}%`;
          if (completedCountEl) {
            completedCountEl.textContent = `${data.summary.completed_tasks} / ${data.summary.total_tasks} tasks completed`;
          }
          if (completedHoursEl) {
            completedHoursEl.textContent = `${data.summary.completed_hours} / ${data.summary.total_hours} hrs`;
          }

          Object.entries(data.summary.stages || {}).forEach(([stageName, st]) => {
            const safeKey = stageName.replace(/[^a-zA-Z0-9]/g, "_");
            const stageBadge = document.getElementById(`stage_pct_${safeKey}`);
            if (stageBadge) {
              stageBadge.textContent = `${st.completed}/${st.total} tasks (${st.percentage}%) • ${st.completed_hours}/${st.hours} hrs`;
            }
          });
        }

        window.showToast(
          isCompleted ? "Task marked complete and saved!" : "Task marked pending and saved.",
          isCompleted ? "success" : "info"
        );
      } catch (err) {
        checkbox.checked = !isCompleted;
        window.showToast("Could not update task progress. Please try again.", "danger");
      } finally {
        checkbox.disabled = false;
      }
    });
  });

  // Course Recommendation Filtering (Priority, Platform, Pricing)
  const priorityFilter = document.getElementById("filterPriority");
  const platformFilter = document.getElementById("filterPlatform");
  const pricingFilter = document.getElementById("filterPricing");
  const recRows = document.querySelectorAll(".rec-item-row");
  const emptyFilterMsg = document.getElementById("emptyCourseFilterMsg");

  function applyRecommendationFilters() {
    const pVal = priorityFilter ? priorityFilter.value : "All";
    const plVal = platformFilter ? platformFilter.value : "All";
    const prVal = pricingFilter ? pricingFilter.value : "All";

    let visibleCount = 0;
    recRows.forEach((row) => {
      const rowP = row.dataset.priority;
      const rowPl = row.dataset.platform;
      const rowPr = row.dataset.pricing || "";
      const showP = pVal === "All" || rowP === pVal;
      const showPl = plVal === "All" || rowPl === plVal;
      const showPr =
        prVal === "All" ||
        (prVal === "Free" && rowPr.toLowerCase().includes("free")) ||
        (prVal === "Paid" && rowPr === "Paid");
      const visible = showP && showPl && showPr;
      row.classList.toggle("d-none", !visible);
      if (visible) visibleCount += 1;
    });

    if (emptyFilterMsg) {
      emptyFilterMsg.classList.toggle("d-none", visibleCount > 0 || recRows.length === 0);
    }
  }

  if (priorityFilter) priorityFilter.addEventListener("change", applyRecommendationFilters);
  if (platformFilter) platformFilter.addEventListener("change", applyRecommendationFilters);
  if (pricingFilter) pricingFilter.addEventListener("change", applyRecommendationFilters);
});
