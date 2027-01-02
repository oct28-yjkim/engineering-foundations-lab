'use strict';
// Each model returns labeled measurements, working, assumptions and the answer to a practice task.
const labs = [
 ['단위 변환 · Units', [['회선 / Link (Gbps)',4,1,100],['메모리 / RAM (GiB)',4,1,64]],
 ([g,m])=>[[['Mbps',g*1000],['MB/s',g*125],['MiB',m*1024]],g+' × 1,000 ÷ 8 = '+g*125+' MB/s · '+m+' × 1,024 MiB','b는 비트, B는 바이트입니다. / Eight bits make one byte.']],
 ['요청과 쿼리 · RPS & QPS',[['일일 독자 / DAU',1000000,10000,10000000,10000],['요청 / Calls per reader',36,1,200],['피크 배수 / Peak factor',6,1,20],['SQL per call',3,1,20]],
 ([d,r,p,q])=>{const avg=d*r/86400;return [[['평균 / Mean RPS',avg],['피크 / Peak RPS',avg*p],['DB QPS',avg*p*q]],d+' × '+r+' ÷ 86,400 × '+p+' × '+q+' SQL','캐시와 재시도 제외 / No caching or retries.']}],
 ['대역폭 · Bandwidth',[['회선 / Link (Gbps)',5,0.5,20,0.5],['응답 / Payload (kB)',250,10,1000,10],['목표 / Budget (%)',80,10,100],['압축 절감 / Savings (%)',0,0,95],['CDN 적중 / Hit (%)',0,0,100],['유입 / Incoming RPS',2400,100,20000,100]],
 ([g,b,u,c,h,r])=>{const size=b*(1-c/100)*(1-h/100),max=g*125000/size,load=r*size/(g*125000)*100
 return [[['MB/s',125*g],['최대 / Max RPS',max],['목표 / Safe RPS',Math.floor(max*u/100)],['원본 회선 / Origin %',load]],g+' × 125,000 kB/s ÷ '+fmt(size)+' kB/request × '+u+'%','CDN 적중은 원본 회선을 우회합니다. 헤더 제외. / Edge hits bypass this link. Headers excluded.',load,u]}],
 ['동시 요청 · Little’s Law',[['평균 동시 요청 / In flight',40,1,300],['완료율 / Throughput (RPS)',200,1,2000]],
 ([n,r])=>[[['평균 응답 / Mean ms',n/r*1000],['평균 / Mean seconds',n/r]],n+' ÷ '+r+' × 1,000 ms','안정 구간 평균만 사용합니다. / Use steady-state averages over the same system boundary.']],
 ['CPU 포화 · CPU saturation',[['코어 / Cores',1,1,16],['CPU ms/request',5,1,100],['I/O wait (ms)',95,0,500],['동시 요청 / In flight',40,1,500]],
 ([k,c,w,n])=>{const cap=k*1000/c,r=Math.min(cap,n*1000/(c+w));return [[['CPU 한도 / Ceiling RPS',cap],['처리량 / RPS',r],['최소 평균 / Min mean ms',n*1000/r],['CPU %',r/cap*100]],'min('+fmt(cap)+', '+n+' × 1,000 ÷ '+(c+w)+')','이상적인 상한입니다. / Assumes overlapping waits, no contention or scheduling overhead.',r/cap*100,100]}],
 ['파드와 장애 · Kubernetes',[['요청 / RPS',2400,100,20000,100],['한도 / Max RPS per pod',200,10,1000,10],['목표 / Target CPU (%)',60,10,100],['전체 / Pods',30,1,120],['중단 영역 / Failed zones',0,0,2]],
 ([r,p,t,n,f])=>{const need=Math.ceil(r*100/(p*t)),zones=[0,1,2].map(i=>Math.floor((n+2-i)/3)),left=zones.slice(f).reduce((a,b)=>a+b,0),load=r/(p*left)*100
 return [[['가동 파드 / Live pods',left],['필요 CPU / Demand %',load],['초과 / Excess RPS',Math.max(0,r-left*p)],['최소 배포 / Min fleet',need+f*Math.ceil(need/(3-f))]],zones.map((z,i)=>'AZ '+'ABC'[i]+' '+(i<f?'OFF':z)).join(' · ')+' / '+r+' ÷ ('+left+' × '+p+')','큰 영역부터 중단합니다. 균등 분산 가정. / Largest zones fail first. CPU demand can exceed available capacity.',load,t]}],
 ['캐시 장애 · Cache failure',[['요청 / RPS',1000,100,20000,100],['적중 / Hit (%)',90,0,100],['SQL per miss',3,1,20],['DB limit (QPS)',2000,100,100000,100]],
 ([r,h,q,d])=>[[['정상 / Normal QPS',r*q*(1-h/100)],['장애 / Outage QPS',r*q],['증폭 / Factor',100/(100-h)],['장애 시 초과 / Excess QPS',Math.max(0,r*q-d)]],r+' × '+q+' × (1 − '+h+'%)','모든 미스가 DB에 도달합니다. / Assumes complete fallback without retries.',r*q/d*100,100]],
 ['대기열 · Backpressure',[['유입 / In per second',500,0,5000],['처리 / Out per second',400,0,5000],['초기 적체 / Initial backlog',0,0,100000],['시간 / Seconds',60,1,600]],
 ([a,b,n,s])=>[[['남은 작업 / Backlog',Math.max(0,n+(a-b)*s)],['초기 적체 해소 / Drain seconds',!n?0:b>a?n/(b-a):Infinity]],'max(0, '+n+' + ('+a+' − '+b+') × '+s+')','일정한 속도와 무제한 큐 가정. / Constant rates. With no spare capacity existing work cannot drain fully.']],
 ['저장 공간 · Storage',[['일일 백만 건 / Million per day',100,1,1000],['크기 / kB',1,1,100],['보존 / Days',30,1,365],['총 사본 / Copies',3,1,6],['압축 절감 / Savings (%)',50,0,99]],
 ([m,b,d,c,s])=>[[['원본 / Raw GB per day',m*b],['총 저장 / Total TB',m*b*d*c*(100-s)/100000]],m+' × '+b+' × '+d+' × '+c+' × '+(100-s)+'% ÷ 1,000','색인과 임시 공간 제외 / Excludes indexes and compaction space.']],
 ['영역별 비용 · Multi-AZ cost',[['필요 파드 / Required pods',20,1,100],['영역 / Zones',3,2,6],['파드 시간당 / USD per pod-hour',0.1,0.01,2,0.01],['시간 / Hours',720,1,744]],
 ([n,z,p,h])=>{const extra=Math.ceil(n/(z-1));return [[['1 AZ 대비 / Fleet',n+extra],['평상시 / Base USD',n*p*h],['추가 / Extra USD',extra*p*h],['합계 / Total USD',(n+extra)*p*h]],'('+n+' + ceil('+n+' ÷ '+(z-1)+')) × '+p+' × '+h,'가상 단가, 균형 배치 / Illustrative price, balanced placement and one zone loss.']}]
]

const $ = id=>document.getElementById(id)
const fmt = n=>Number.isFinite(n)?n.toLocaleString('en-US',{maximumFractionDigits:4}):'∞'
const key='efl.bookstore.design.v1'
let state={},persistent=true
try{state=JSON.parse(localStorage.getItem(key)||'{}')||{}}catch{persistent=false}
function save(){
 try{localStorage.setItem(key,JSON.stringify(state))}catch{persistent=false}
 progress()
}
function progress(){
 const count=course.filter((_,i)=>state['q'+i]===true).length
 const review=course.filter((_,i)=>state['q'+i]===false).length
 const done=mocks.filter((_,i)=>state['m'+i]).length
 $('progress').textContent='퀴즈 / Quiz '+count+'/30 · 복습 / Review '+review+' · 면접 / Mocks '+done+'/5'
 $('bar').value=count
 $('storage').textContent=persistent?'이 브라우저에만 자동 저장 · Saved on this browser only':'저장 차단됨 · Session only'
}
const tabs=['계산 실습 · Labs','복습 · Quiz','영어 면접 · Mock']
const app=$('app')
app.innerHTML='<header><small>BOOKSTORE / SYSTEM DESIGN</small><h1>서점의 처리 한계 찾기</h1><div id="progress"></div><progress id="bar" max="30" aria-label="Quiz progress"></progress><small id="storage"></small></header><nav>'+tabs.map((t,i)=>'<button data-tab="'+i+'">'+t+'</button>').join('')+'</nav><div id="panel"></div><p class="note">교육용 추정 모델 · Estimates only · <a href="./" target="_top">강의 목록 / Lessons</a></p>'
function selector(items,i,title){
 return '<label>'+title+'<select id="pick">'+items.map((a,j)=>'<option value="'+j+'" '+(i===j?'selected':'')+'>'+(j+1)+'. '+a[0]+'</option>').join('')+'</select></label>'
}
const panel=$('panel')
function navigate(tab,i){
 location.hash=['lab','quiz','mock'][tab]+'-'+(i+1)
}
document.querySelectorAll('nav button').forEach((b,i)=>b.onclick=()=>navigate(i,0))
function draw(){
 const match=location.hash.match(/^#(lab|quiz|mock)-(\d+)$/)
 const t=match?['lab','quiz','mock'].indexOf(match[1]):0
 const i=Math.max(0,Math.min(match?Number(match[2])-1:0,[9,29,4][t]))
 document.querySelectorAll('nav button').forEach((b,j)=>{b.classList.toggle('active',j===t);b.setAttribute('aria-pressed',j===t)})
 ;[lab,quiz,mock][t](i)
 $('pick').onchange=e=>navigate(t,Number(e.target.value))
 progress()
}
function lab(i){
 const [,fields,model]=labs[i]
 panel.innerHTML=selector(labs,i,'실험 선택 / Experiment')+'<div class="grid"><section><h2>조건 / Inputs</h2>'+fields.map(([name,v,min,max,step=1],j)=>{
 const props=' min="'+min+'" max="'+max+'" step="'+step+'" value="'+v+'"'
 return '<label for="n'+j+'">'+name+'</label><div class="row"><input type="range" aria-label="'+name+'" id="r'+j+'"'+props+'><input required type="number" id="n'+j+'"'+props+'></div>'
 }).join('')+'<button id="reset">초기값 / Reset</button></section><aside class="result" id="out" aria-live="polite"></aside></div><section id="random"></section>'
 function compute(){
 const numbers=fields.map((_,j)=>$('n'+j))
 if(numbers.some(n=>!n.validity.valid)){$('out').textContent='입력 범위와 간격을 확인하세요. / Check input range and step.';return}
 const [metrics,math,note,load,budget]=model(numbers.map(n=>n.valueAsNumber))
 $('out').innerHTML=metrics.map(([name,value])=>'<small>'+name+'</small><strong>'+fmt(value)+'</strong>').join('')+
 (load===undefined?'':'<meter aria-label="Capacity" max="100" value="'+Math.min(load,100)+'"></meter><p class="'+(load>budget?'bad':'ok')+'">'+(load>budget?'목표 초과 / Over budget':load===budget?'목표 도달 / At target':'여유 / Within budget')+' · '+fmt(load)+'% / '+budget+'%</p>')+
 '<p>'+math+'</p><small>'+note+'</small>'
 }
 fields.forEach((_,j)=>{
 const r=$('r'+j),n=$('n'+j)
 r.oninput=()=>{n.value=r.value;compute()}
 n.oninput=()=>{if(n.validity.valid)r.value=n.value;compute()}
 })
 $('reset').onclick=()=>lab(i)
 compute()
 randomTask()
}
function gradeBox(target,prompt,answer,unit,explain,onGrade){
 target.innerHTML='<form id="quiz"><label for="answer">'+prompt+'</label><div class="row"><input type="number" required step="any" id="answer"> '+unit+' <button type="submit">채점 / Check</button></div><p id="feedback" role="status"></p></form>'
 $('quiz').onsubmit=e=>{
 e.preventDefault()
 const val=$('answer').valueAsNumber
 const ok=Math.abs(val-answer)<0.005
 $('feedback').className=ok?'ok':'bad'
 $('feedback').textContent=ok?'정답 / Correct · '+fmt(answer)+' '+unit:'다시 계산 / Try again · '+explain
 onGrade(ok)
 }
}
function randomTask(){
 const g=[1,2,4,5,10][Math.floor(Math.random()*5)],k=[25,50,100,125,250][Math.floor(Math.random()*5)]
 gradeBox($('random'),'무작위 연습 / Random drill · '+g+' Gbps · '+k+' kB/response → max RPS',g*125000/k,'RPS','Gbps × 1,000 ÷ 8 × 1,000 ÷ kB',()=>{})
 $('random').insertAdjacentHTML('beforeend','<button id="again">새 문제 / New drill</button>')
 $('again').onclick=randomTask
}
function quiz(i){
 const [title,question,answer,unit,hint,worked,model]=course[i]
 panel.innerHTML=selector(course,i,'강의별 문제 / Lesson quiz')+'<section><p class="note">소수 둘째 자리까지 반올림 / Round to two decimals</p><div id="task"></div><div class="row"><button id="next">다음 / Next</button><button id="review">오답 다시 풀기 / Retry missed</button><button id="related">관련 실습 / Related lab</button></div><p id="status"></p><details><summary>풀이 예시 / Worked example</summary><p>'+worked+'</p></details></section>'
 gradeBox($('task'),question,answer,unit,hint,ok=>{state['q'+i]=ok;save();status()})
 function status(){$('status').textContent=state['q'+i]===true?'완료 / Passed':state['q'+i]===false?'복습 필요 / Review':'미응시 / Unattempted'}
 status()
 $('next').onclick=()=>navigate(1,(i+1)%30)
 $('related').onclick=()=>navigate(0,model)
 $('review').onclick=()=>{
 for(let j=1;j<=30;j++){const k=(i+j)%30;if(state['q'+k]===false){if(k===i)quiz(i);else navigate(1,k);return}}
 $('status').textContent='현재 오답 없음 / No missed questions'
 }
}
function mock(i){
 const [title,prompt,follow,example]=mocks[i]
 panel.innerHTML=selector(mocks,i,'모의 면접 / Mock interview')+'<section><h2>'+title+'</h2><p>'+prompt+'</p><p>'+follow+'</p><label>영어 답변 / Your answer<textarea id="draft"></textarea></label><details><summary>답변 예시 / Sample answer</summary><p>'+example+'</p></details><p>스스로 확인하세요. / Self-check</p>'+['목표 확인 / Requirements','단위가 있는 계산 / Estimate with units','장애 대응 / Failure response','대안 비교 / Trade-off','영어 후속 답변 / English follow-up'].map((x,j)=>'<label><input id="c'+j+'" type="checkbox"> '+x+'</label>').join('')+'</section>'
 const d=$('draft'),boxes=Array.from(panel.querySelectorAll('input'))
 d.value=state['draft'+i]||''
 function sync(){state['draft'+i]=d.value;state['checks'+i]=boxes.map(x=>x.checked);state['m'+i]=Boolean(d.value.trim())&&boxes.every(x=>x.checked);save()}
 boxes.forEach((x,j)=>{x.checked=!!state['checks'+i]?.[j];x.onchange=sync})
 d.oninput=sync
}
window.addEventListener('storage',e=>{
 if(e.key===key && e.newValue){
  try{state=JSON.parse(e.newValue);progress()}catch{}
 }
})
window.addEventListener('hashchange',draw)
draw()
