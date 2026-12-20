// Material replaces each Mermaid source block asynchronously, including on theme changes.
(() => {
  const sizes = new WeakMap();
  const resize = new ResizeObserver(entries => {
    for (const { target } of entries) sizes.get(target)?.();
  });
  const maxHeight = 520;
  const maxRows = 3;
  // With scripting disabled every route remains visible in source order.
  for (const view of document.querySelectorAll(".diagram-view")) {
    const controls = view.querySelector(".dv-controls");
    if (!controls) continue;
    const frame = view.querySelector(".dv-frame");
    const parts = view.querySelectorAll(".dv-part");
    const [previous, next] = controls.querySelectorAll("button");
    const count = controls.querySelector("span");
    let current = 0;
    function show(index) {
      controls.hidden = false;
      current = Math.max(0, Math.min(index, parts.length - 1));
      parts.forEach((part, i) => { part.hidden = i !== current; });
      count.textContent = (current + 1) + " / " + parts.length;
      previous.disabled = current === 0;
      next.disabled = current === parts.length - 1;
    }
    previous.addEventListener("click", () => show(current - 1));
    next.addEventListener("click", () => show(current + 1));
    controls.addEventListener("keydown", event => {
      if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") return;
      event.preventDefault();
      show(current + (event.key === "ArrowLeft" ? -1 : 1));
      (next.disabled ? previous : next).focus({ preventScroll: true });
    });
    // Count top-level graph routes, not the branches or nested boxes inside them.
    // Sequences already group related messages. Keep their condition boundaries.
    const routes = frame.querySelectorAll(".dv-part > :is(.dv-chain, .dv-fork, .dv-group, .dv-box)");
    if (parts.length > maxRows || routes.length > maxRows || frame.querySelector(".dv-condition")) {
      show(0);
      continue;
    }

    const blocks = frame.querySelectorAll(".dv-box, .dv-branch, .dv-link, .dv-chain, .dv-group, .dv-exchange");
    let width;
    function layout() {
      width = frame.getBoundingClientRect().width;
      if (!width) return;
      // Measure the actual stacked layout, including title, wrapping and separators.
      controls.hidden = true;
      parts.forEach(part => { part.hidden = false; });
      if (frame.offsetHeight > maxHeight || frame.scrollWidth > frame.clientWidth + 1 ||
          Array.from(blocks).some(block => block.scrollWidth > block.clientWidth + 2)) {
        show(current);
      }
    }
    // Changing pages changes the height too. Only width changes require reflow.
    sizes.set(frame, () => {
      if (frame.getBoundingClientRect().width !== width) layout();
    });
    resize.observe(frame);
    layout();
    document.fonts.ready.then(layout);
  }
  const pictures = document.querySelectorAll(".reading-figure");
  for (const frame of pictures) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "figure-view";
    button.hidden = true;
    frame.prepend(button);
    let full = false;
    function mount() {
      const picture = frame.querySelector("div.mermaid");
      if (!picture) return;
      // The SVG is inside the theme's shadow tree. Measure the scroll area instead.
      let natural;
      let previousWidth;
      const layout = () => {
        const width = frame.clientWidth;
        if (!width) return;
        if (previousWidth !== width) {
          picture.style.zoom = "";
          natural = picture.scrollWidth;
          previousWidth = width;
        }
        const fit = Math.min(1, width / natural);
        const wide = fit < 0.76;
        picture.style.zoom = wide && full ? fit : Math.max(0.76, fit);
        button.hidden = !wide;
        button.textContent = full ? "크게 보기" : "전체 보기";
        if (wide && !full) {
          picture.tabIndex = 0;
          picture.setAttribute("role", "region");
          picture.setAttribute("aria-label", "그림을 좌우로 스크롤할 수 있습니다");
        } else {
          picture.removeAttribute("tabindex");
          picture.removeAttribute("role");
          picture.removeAttribute("aria-label");
        }
      };
      button.onclick = () => {
        full = !full;
        picture.scrollLeft = 0;
        layout();
      };
      sizes.set(frame, layout);
      resize.observe(frame);
      layout();
    }
    frame.closest("details")?.addEventListener("toggle", mount);
    new MutationObserver(mount).observe(frame, { childList: true });
    mount();
  }
})();
