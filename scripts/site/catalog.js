// 빌드된 자료만 이 페이지에 넣는다. 경로의 기준은 foundations/catalog/ 이다.
(() => {
  "use strict";
  const data = /*CATALOG_DATA*/null;
  const root = document.getElementById("efl-catalog");
  if (!root || !data) return;
  const names = {routes: "학습 경로", labs: "실습 환경", lessons: "강의 문서"};
  const labs = new Map(data.labs.map(x => [x.key, x]));
  const countMissing = data.labs.filter(x => x.measured && !x.evidence).length;
  const measured = data.labs.filter(x => x.measured).length;
  const descriptions = {
    routes: "과정명을 누르면 안내가 열립니다. 공유하는 실습과 상위 과정의 실습은 따로 표시합니다.",
    labs: "정상 기능 이상 실측 " + measured + "개 중 근거 링크 미등록 " + countMissing +
      "개입니다. 링크가 비어 있어도 다른 문서에 기록이 있을 수 있습니다.",
    lessons: "강의 폴더에서 파일명이 숫자로 시작하는 문서를 한 번씩 셉니다. 공통 강의도 포함합니다."
  };
  let view;
  function el(tag, text, cls) {
    const node = document.createElement(tag);
    if (text != null) node.textContent = text;
    if (cls) node.className = cls;
    return node;
  }
  function link(path, label) {
    const a = el("a", label);
    if (path.startsWith("https://")) a.href = path;
    else if (/\.md(#|$)/.test(path)) {
      a.href = "../../" + path.replace(/README\.md(?=#|$)/, "").replace(/\.md(?=#|$)/, "/");
    } else a.href = "https://github.com/oct28-yjkim/engineering-foundations-lab/blob/main/" + path;
    return a;
  }
  function button(label, fn) {
    const b = el("button", label);
    b.type = "button";
    b.addEventListener("click", fn);
    return b;
  }
  function options(select, labels, first) {
    const values = Array.from(new Set(labels.filter(Boolean)));
    select.replaceChildren(new Option(first, ""), ...values.map(v => new Option(v, v)));
  }
  const tabs = el("div", null, "cat-tabs");
  const filters = el("div", null, "cat-filters");
  const search = el("input"), category = el("select"), type = el("select");
  const note = el("p"), count = el("strong"), results = el("div");
  count.setAttribute("role", "status");
  search.type = "search";
  search.placeholder = "과정, 질문, 강의 제목으로 검색";
  search.setAttribute("aria-label", "자료 검색");
  category.setAttribute("aria-label", "분야 선택");
  type.setAttribute("aria-label", "상세 조건");
  options(category, Object.values(data.cats), "모든 분야");
  for (const [key, name] of Object.entries(names)) {
    const b = button(name + " " + data[key].length, () => {
      history.replaceState(null, "", "#" + key);
      show(key);
    });
    b.dataset.view = key;
    tabs.append(b);
  }
  filters.append(search, category, type, button("초기화", () => show(view)));
  root.append(tabs, filters, note, count, results);
  function show(key) {
    view = Object.hasOwn(names, key) ? key : "routes";
    search.value = category.value = "";
    for (const b of tabs.children) b.setAttribute("aria-pressed", String(view === b.dataset.view));
    if (view === "labs") {
      options(type, ["실측 중 근거 링크 미등록", "강의별 예외 있음", "근거 링크 미등록",
        "유료·GPU 또는 비용 예외", ...data.labs.map(x => x.level), ...data.labs.map(x => x.life)], "모든 상태");
    } else if (view === "routes") {
      options(type, data.routes.map(x => x.relation), "모든 연결 방식");
    } else options(type, data.lessons.map(x => x.course), "모든 과정");
    note.textContent = descriptions[view];
    render();
  }
  function matches(x, t) {
    if (!t) return true;
    if (view === "routes") return x.relation === t;
    if (view === "lessons") return x.course === t;
    if (t === "실측 중 근거 링크 미등록") return x.measured && !x.evidence;
    if (t === "근거 링크 미등록") return !x.evidence;
    if (t === "강의별 예외 있음") return x.extras.length > 0;
    if (t === "유료·GPU 또는 비용 예외") return x.paid;
    return x.level === t || x.life === t;
  }
  function card(x) {
    const box = el("article");
    const row = el("div", null, "cat-links");
    const name = el("strong");
    const sub = data.cats[x.cat] + (x.course ? " · " + x.course : "") + (x.code ? " · " + x.code : "");
    box.append(el("small", sub), name);
    if (view === "routes") {
      name.append(link(x.entry, x.title));
      box.append(el("p", x.question), el("small", x.prep));
      row.append(link(x.first, "첫 자료"));
      if (labs.has(x.lab)) row.append(button(x.relation, () => {
        history.replaceState(null, "", "#labs");
        show("labs");
        search.value = x.lab;
        render();
        root.scrollIntoView({block: "start"});
        search.focus({preventScroll: true});
      }));
      if (x.count) row.append(button("강의 " + x.count + "개", () => {
        history.replaceState(null, "", "#lessons");
        show("lessons");
        type.value = x.title;
        render();
        root.scrollIntoView({block: "start"});
      }));
    } else if (view === "lessons") {
      name.append(link(x.file, x.title));
    } else {
      name.append(document.createTextNode(x.title + " "), el("span", x.level, "cat-pill"));
      box.append(el("p", [x.runtime, x.platform, x.cost].join(" · ")));
      if (x.notes) box.append(el("p", x.notes));
      if (x.costNote) box.append(el("small", x.costNote));
      box.append(el("small", [x.life, "자동 검사 설정 " + x.ci, "검증일 " + (x.verified || "미기록"),
        "재검토 " + (x.review || "미기록")].join(" · ")));
      if (x.extras.length) {
        const d = el("details");
        d.append(el("summary", "강의별 예외 " + x.extras.length + "건"));
        for (const info of x.extras) d.append(el("p", info));
        box.append(d);
      }
      row.append(link(x.key + "/labs/lab.yaml", "실습 설정"));
      row.append(x.evidence ? link(x.evidence, "근거 문서") : el("span", "근거 링크 미등록"));
    }
    if (row.childElementCount) box.append(row);
    return box;
  }
  function render() {
    const words = search.value.trim().toLowerCase().split(/\s+/);
    const rows = data[view].filter(x => {
      if (category.value && data.cats[x.cat] !== category.value || !matches(x, type.value)) return false;
      const haystack = [data.cats[x.cat], ...Object.values(x)].join(" ").toLowerCase();
      return words.every(w => haystack.includes(w));
    });
    count.textContent = names[view] + " " + rows.length + " / " + data[view].length;
    results.replaceChildren(...rows.map(card));
    if (!rows.length) results.append(el("p", "일치하는 자료가 없습니다. 검색어를 줄이거나 초기화하세요."));
  }
  search.addEventListener("input", render);
  category.addEventListener("change", render);
  type.addEventListener("change", render);
  window.addEventListener("hashchange", () => show(location.hash.slice(1)));
  show(location.hash.slice(1));
})();
