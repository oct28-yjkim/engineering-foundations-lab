// Build a request from the lesson text only. Never read the clipboard or run a lab.
(() => {
  function element(tag, label) {
    const node = document.createElement(tag);
    if (label) node.textContent = label;
    return node;
  }

  function title(node) {
    return node?.textContent.replace(/¶\s*$/, "").trim() || "";
  }

  function addControls(guide) {
    const article = guide.closest("article");
    const goal = title(guide.querySelector("p")).replace(/^(실습|읽기) 목표\s*/, "");
    const request = title(guide.querySelector("li")).replace(/^Skydive에 요청\s*/, "");
    if (!article || !goal || !request) return;

    // Basics has one guide per h2. A stand-alone lab has its guide under h1.
    let heading = guide.previousElementSibling;
    while (heading && !heading.matches("h1,h2")) heading = heading.previousElementSibling;
    const section = heading?.matches("h2");
    const steps = [];
    for (let node = guide.nextElementSibling; node; node = node.nextElementSibling) {
      if (node.matches("details.skydive") || (section && node.matches("h2"))) break;
      if (node.matches(section ? "h3" : "h2,h3")) steps.push(node);
    }

    const controls = element("div");
    controls.className = "skydive-controls";
    const select = element("select");
    const jump = element("a", "선택한 단계로 이동");
    jump.hidden = true;
    if (steps.length) {
      const label = element("label", "실습 단계 ");
      select.add(new Option("처음부터 한 단계씩", ""));
      steps.forEach((step, i) => select.add(new Option(title(step), String(i))));
      label.append(select);
      controls.append(label);
    }
    const copy = element("button", "Skydive 요청 복사");
    copy.type = "button";
    const status = element("span");
    status.setAttribute("role", "status");
    const fallback = element("textarea");
    fallback.hidden = true;
    fallback.readOnly = true;
    fallback.rows = 6;
    fallback.setAttribute("aria-label", "직접 복사할 Skydive 요청문");
    controls.append(copy, jump, status, fallback);
    select.addEventListener("change", () => {
      status.textContent = "";
      fallback.hidden = true;
      const step = steps[select.value];
      jump.hidden = !step?.id;
      if (step?.id) jump.href = "#" + step.id;
    });
    copy.addEventListener("click", async () => {
      const step = steps[select.value];
      const scope = step ? "지금은 ‘" + title(step) + "’만 함께 봐 줘." :
        "이 실습의 첫 단계부터 시작해 줘.";
      const prompt = [
        title(article.querySelector("h1")) || document.title,
        "학습 목표  " + goal,
        scope + " 이 단계에서 무엇을 배울지 먼저 한 문장으로 알려 줘.",
        request.replace(/^“|”$/g, ""),
        "모든 조작과 실행은 내가 할게. 화면에서 다음에 볼 곳 하나만 짚고 기다려 줘. 민감한 정보는 요청하지 마.",
        "내가 결과를 보여 주면 예상과 실제를 대조하고 판단 근거를 짚어 줘. 관찰하지 않은 부분은 미확인으로 남겨 줘.",
        "끝으로 내가 원리를 설명할 수 있게 질문 하나를 하고 내 답을 기다려 줘."
      ].join("\n");
      try {
        await navigator.clipboard.writeText(prompt);
        fallback.hidden = true;
        status.textContent = "복사했습니다. Skydive에 붙여 넣으세요.";
      } catch {
        fallback.value = prompt;
        fallback.hidden = false;
        fallback.focus();
        fallback.select();
        status.textContent = "아래 선택된 요청문을 직접 복사하세요.";
      }
    });
    guide.querySelector("p").after(controls);
  }
  document.querySelectorAll("details.skydive").forEach(addControls);
})();
