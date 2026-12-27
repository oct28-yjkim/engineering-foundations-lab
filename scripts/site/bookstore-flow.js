// Pages is static. All verdicts, artifacts and costs come from the Python run.
(() => {
  "use strict";
  const root = document.getElementById("bookstore-flow");
  if (!root) return;
  const outcomes = /*RESULTS*/[];
  const cases = new Map(outcomes.map(x => [x.id, x]));
  const pages = [
    ["apply", "서비스 신청", "developer-platform"],
    ["deploy", "서쪽 배포", "multi-cluster-gitops"],
    ["serve", "AI 정산", "enterprise-ai-gateway"]
  ];
  const fields = [
    ["access", "신청 처리", [["retry", "중단 후 재시도"], ["stop", "등록 직후 중단"], ["deny", "권한 없는 팀"]]],
    ["size", "서비스 크기", [["medium", "중형 · 3개"], ["small", "소형 · 1개"]]],
    ["slots", "빈자리", [["2", "2개"], ["1", "1개"], ["0", "0개"]]],
    ["health", "배포 검사", [["ok", "100건 중 1건 실패"], ["fail", "100건 중 5건 실패"],
      ["short", "49건만 관측"], ["drift", "승인본 불일치"]]],
    ["policy", "AI 호출 조건", [["normal", "4분 · 잔액 6점"], ["budget", "4분 · 잔액 5점"], ["revoked", "7분 · 접근 회수"]]]
  ];
  const presets = [
    ["정상 흐름", {}], ["신청 중단", {access: "stop"}], ["자리 부족", {slots: "1"}],
    ["배포 실패", {health: "fail"}], ["권한 회수", {policy: "revoked"}],
  ];
  const labels = {ready: "준비 완료", partial: "대장만 기록", denied: "권한 거부",
    mismatch: "승인 불일치", advance: "배포 완료", capacity: "자리 부족",
    abort: "원복", pause: "판단 보류", blocked: "미실행", revoked: "접근 회수",
    budget: "잔액 부족", settled: "정산 완료"};
  const explain = {
    ready: "대장과 배포 명세를 각각 한 번 기록했습니다. 마지막 재시도의 추가 쓰기는 0건입니다.",
    partial: "카탈로그만 남았습니다. 배포 명세가 없으므로 두 번째 단계에서 중단됩니다.",
    denied: "books 팀의 배포 역할로 orders에 신청했습니다. 등록과 배포를 모두 거절합니다.",
    mismatch: "승인한 계획과 배포 후보의 식별값이 다릅니다. 동쪽 시험도 시작하지 않습니다.",
    advance: "표본 수와 오류율이 기준을 통과했습니다. 서쪽에서 사용할 v2 배포 기록이 생겼습니다.",
    abort: "후보 오류율이 허용치 3%를 넘었습니다. 동쪽을 v1으로 되돌리고 서쪽은 유지합니다.",
    pause: "후보 요청이 최소 50건에 미달했습니다. 동쪽에서만 시험하고 서쪽은 기다립니다.",
    revoked: "7분부터 기존 세션도 차단됩니다. 모델에 요청을 보내지 않았습니다.",
    budget: "승인된 예비 모델은 6점이 필요합니다. 값싼 외부 모델은 승인 목록에 없습니다.",
    settled: "4분에 한 번 호출했습니다. 7분에 접근이 회수되고 8분에 같은 청구가 두 번 와도 한 건만 정산합니다."
  };
  const controls = {};
  const current = pages.findIndex(p => p[0] === root.dataset.step);
  const el = (tag, cls, text) => {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined) node.textContent = text;
    return node;
  };
  const header = el("div", "bf-head");
  header.append(el("strong", "", "서점 API · 연결 실습"), el("span", "", "로컬 실행 기록 " + cases.size + "가지"));
  const chooser = el("div", "bf-presets");
  const inputs = el("div", "bf-inputs");
  const status = el("div", "bf-status");
  status.setAttribute("role", "status");
  const results = el("div", "bf-results");
  const data = el("details", "bf-output");
  const summary = el("summary", "", "실행 기록과 전달된 JSON 보기");
  const code = el("pre", "");
  const download = el("a", "bf-download", "JSON 저장");
  const command = el("pre", "");
  data.append(summary, el("div", "bf-cli", "저장소에서 같은 조건으로 실행"), command, download, code);
  const locationURL = new URL(location.href);
  const urlCase = cases.get(locationURL.searchParams.get("case"));
  for (const [key, title, values] of fields) {
    const label = el("label", "", title);
    const select = el("select");
    for (const [value, name] of values) select.add(new Option(name, value));
    if (urlCase) select.value = String(urlCase.config[key]);
    controls[key] = select;
    label.append(select);
    inputs.append(label);
    select.addEventListener("change", () => draw(true));
  }
  function usePreset(values) {
    for (const [key, , options] of fields) controls[key].value = values[key] ?? options[0][0];
    draw(true);
  }
  for (const [name, values] of presets) {
    const button = el("button", "", name);
    button.type = "button";
    button.addEventListener("click", () => usePreset(values));
    chooser.append(button);
  }
  const keyOf = config => fields.map(([key, , values]) => config[key] ?? values[0][0]).join("-");
  const goTo = (slug, id) => "../" + slug + "/?case=" + id + "#bookstore-flow";
  // Keep the same case when using the chapter links outside the controls too.
  const chapters = pages.map(([, , slug]) => [
    slug, document.querySelectorAll('article a[href="../' + slug + '/"]')
  ]);
  function draw(changed) {
    const id = fields.map(([key]) => controls[key].value).join("-");
    const run = cases.get(id);
    if (!run) return;
    const {apply: a, deploy: d, serve: s} = run.stages;
    const stopped = [a, d, s].find(x => !["ready", "advance", "settled"].includes(x.status));
    const reason = stopped || s;
    const notes = {...explain,
      capacity: "목표 " + d.desired + "개를 배치하려면 " + d.missing + "자리가 더 필요합니다. 동쪽과 서쪽 모두 v1을 유지합니다."};
    if (changed) {
      locationURL.searchParams.set("case", id);
      history.replaceState(null, "", locationURL);
    }
    for (const [slug, links] of chapters) {
      for (const link of links) link.href = goTo(slug, id);
    }
    Array.from(chooser.children).forEach((button, i) => {
      button.setAttribute("aria-pressed", String(id === keyOf(presets[i][1])));
    });
    const bar = el("nav", "bf-path");
    bar.setAttribute("aria-label", "실행 조건을 유지하며 프로젝트 이동");
    pages.forEach(([key, name, slug], i) => {
      const stage = run.stages[key];
      const tone = ["ready", "advance", "settled"].includes(stage.status) ? "pass" :
        stage.status === "blocked" ? "skip" : "warn";
      const link = el("a", "bf-node " + tone);
      link.href = goTo(slug, id);
      if (current === i) link.setAttribute("aria-current", "page");
      const detail = [
        a.replicas ? "복제본 " + a.replicas + "개" : a.status === "partial" ? "명세 없음" : "등록 0건",
        d.versions ? "서쪽 " + d.versions.west : "배포 기록 없음",
        "호출 " + s.calls + "건 · " + s.billed + "점"
      ][i];
      link.append(el("span", "", "0" + (i + 1) + " " + name), el("strong", "", labels[stage.status]), el("span", "", detail));
      bar.append(link);
    });
    const message = el("div", "bf-reason " + (stopped ? "warn" : "pass"));
    message.append(el("strong", "", stopped ? "멈춘 이유" : "처리 결과"), document.createTextNode(notes[reason.status]));
    status.replaceChildren(bar, message);
    const panel = el("div", "bf-detail");
    panel.append(el("strong", "", pages[current][1] + " 기록"));
    const row = (name, value) => {
      const line = el("div", "bf-row");
      line.append(el("span", "", name), el("span", "", value));
      panel.append(line);
    };
    if (current === 0) {
      row("요청 대상", a.namespace + " / " + a.name);
      row("쓰기 순서", a.writes.map(list => list.length ? list.join(", ") : "변경 없음").join(" → ") || "권한 검사에서 거절");
      row("배포에 전달", run.artifacts.plan ? a.replicas + "개 · v2 · " + run.artifacts.approval.digest.slice(7, 19) : "계획 없음");
    } else if (current === 1 && d.versions) {
      row("승인 / 후보", d.approved.slice(7, 19) + " / " + d.candidate.slice(7, 19));
      row("배치 계산", d.replicas + "개 → " + d.desired + "개 · 빈자리 " + d.slots + "개");
      row("동쪽 시험", d.samples ? d.samples + "건 중 " + d.errors + "건 실패" : "미실행");
      row("최종 상태", "동쪽 " + d.versions.east + " · 서쪽 " + d.versions.west);
    } else if (current === 2 && s.version) {
      row("배포에서 전달", s.service + " · " + s.version + " · " + s.digest.slice(7, 19));
      row("승인 검사", s.minute + "분 · 잔액 " + s.budget + "점 · " + (s.model || "호출 안 함"));
      row("회계 대조", "알림 " + s.events + "건 → 원장 " + s.rows + "건 · " + s.billed + "점");
    } else {
      row("선행 조건", current === 1 ? "승인한 배포 계획이 없습니다." : "서쪽 v2 배포 기록이 없습니다.");
      row("다음 시도", "위에서 멈춘 단계를 열거나 정상 흐름을 선택하세요.");
    }
    const next = pages[(current + 1) % 3];
    const jump = el("a", "bf-jump", current === 2 ? "같은 조건으로 신청 보기 →" : "같은 조건으로 " + next[1] + " 보기 →");
    jump.href = goTo(next[2], id);
    panel.append(jump);
    results.replaceChildren(panel);
    const json = JSON.stringify(run, null, 2);
    command.textContent = "python3 -B capstones/flow.py --run " + id +
      fields.map(([key]) => " --" + key + " " + run.config[key]).join("");
    code.textContent = json;
    download.href = "data:application/json;charset=utf-8," + encodeURIComponent(json);
    download.download = "books-" + id + ".json";
  }
  draw(false);
  root.replaceChildren(header, chooser, inputs, status, results, data);
})();
