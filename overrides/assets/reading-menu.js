// Links remain available without JavaScript. On small screens, fold the list under the title.
(() => {
  const sidebar = document.querySelector(".reading-index");
  if (!sidebar) return;
  const button = sidebar.querySelector(".reading-toggle");
  const menu = sidebar.querySelector("#reading-menu");
  const resources = menu.querySelector(".reading-resources");
  const categories = menu.querySelector(".reading-categories");
  const wide = window.matchMedia("(min-width: 960px)");
  const expanded = () => button.getAttribute("aria-expanded") === "true";
  const setExpanded = value => button.setAttribute("aria-expanded", String(value));
  button.hidden = false;
  button.addEventListener("click", () => setExpanded(!expanded()));
  sidebar.addEventListener("keydown", event => {
    if (event.key === "Escape" && wide.matches && categories.open) {
      categories.open = false;
      categories.querySelector("summary").focus();
    }
    if (event.key === "Escape" && !wide.matches && expanded()) {
      setExpanded(false);
      button.focus();
    }
  });
  // The theme's course drawer stays open on in-page links unless explicitly closed.
  const drawer = document.getElementById("__drawer");
  document.addEventListener("click", event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    if (!event.target.closest('.reading-toc a, .md-sidebar--primary a[href^="#"]')) return;
    if (!wide.matches) setExpanded(false);
    if (drawer?.checked) drawer.click();
  });

  const sections = Array.from(menu.querySelectorAll(".reading-toc a"), link => ({
    link,
    heading: document.getElementById(decodeURIComponent(link.hash.slice(1)))
  })).filter(item => item.heading);
  const header = document.querySelector(".md-header");
  const footer = document.querySelector(".md-footer");
  let current;
  let pending = false;
  function update() {
    pending = false;
    const edge = (header?.offsetHeight || 0) + 64;
    let next;
    for (const item of sections) {
      if (item.heading.getBoundingClientRect().top > edge) break;
      next = item.link;
    }
    // A short final section may never reach the top of the viewport.
    if (sections.length && window.scrollY > 0 && window.scrollY + innerHeight >= document.documentElement.scrollHeight - 2) {
      next = sections[sections.length - 1].link;
    }
    const changed = current !== next;
    if (changed) {
      current?.removeAttribute("aria-current");
      current = next;
      current?.setAttribute("aria-current", "location");
    }
    if (!wide.matches) return;
    const bottom = footer?.getBoundingClientRect().top ?? innerHeight;
    const room = bottom < innerHeight || categories.open
      ? Math.floor(Math.min(bottom, innerHeight) - menu.getBoundingClientRect().top - 10) + "px" : "";
    const resized = room !== menu.style.getPropertyValue("--menu-room");
    if (resized) menu.style.setProperty("--menu-room", room);
    if (categories.open || (!changed && !resized) || menu.contains(document.activeElement)) return;
    // Scroll only the sidebar when the highlighted row moves out of view.
    if (!current) {
      menu.scrollTop = 0;
    } else {
      const row = current.getBoundingClientRect();
      const panel = menu.getBoundingClientRect();
      if (row.top < panel.top) menu.scrollTop += row.top - panel.top;
      const lowerEdge = resources?.getBoundingClientRect().top ?? panel.bottom;
      if (row.bottom > lowerEdge) menu.scrollTop += row.bottom - lowerEdge;
    }
  }
  function schedule() {
    if (pending) return;
    pending = true;
    requestAnimationFrame(update);
  }
  window.addEventListener("scroll", schedule, { passive: true });
  categories.addEventListener("toggle", schedule);
  wide.addEventListener("change", () => { categories.open = false; });
  window.addEventListener("resize", schedule);
  new ResizeObserver(schedule).observe(sidebar.parentElement);
  schedule();
})();
