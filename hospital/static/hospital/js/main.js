document.addEventListener("DOMContentLoaded", function () {
  const menuButton = document.getElementById("mobile-menu-button");
  const sidebar =
    document.getElementById("patient-sidebar") ||
    document.getElementById("doctor-sidebar");
  const sidebarOverlay = document.getElementById("sidebar-overlay");

  if (!menuButton || !sidebar || !sidebarOverlay) {
    return;
  }

  function closeMobileMenu() {
    sidebar.classList.remove("sidebar-open");
    sidebarOverlay.classList.remove("overlay-visible");
    menuButton.setAttribute("aria-expanded", "false");
  }

  menuButton.addEventListener("click", function () {
    const isOpen = sidebar.classList.toggle("sidebar-open");
    sidebarOverlay.classList.toggle("overlay-visible", isOpen);
    menuButton.setAttribute("aria-expanded", String(isOpen));
  });

  sidebarOverlay.addEventListener("click", closeMobileMenu);
});
