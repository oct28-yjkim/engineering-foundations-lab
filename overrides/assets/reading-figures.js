// Material replaces each Mermaid source block asynchronously, including on theme changes.
(() => {
  const pictures = document.querySelectorAll(".reading-figure");
  const sizes = new WeakMap();
  const resize = new ResizeObserver(entries => {
    for (const { target } of entries) sizes.get(target)?.();
  });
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
    new MutationObserver(mount).observe(frame, { childList: true });
    mount();
  }
})();
