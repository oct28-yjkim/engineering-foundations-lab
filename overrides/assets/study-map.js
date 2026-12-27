// 지명과 링크는 원래 학습표에서 읽고, 원화 위에는 클릭할 영역만 겹친다.
(() => {
  const map = document.getElementById("study-map");
  const image = map?.querySelector("img");
  if (!image) return;
  const positions = JSON.parse(document.currentScript.dataset.places);
  const root = new URL("../", document.baseURI);
  const keyOf = link => new URL(link.href).pathname.slice(root.pathname.length).replace(/\/$/, "");
  const headings = [...map.parentNode.querySelectorAll("h3 > a:first-child[href]")];
  const routes = [...map.parentNode.querySelectorAll("table tbody tr")].flatMap(row => {
    const entry = row.cells[0]?.querySelector("a");
    const first = row.cells[1]?.querySelector("a");
    if (!entry || !first) return [];
    const key = keyOf(entry).replace(/\/(learning-path|environment)$/, "");
    return [{key, entry, first}];
  });
  if (!routes.length) return;

  const make = (tag, cls, text) => {
    const el = document.createElement(tag);
    if (cls) el.className = cls;
    if (text) el.textContent = text;
    return el;
  };
  const tools = make("div", "atlas-tools");
  const picker = make("select");
  picker.setAttribute("aria-label", "분야와 과정으로 지도에서 찾기");
  picker.add(new Option("전체 지도", ""));
  const zoom = make("button", "atlas-zoom", "지도 확대");
  zoom.type = "button";
  zoom.setAttribute("aria-pressed", "false");
  tools.append(make("span", "", "번호나 지명을 누르면 과정이 열립니다."), picker, zoom);

  const stage = make("div", "atlas-stage");
  const viewport = make("div", "atlas-scroll");
  const sheet = make("div", "atlas-sheet");
  const panel = make("section", "atlas-panel");
  panel.id = "atlas-courses";
  panel.setAttribute("aria-labelledby", "atlas-heading");
  panel.hidden = true;
  const places = new Map();
  positions.forEach(([key, [x, y, width, smallX, smallY]], i) => {
    const heading = headings.find(a => keyOf(a).split("/")[0] === key);
    const courses = routes.filter(route => route.key.startsWith(key + "/"));
    if (!heading || !courses.length) return;
    const title = String(i + 1).padStart(2, "0") + " " +
      (key === "job-interview" ? "면접 준비" : heading.textContent);
    const pin = make("button", "atlas-pin");
    pin.type = "button";
    pin.setAttribute("aria-label", title);
    pin.setAttribute("aria-controls", panel.id);
    pin.setAttribute("aria-expanded", "false");
    pin.append(make("span", "", title.slice(0, 2)));
    // The original artwork has 19 printed names. Keep its numbering intact.
    if (key === "platform-engineering") {
      pin.append(make("b", "atlas-caption", title));
    }
    pin.style.setProperty("--x", x / 1536 * 100 + "%");
    pin.style.setProperty("--y", y / 1024 * 100 + "%");
    pin.style.setProperty("--width", width / 1536 * 100 + "%");
    pin.style.setProperty("--small-x", smallX / 1536 * 100 + "%");
    pin.style.setProperty("--small-y", smallY / 1024 * 100 + "%");
    pin.addEventListener("click", () => show(active?.key === key ? "" : key, true));
    sheet.append(pin);
    const options = make("optgroup");
    options.label = title;
    options.append(new Option(title + " 전체", key));
    for (const {key, entry} of courses) options.append(new Option(entry.textContent, key));
    picker.append(options);
    places.set(key, {key, title, heading, pin, courses, x, y});
  });
  if (!places.size) return;
  sheet.prepend(image);
  viewport.append(sheet);
  stage.append(viewport, panel);
  map.replaceChildren(tools, stage);

  let active;
  function center() {
    const {x, y} = active || {x: 768, y: 512};
    viewport.scrollLeft = sheet.offsetWidth * x / 1536 - viewport.clientWidth / 2;
    viewport.scrollTop = sheet.offsetHeight * y / 1024 - viewport.clientHeight / 2;
  }

  function close() {
    const pin = active?.pin;
    show("");
    pin?.focus({preventScroll: true});
  }

  function show(key, moveFocus = false, updateURL = true) {
    active?.pin.setAttribute("aria-expanded", "false");
    active = places.get(key.split("/")[0]);
    panel.hidden = !active;
    panel.replaceChildren();
    // 중첩된 vLLM/GPT-2, Kubeflow/LLM 과정은 더 구체적인 경로가 우선이다.
    const current = active?.courses.filter(r => key === r.key || key.startsWith(r.key + "/"))
      .sort((a, b) => b.key.length - a.key.length)[0];
    picker.value = current?.key || active?.key || "";
    if (updateURL && location.protocol !== "file:") {
      const url = new URL(location.href);
      if (active) url.searchParams.set("at", picker.value);
      else url.searchParams.delete("at");
      url.hash = "study-map";
      history.replaceState(history.state, "", url);
    }
    if (!active) return;
    const {title, heading, pin, courses, x} = active;
    pin.setAttribute("aria-expanded", "true");
    panel.classList.toggle("atlas-left", x > 768);
    const headingLink = heading.cloneNode(false);
    headingLink.id = "atlas-heading";
    headingLink.textContent = title;
    const dismiss = make("button", "atlas-close", "×");
    dismiss.type = "button";
    dismiss.setAttribute("aria-label", "과정 목록 닫기");
    dismiss.addEventListener("click", close);
    const head = make("div", "atlas-title");
    head.append(headingLink, dismiss);
    panel.append(head);
    for (const course of courses) {
      const row = make("div", "atlas-course");
      const entry = course.entry.cloneNode(true);
      const first = course.first.cloneNode(false);
      first.textContent = "첫 글 ↗";
      first.title = course.first.textContent;
      first.setAttribute("aria-label", entry.textContent + " 첫 글 · " + first.title);
      row.append(entry, first);
      if (course === current) {
        entry.setAttribute("aria-current", "location");
        row.prepend(make("span", "", "현재 위치"));
      }
      panel.append(row);
    }
    if (map.classList.contains("atlas-enlarged")) center();
    if (moveFocus) dismiss.focus({preventScroll: true});
    if (moveFocus && panel.getBoundingClientRect().top > innerHeight - 110) {
      panel.scrollIntoView({block: "nearest"});
    }
  }
  picker.addEventListener("change", () => show(picker.value));
  zoom.addEventListener("click", () => {
    const enlarged = map.classList.toggle("atlas-enlarged");
    zoom.setAttribute("aria-pressed", String(enlarged));
    zoom.textContent = enlarged ? "원래 크기" : "지도 확대";
    center();
  });
  image.addEventListener("click", () => show(""));
  map.addEventListener("keydown", event => {
    if (event.key === "Escape" && active) close();
  });
  show(new URLSearchParams(location.search).get("at") || "", false, false);
})();
