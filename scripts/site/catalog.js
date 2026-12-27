// The study guide owns routes. Readings and exercises share a course and a URL.
(() => {
  "use strict";
  const data = /*CATALOG_DATA*/null;
  const root = document.getElementById("efl-catalog");
  if (!root || !data) return;
  const names = {routes:"해설 / Read", practice:"실습 / Practice", lessons:"자료 / Library",
    projects:"프로젝트 / Projects", labs:"환경 / Setup"};
  const setup = new Map(data.labs.map(x => [x.key,x]));
  const routes = new Map(data.routes.map(x => [x.key,x]));
  const group = new Map();
  data.topics.forEach(x => x.courses.forEach(key => group.set(key,x)));
  const buckets = new Set(data.routes.map(x => group.get(x.key) || x));
  const paths = Array.from(buckets, x => x.courses ? x.courses.map(k => routes.get(k)) : [x]);
  const resources = data.lessons.concat(data.extra);
  const courses = new Map();
  for (const x of resources) {
    if (!courses.has(x.key)) courses.set(x.key,[]);
    courses.get(x.key).push(x);
  }
  const extras = {capstones:"실전 프로젝트 / Capstones",operations:"장애 진단 / Troubleshooting"};
  const fields = Object.fromEntries(Object.entries(data.cats).map(([k,v]) =>
    [k, v === data.fields[k] ? v : v + " / " + data.fields[k]]));
  Object.assign(fields,extras);
  const modes = {routes:"reading", practice:"practice", projects:"difficulty", lessons:"difficulty"};
  const levels = data.levels.slice(1);
  const status = ["실측 중 근거 링크 미등록 / Missing evidence for measured runs","강의별 예외 있음 / Exceptions",
    "근거 링크 미등록 / No evidence link","유료·GPU 또는 비용 예외 / Cost or GPU"];
  const notes = {
    routes:["같은 주제의 글을 함께 모았습니다. 환경을 설치하지 않고 읽을 수 있습니다.",
      "Read related explanations together. No setup is needed."],
    practice:["직접 바꿔 볼 조건과 목표를 고르세요. 난이도는 과제 기준입니다.",
      "Choose an experiment. Difficulty reflects the task."],
    lessons:["강의와 면접 문제, 번호가 없는 실습도 원래 주소에서 열립니다.",
      "Browse lessons, interview problems and unnumbered labs at their original URLs."],
    projects:["여러 단계의 기록을 대조해 문제의 원인을 찾습니다.",
      "Use evidence from multiple stages to diagnose a problem."],
    labs:["실행 환경, 비용과 검증 기록을 따로 확인하세요.",
      "Check prerequisites, costs and verification evidence separately."]
  };
  const el=(tag,text="",cls="")=>{
    const n=document.createElement(tag); if(cls)n.className=cls; n.textContent=text; return n;
  };
  function link(path,title) {
    const a=el("a",title);
    a.href=path.startsWith("https://") ? path : /\.md(#|$)/.test(path)
      ? "../../"+path.replace(/README\.md(?=#|$)/,"").replace(/\.md(?=#|$)/,"/")
      : "https://github.com/oct28-yjkim/engineering-foundations-lab/blob/main/"+path;
    return a;
  }
  const button=(title,action)=>{
    const b=el("button",title); b.type="button"; b.addEventListener("click",action);return b;
  };
  function select(label) {
    const s=el("select"); s.setAttribute("aria-label",label);return s;
  }
  function fill(s, choices, label) {
    s.replaceChildren(new Option(label,""),...Array.from(new Set(choices),v=>new Option(v,v)));
  }
  const tabs=el("div","","cat-tabs"), filters=el("div","","cat-filters"), search=el("input");
  const category=select("분야 / Field"), detail=select("과정 또는 상태 / Course or status");
  const grade=select("난이도 / Difficulty"), count=el("strong"), note=el("div","","cat-note"), results=el("div");
  const more=button("더 보기 / Show more",()=>{limit+=40;render()});
  let view,limit;
  count.setAttribute("role","status");
  search.type="search"; search.placeholder="주제·질문 검색 / Search topics"; search.setAttribute("aria-label",search.placeholder);
  fill(grade,levels,"모든 난이도 / All levels");
  for(const [k,title] of Object.entries(names)) {
    const b=button(title,()=>open(k)); b.dataset.view=k; tabs.append(b);
  }
  filters.append(search,category,grade,detail,button("초기화 / Reset",()=>open(view)));
  root.replaceChildren(tabs,filters,note,count,results,more);
  function open(key,term="",selected="") {
    history.replaceState(null,"","#"+key);
    show(key,term,selected);
  }
  function drill(key,term,selected=""){
    open(key,term,selected);root.scrollIntoView({block:"start"});search.focus({preventScroll:true});
  }
  function show(key,term="",selected=""){
    view=Object.hasOwn(names,key)?key:"routes";
    search.value=term;grade.value="";limit=40;
    for(const b of tabs.children)b.setAttribute("aria-pressed",String(view===b.dataset.view));
    grade.hidden=view==="labs";
    detail.hidden=view==="projects";
    const items=view==="lessons"?resources:view==="practice"?data.routes:data[view];
    const available=new Set(items.map(x=>data.levels[x[modes[view]]]));
    fill(grade,levels.filter(v=>available.has(v)),"모든 난이도 / All levels");
    fill(category,items.map(x=>fields[x.cat]),"모든 분야 / All fields");
    if(view==="labs")fill(detail,[...status,...data.labs.map(x=>x.level),...data.labs.map(x=>x.life)],"모든 상태 / All statuses");
    else if(view==="lessons")fill(detail,resources.map(x=>x.course),"모든 과정 / All courses");
    else if(view==="projects")fill(detail,[],"");
    else fill(detail,data.routes.map(x=>x.relation),"실습 연결 / Lab access");
    detail.value=selected;
    note.replaceChildren(el("span",notes[view][0]),el("small",notes[view][1]));
    render();
  }
  function matches(x,t) {
    if(!t)return true;
    if(view==="lessons")return x.course===t;
    if(view!=="labs")return x.relation===t;
    if(t===status[0])return x.measured&&!x.evidence;
    if(t===status[1])return x.extras.length>0;
    if(t===status[2])return !x.evidence;
    if(t===status[3])return x.paid;
    return x.level===t||x.life===t;
  }
  function label(x) {
    const name=x.title===x.english?x.title:x.title+" · "+x.english;
    return name+(x.code?" · "+x.code:"");
  }
  function courseLinks(x,reading) {
    const row=el("div","","cat-links");
    row.append(link(reading?x.task:x.read,reading?"선택 과제 / Exercise":"해설 / Read"));
    if(reading)row.append(link(x.first,"첫 자료 / Start"));
    if(setup.has(x.lab))row.append(button("환경 / Setup",()=>drill("labs",x.lab)));
    const list=courses.get(x.key)||courses.get(x.lab);
    if(list)row.append(button("자료 / Library · "+list.length,()=>drill("lessons","",list[0].course)));
    return row;
  }
  function item(x) {
    const box=el("article"), row=el("div","","cat-links"), top=el("div","","cat-top");
    const path=view==="routes"||view==="practice";
    const sub=path?label(x):[fields[x.cat],x.course].filter(Boolean).join(" · ");
    top.append(el("small",sub),el("span",view==="labs"?x.level:data.levels[x[modes[view]]],"cat-pill"));
    box.append(top);
    const name=el("strong");box.append(name);
    if(path){
      const reading=view==="routes", prompt=reading?x.headline:x.goal;
      name.append(link(reading?x.read:x.target,prompt[0]));
      box.append(el("small",prompt[1],"cat-en"));
      if(!reading)box.append(el("p",x.prep));
      row.append(...courseLinks(x,reading).children);
    }else if(view==="labs"){
      name.textContent=x.title;
      box.append(el("p",[x.runtime,x.platform,x.cost].join(" · ")));
      if(x.notes)box.append(el("p",x.notes));
      if(x.costNote)box.append(el("small",x.costNote));
      box.append(el("small",[x.life,"CI "+x.ci,"검증 / Verified "+(x.verified||"—"),"검토 / Review "+(x.review||"—")].join(" · ")));
      if(x.extras.length){
        const d=el("details");d.append(el("summary","예외 / Exceptions · "+x.extras.length));
        x.extras.forEach(e=>d.append(el("p",e)));box.append(d);
      }
      row.append(link(x.key+"/labs/lab.yaml","설정 / Configuration"));
      row.append(x.evidence?link(x.evidence,"근거 / Evidence"):el("span","근거 링크 없음 / No evidence link"));
    }else{
      name.append(link(x.file,x.title));
      if(x.english)box.append(el("small",x.english,"cat-en"));
      if(routes.has(x.key))row.append(link(routes.get(x.key).read,"해설 / Read"));
    }
    if(row.children.length)box.append(row);
    return box;
  }
  function render(){
    const words=search.value.trim().toLowerCase().split(/\s+/);
    const fits=x=>{
      if(category.value&&fields[x.cat]!==category.value||!matches(x,detail.value))return false;
      if(grade.value&&data.levels[x[modes[view]]]!==grade.value)return false;
      const hay=[fields[x.cat],group.get(x.key)?.name,group.get(x.key)?.focus,...Object.values(x)].join(" ").toLowerCase();
      return words.every(t=>hay.includes(t));
    };
    if(view==="routes"||view==="practice"){
      const sets=paths.map(g=>g.filter(fits)).filter(g=>g.length);
      count.textContent="주제 / Topics "+sets.length+" · "+names[view]+" "+sets.flat().length+" / "+data.routes.length;
      results.replaceChildren(...sets.map(g=>{
        const section=el("section");
        const topic=group.get(g[0].key);
        if(!topic || g.length===1)return item(g[0]);
        section.append(el("h3",topic.name.join(" / ")),el("p",topic.focus[0]),
          el("small",topic.focus[1],"cat-en"));
        for(const x of g){
          const row=el("div","","cat-branch");
          const reading=view==="routes", prompt=reading?x.headline:x.goal;
          const head=el("div","","cat-top");
          head.append(el("small",label(x)),el("span",data.levels[x[modes[view]]],"cat-pill"));
          const actions=el("div","","cat-links");
          actions.append(link(reading?x.read:x.target,prompt[0]));
          const related=el("details");
          related.append(el("summary","자료와 환경 / Resources"));
          related.append(courseLinks(x,reading));
          if(!reading)related.append(el("small",x.prep));
          row.append(head,actions,el("small",prompt[1],"cat-en"),related);
          section.append(row);
        }
        return section;
      }));
      more.hidden=true;
    }else{
      const all=view==="lessons"?resources:data[view], found=all.filter(fits);
      count.textContent=names[view]+" "+found.length+" / "+all.length;
      results.replaceChildren(...found.slice(0,limit).map(item));more.hidden=found.length<=limit;
    }
    if(!results.children.length)results.append(el("p","일치하는 자료가 없습니다. / No matching resources."));
  }
  for(const field of [search,category,detail,grade]){
    field.addEventListener(field===search?"input":"change",()=>{limit=40;render()});
  }
  window.addEventListener("hashchange",()=>show(location.hash.slice(1)));
  show(location.hash.slice(1));
})();
