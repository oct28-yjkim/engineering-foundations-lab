// Keep a plain list of external anchors available even without JavaScript.
(() => {
  const library = document.getElementById("reference-library");
  if (!library) return;
  const form = library.querySelector("form");
  // Material reserves the q parameter for its global search dialog.
  const { term: q, area, course, sort } = form.elements;
  const kinds = form.querySelectorAll(".ref-kinds button");
  const list = library.querySelector(".ref-list");
  const pager = library.querySelector(".ref-pager");
  const [prev, next] = pager.querySelectorAll("button");
  const sources = JSON.parse(library.querySelector("#ref-sources").textContent);
  const collator = new Intl.Collator("ko", { numeric: true, sensitivity: "base" });
  const normal = text => text.normalize("NFC").toLowerCase();
  // 과정명이 영문인 경우에도 한글로 검색할 수 있게 한다.
  const aliases = new Map(Object.entries({
    "카프카": "kafka", "나츠": "nats", "스파크": "spark", "하둡": "hadoop",
    "포스트그레스": "postgres", "포스트그레sql": "postgresql", "마이에스큐엘": "mysql",
    "클릭하우스": "clickhouse", "덕디비": "duckdb", "오픈서치": "opensearch",
    "테라폼": "terraform", "도커": "docker", "쿠버네티스": "kubernetes",
    "리눅스": "linux", "깃허브": "github", "유튜브": "youtube", "파이썬": "python",
    "파이토치": "pytorch", "그라파나": "grafana", "프로메테우스": "prometheus"
  }));
  const rows = Array.from(list.children, item => {
    const refs = item.dataset.sources.split(" ").map(index => sources[index]);
    const title = item.querySelector("span").textContent;
    const text = [title, item.dataset.alias, item.firstElementChild.href,
      ...refs.map(s => [s.title, s.course, s.category, s.path].join(" "))].join(" ");
    return { item, refs, title, kind: item.dataset.kind, text: normal(text) };
  });
  const size = 15;
  let page = 1;
  let kind = "";
  function choices(field, values) {
    const previous = field.value;
    field.length = 1;
    const names = [...new Set(values)].sort(collator.compare);
    for (const name of names) field.add(new Option(name, name));
    field.value = names.includes(previous) ? previous : "";
  }
  function courses() {
    choices(course, sources.filter(s => !area.value || area.value === s.category).map(s => s.course));
  }
  choices(area, sources.map(s => s.category));
  courses();

  // Find the original articles even when a resource is cited in more than one course.
  function related(row) {
    const matches = row.refs.filter(matchesCourse);
    const refs = matches.concat(row.refs.filter(s => !matchesCourse(s)));
    const details = document.createElement("details");
    details.className = "ref-related";
    const summary = document.createElement("summary");
    const group = document.createElement("span");
    group.textContent = row.kind + " · " + refs[0].course;
    const count = document.createElement("span");
    count.textContent = "인용한 글 " + refs.length + "개";
    summary.append(group, count);
    details.append(summary);
    for (const ref of refs) {
      const link = document.createElement("a");
      link.href = "../" + ref.path;
      link.textContent = (ref.course === refs[0].course ? "" : ref.course + " · ") + ref.title;
      details.append(link);
    }
    row.item.querySelector("details")?.remove();
    row.item.append(details);
    return row.item;
  }
  function matchesCourse(s) {
    return (!area.value || s.category === area.value) && (!course.value || s.course === course.value);
  }
  const fields = [q, area, course, sort];
  function render() {
    const words = normal(q.value).split(/\s+/).filter(Boolean);
    const found = rows.filter(row => (!kind || row.kind === kind) &&
      row.refs.some(matchesCourse) && words.every(term => row.text.includes(term) ||
        (aliases.has(term) && row.text.includes(aliases.get(term)))));
    if (sort.value) found.sort((a, b) => collator.compare(a.title, b.title));
    const pages = Math.ceil(found.length / size);
    page = Math.max(1, Math.min(page, pages));
    const start = (page - 1) * size;
    list.replaceChildren(...found.slice(start, start + size).map(related));
    for (const button of kinds) button.setAttribute("aria-pressed", String(button.value === kind));
    form.querySelector("output").textContent = "자료 " + found.length.toLocaleString("ko-KR") + "개";
    form.querySelector("[type=reset]").hidden = !(kind || fields.some(field => field.value));
    library.querySelector(".ref-empty").hidden = found.length !== 0;
    pager.hidden = pages < 2;
    pager.querySelector("span").textContent = page + " / " + pages;
    prev.disabled = page <= 1;
    next.disabled = page >= pages;
    const params = new URLSearchParams();
    for (const field of fields) if (field.value) params.set(field.name, field.value);
    if (kind) params.set("type", kind);
    if (page > 1) params.set("p", page);
    if (location.protocol !== "file:") {
      history.replaceState(history.state, "", location.pathname + (params.size ? "?" + params : "") + location.hash);
    }
  }
  function refresh() {
    page = 1;
    render();
  }
  function restore() {
    const params = new URLSearchParams(location.search);
    area.value = params.get("area") || "";
    if (!area.value) area.selectedIndex = 0;
    courses();
    for (const field of [q, course, sort]) {
      field.value = params.get(field.name) || "";
      if (!field.value && field !== q) field.selectedIndex = 0;
    }
    kind = [...kinds].find(btn => btn.value === params.get("type"))?.value || "";
    page = parseInt(params.get("p"), 10) || 1;
    render();
  }
  for (const button of kinds) button.addEventListener("click", () => {
    kind = button.value;
    refresh();
  });
  q.addEventListener("input", refresh);
  area.addEventListener("change", courses);
  for (const field of [area, course, sort]) field.addEventListener("change", refresh);
  form.addEventListener("submit", event => event.preventDefault());
  form.addEventListener("reset", event => {
    event.preventDefault();
    for (const field of fields) field.value = "";
    courses();
    kind = "";
    refresh();
    q.focus();
  });
  for (const button of [prev, next]) button.addEventListener("click", () => {
    page += Number(button.value);
    render();
    form.scrollIntoView({ block: "start" });
    list.querySelector("a")?.focus({ preventScroll: true });
  });
  restore();
  form.hidden = false;
})();
