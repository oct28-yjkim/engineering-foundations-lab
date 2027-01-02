(() => {
  const controls = document.querySelector(".lc-filter");
  if (!controls) return;
  const input = controls.querySelector("input");
  const level = controls.querySelector("select");
  const output = controls.querySelector("output");
  const groups = Array.from(document.querySelectorAll(".lc-group"), section => ({
    section,
    title: section.querySelector("h2").textContent.split("·")[0].trim().toLowerCase(),
    rows: Array.from(section.querySelectorAll("tbody tr"), row => ({
      row,
      number: row.cells[0].textContent.trim(),
      text: row.cells[1].textContent.toLowerCase(),
      level: row.cells[2].textContent.trim()
    }))
  }));

  function filter() {
    const query = input.value.trim().toLowerCase().replace(/^#/, "");
    let count = 0;
    groups.forEach(({section, title, rows}) => {
      let visible = 0;
      rows.forEach(item => {
        const match = /^\d+$/.test(query) ? item.number === query :
          query.split(/\s+/).every(word => title.includes(word) || item.text.includes(word));
        item.row.hidden = !match || (level.value !== "" && level.value !== item.level);
        if (!item.row.hidden) visible++;
      });
      section.hidden = !visible;
      count += visible;
    });
    output.textContent = count ? count + "문제" : "조건에 맞는 문제가 없습니다.";
  }

  function clear() {
    input.value = "";
    level.value = "";
    filter();
  }

  input.addEventListener("input", filter);
  level.addEventListener("change", filter);
  controls.querySelector("button").addEventListener("click", () => {
    clear();
    input.focus();
  });
  // The section index should still work when a filter hides its destination.
  document.addEventListener("click", event => {
    const a = event.target.closest('a[href^="#"]');
    if (!a) return;
    const target = document.getElementById(decodeURIComponent(a.hash.slice(1)));
    if (target && target.closest(".lc-group[hidden]")) clear();
  });
  filter();
  controls.hidden = false;
})();
