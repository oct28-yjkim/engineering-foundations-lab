// Pages is static. All verdicts, artifacts and costs come from the Python run.
(() => {
  "use strict";
  const root = document.getElementById("bookstore-flow");
  if (!root) return;
  const outcomes = /*RESULTS*/[];
  const cases = new Map(outcomes.map(x => [x.id, x]));
  const pages = [
    ["apply", "신청 / Apply"],
    ["deploy", "배포 / Deploy"],
    ["serve", "정산 / Bill"]
  ];
  const fields = [
    ["access", "신청 처리 / Request", [["retry", "중단 후 재시도 / Retry"], ["stop", "등록 직후 중단 / Stop after registration"], ["deny", "권한 없는 팀 / Wrong team"]]],
    ["size", "서비스 크기 / Size", [["medium", "중형 · 3개 / Medium"], ["small", "소형 · 1개 / Small"]]],
    ["slots", "빈자리 / Slots", [["2", "2"], ["1", "1"], ["0", "0"]]],
    ["health", "배포 검사 / Canary", [["ok", "100건 중 1건 실패 / 1% errors"], ["fail", "100건 중 5건 실패 / 5% errors"],
      ["short", "49건만 관측 / 49 requests"], ["drift", "승인본 불일치 / Plan mismatch"]]],
    ["policy", "AI 호출 조건 / AI policy", [["normal", "4분 · 잔액 6점 / 4 min, 6 credits"], ["budget", "4분 · 잔액 5점 / 4 min, 5 credits"], ["revoked", "7분 · 접근 회수 / 7 min, revoked"]]]
  ];
  const presets = [
    ["정상 흐름 / Success", {}], ["신청 중단 / Stop", {access: "stop"}], ["자리 부족 / No capacity", {slots: "1"}],
    ["배포 실패 / Roll back", {health: "fail"}], ["권한 회수 / Revoke", {policy: "revoked"}],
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
  const step = new URLSearchParams(location.search).get("step") || root.dataset.step;
  let current = Math.max(0, pages.findIndex(p => p[0] === step));
  const why = {
    partial: "Registration finished, but the deployment specification is missing.",
    denied: "The books team cannot deploy in the orders namespace.",
    mismatch: "The candidate differs from the approved plan.",
    abort: "Errors exceeded 3%. East rolled back and west stayed on v1.",
    pause: "Fewer than 50 requests. West is waiting for more data.",
    revoked: "The session lost access at minute seven. No call was made.",
    budget: "The approved backup costs six credits. The cheaper model is outside the allowlist.",
    settled: "One call at minute four, access revoked at seven, two notifications at eight. One charge."
  };
  const el = (tag, cls, text) => {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text !== undefined) node.textContent = text;
    return node;
  };
  const header = el("div", "bf-head");
  header.append(el("strong", "", "서점 API · 연결 실습 / Bookstore API"), el("span", "", "기록 / Traces · " + cases.size));
  const chooser = el("div", "bf-presets");
  const inputs = el("div", "bf-inputs");
  const status = el("div", "bf-status");
  status.setAttribute("role", "status");
  const results = el("div", "bf-results");
  const data = el("details", "bf-output");
  const summary = el("summary", "", "실행 기록과 전달된 JSON 보기 / Trace and JSON");
  const code = el("pre", "");
  const download = el("a", "bf-download", "JSON 저장 / Save JSON");
  const command = el("pre", "");
  data.append(summary, el("div", "bf-cli", "저장소에서 같은 조건으로 실행 / Reproduce from the repo root"), command, download, code);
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
  function connect(link, index, id) {
    const target = new URL(location.href);
    target.searchParams.set("case", id);
    target.searchParams.set("step", pages[index][0]);
    target.hash = "bookstore-flow";
    link.href = target.href;
    link.addEventListener("click", e => {
      if (e.button || e.metaKey || e.shiftKey || e.ctrlKey || e.altKey) return;
      e.preventDefault();
      current = index;
      draw(true);
      status.querySelector("[aria-current]").focus();
    });
  }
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
      locationURL.searchParams.set("step", pages[current][0]);
      locationURL.hash = "bookstore-flow";
      history.replaceState(history.state, "", locationURL);
    }
    Array.from(chooser.children).forEach((button, i) => {
      button.setAttribute("aria-pressed", String(id === keyOf(presets[i][1])));
    });
    const bar = el("nav", "bf-path");
    bar.setAttribute("aria-label", "실행 조건을 유지하며 프로젝트 이동 / Inspect run stages");
    pages.forEach(([key, name], i) => {
      const stage = run.stages[key];
      const tone = ["ready", "advance", "settled"].includes(stage.status) ? "pass" :
        stage.status === "blocked" ? "skip" : "warn";
      const link = el("a", "bf-node " + tone);
      connect(link, i, id);
      if (current === i) link.setAttribute("aria-current", "step");
      const detail = [
        a.replicas ? "복제본 / Replicas " + a.replicas : a.status === "partial" ? "명세 없음 / No spec" : "등록 없음 / No entry",
        d.versions ? "서쪽 / West " + d.versions.west : "배포 기록 없음 / No release",
        "호출 / Calls " + s.calls + " · 비용 / Credits " + s.billed
      ][i];
      link.append(el("span", "", "0" + (i + 1) + " " + name), el("strong", "", labels[stage.status] + " / " + stage.status), el("span", "", detail));
      bar.append(link);
    });
    const message = el("div", "bf-reason " + (stopped ? "warn" : "pass"));
    message.append(el("strong", "", stopped ? "멈춘 이유 / Why it stopped" : "처리 결과 / Result"), document.createTextNode(notes[reason.status]));
    const translation = el("span", "bf-en", reason.status === "capacity"
      ? "Missing slots: " + d.missing + ". Both regions stay on v1." : why[reason.status]);
    translation.lang = "en";
    message.append(translation);
    status.replaceChildren(bar, message);
    const panel = el("div", "bf-detail");
    panel.append(el("strong", "", pages[current][1] + " · 기록 / Trace"));
    const row = (name, value) => {
      const line = el("div", "bf-row");
      line.append(el("span", "", name), el("span", "", value));
      panel.append(line);
    };
    if (current === 0) {
      row("요청 대상 / Service", a.namespace + " / " + a.name);
      row("쓰기 순서 / Writes", a.writes.map(list => list.length ? list.join(", ") : "변경 없음 / No change").join(" → ") || "권한 검사에서 거절 / Denied");
      row("배포에 전달 / Plan", run.artifacts.plan ? a.replicas + " × v2 · " + run.artifacts.approval.digest.slice(7, 19) : "계획 없음 / No plan");
    } else if (current === 1 && d.versions) {
      row("승인·후보 / Approved vs. candidate", d.approved.slice(7, 19) + " / " + d.candidate.slice(7, 19));
      row("배치 계산 / Scaling", d.replicas + " → " + d.desired + " · 빈자리 / Slots " + d.slots);
      row("동쪽 시험 / East", d.samples ? "실패 / Errors " + d.errors + " / " + d.samples : "미실행 / Skipped");
      row("최종 상태 / Versions", "동쪽 / East " + d.versions.east + " · 서쪽 / West " + d.versions.west);
    } else if (current === 2 && s.version) {
      row("배포에서 전달 / Release", s.service + " · " + s.version + " · " + s.digest.slice(7, 19));
      row("승인 검사 / Access", s.minute + "분 / min · 잔액 / Balance " + s.budget + " · " + (s.model || "호출 안 함 / No call"));
      row("회계 대조 / Billing", "알림 / Events " + s.events + " → 원장 / Rows " + s.rows + " · 비용 / Credits " + s.billed);
    } else {
      row("선행 조건 / Prerequisite", current === 1 ? "승인한 배포 계획이 없습니다. / No approved plan." : "서쪽 v2 배포 기록이 없습니다. / West has no v2 release.");
      row("다음 시도 / Retry", "위에서 멈춘 단계를 열거나 정상 흐름을 선택하세요. / Check the blocked stage or select Success.");
    }
    const next = pages[(current + 1) % 3];
    const jump = el("a", "bf-jump", current === 2 ? "신청 보기 / Back to request →" : next[1] + " →");
    connect(jump, (current + 1) % pages.length, id);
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
