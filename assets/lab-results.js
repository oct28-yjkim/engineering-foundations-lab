// Native details stay collapsed unless the reader follows a result link.
(() => {
  for (const panel of document.querySelectorAll("details.lab-result")) {
    const summary = panel.querySelector("summary");
    const title = summary.textContent;
    function update() {
      summary.textContent = title + (panel.open ? " · 접기" : " · 펼치기");
      if (!panel.open) panel.querySelectorAll("audio").forEach(audio => audio.pause());
    }
    update();
    panel.addEventListener("toggle", update);
  }

  function revealResult() {
    let id;
    try {
      id = decodeURIComponent(location.hash.slice(1));
    } catch {
      return;
    }
    const target = document.getElementById(id);
    // Markdown wraps a standalone bookmark such as #rag-results in a paragraph.
    const heading = target?.matches("p > a:only-child:empty")
      ? target.parentElement.nextElementSibling : target;
    const panel = heading?.nextElementSibling;
    if (!panel?.matches("details.lab-result") || panel.open) return;
    panel.open = true;
    heading.scrollIntoView();
  }
  revealResult();
  window.addEventListener("hashchange", revealResult);
  // Following the same link after manually closing the panel fires no hashchange.
  document.addEventListener("click", event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    const link = event.target.closest('a[href^="#"]');
    if (link && link.href === location.href) revealResult();
  });
})();
