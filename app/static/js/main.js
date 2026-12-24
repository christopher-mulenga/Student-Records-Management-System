(function () {
  "use strict";

  // ── Sidebar toggle (mobile) ────────────────────────────────
  const sidebar = document.getElementById("appSidebar");
  const backdrop = document.getElementById("sidebarBackdrop");
  const toggleBtn = document.getElementById("sidebarToggle");

  function openSidebar() {
    if (!sidebar) return;
    sidebar.classList.add("show");
    if (backdrop) backdrop.hidden = false;
    document.body.style.overflow = "hidden";
  }

  function closeSidebar() {
    if (!sidebar) return;
    sidebar.classList.remove("show");
    if (backdrop) backdrop.hidden = true;
    document.body.style.overflow = "";
  }

  if (toggleBtn) {
    toggleBtn.addEventListener("click", function () {
      if (sidebar.classList.contains("show")) closeSidebar();
      else openSidebar();
    });
  }
  if (backdrop) backdrop.addEventListener("click", closeSidebar);

  // Close sidebar on Escape
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape") closeSidebar();
  });

  // ── Auto-dismiss flash alerts ──────────────────────────────
  document.querySelectorAll("[data-auto-dismiss]").forEach(function (el) {
    const delay = parseInt(el.getAttribute("data-auto-dismiss"), 10);
    if (!isNaN(delay) && delay > 0) {
      setTimeout(function () {
        if (el && el.classList.contains("show")) {
          el.classList.remove("show");
          setTimeout(function () {
            if (el.parentNode) el.parentNode.removeChild(el);
          }, 300);
        }
      }, delay);
    }
  });

  // ── Confirm before submitting delete forms ─────────────────
  document.querySelectorAll("form[data-confirm]").forEach(function (form) {
    form.addEventListener("submit", function (e) {
      const message = form.getAttribute("data-confirm") || "Are you sure?";
      if (!window.confirm(message)) e.preventDefault();
    });
  });
})();
