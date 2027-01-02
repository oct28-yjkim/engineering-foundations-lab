'use strict'
const $=id=>document.getElementById(id)
const panel=$('panel')
const key='efl.advanced.bookstore.v1'
let state={},persistent=true,clock=null
function read(){
 try{state=JSON.parse(localStorage.getItem(key)||'{}')||{}}catch{persistent=false}
}
function save(k,value){
 if(persistent) read()
 state[k]=value
 try{localStorage.setItem(key,JSON.stringify(state))}catch{persistent=false}
 progress()
}
function progress(){
 const count=v=>lessons.filter((_,i)=>state['q'+i]===v).length
 const done=lessons.slice(60).filter((_,i)=>state['m'+i]?.done).length
 $('progress').textContent='통과 / Pass '+count(true)+'/70 · 복습 / Retry '+count(false)+' · 면접 / Cases '+done+'/10'
 $('storage').textContent=persistent?'현재 브라우저에 저장 / Saved in this browser':'저장 불가 / This session only'
}
function gotoMode(mode,i){location.hash=mode+'-'+(i+1)}
function choose(items,i,mode){
 return '<label>선택 / Select <select id="choose">'+items.map((name,j)=>'<option value="'+j+'" '+(i===j?'selected':'')+'>'+(j+1)+'. '+name+'</option>').join('')+'</select></label>'
}
function stop(){
 clearInterval(clock);clock=null
 if($('play'))$('play').textContent='▶ 재생 / Play'
}
function render(){
 stop()
 const match=location.hash.match(/^#(lab|quiz|case)-(\d+)$/)
 const mode=match?match[1]:'lab',idx=Math.max(0,Math.min(match?Number(match[2])-1:0,{lab:14,quiz:69,case:9}[mode]))
 document.querySelectorAll('nav button').forEach(b=>b.setAttribute('aria-pressed',mode===b.dataset.mode))
 ;({lab:runLab,quiz:runQuiz,case:runCase})[mode](idx)
 $('choose').onchange=e=>gotoMode(mode,+e.target.value)
 progress()
}
function plot(a,b,at){
 const all=[...a,...b].map(x=>x[0]),min=Math.min(0,...all),max=Math.max(1,...all)
 const x=i=>78+510*i/59,y=v=>20+176*(max-v)/(max-min)
 const path=s=>s.map(([v],i)=>x(i)+','+y(v)).join(' ')
 const grid=[max,(max+min)/2,min].map(v=>'<line x1="78" x2="588" y1="'+y(v)+'" y2="'+y(v)+'" stroke="#c9d9d8"/><text x="70" y="'+(y(v)+5)+'" text-anchor="end">'+fmt(v)+'</text>').join('')
 const axis=[1,16,35,60].map(t=>'<text x="'+x(t-1)+'" y="220" text-anchor="middle">'+t+'</text>').join('')
 $('chart').innerHTML='<svg viewBox="0 0 610 230" role="img" aria-label="기준선과 실험값 / Baseline and experiment"><g font-size="14" fill="#455b69"><rect x="'+x(15)+'" y="20" width="'+(x(34)-x(15))+'" height="176" fill="#ffeedf"/>'+grid+axis+
 '<polyline fill="none" stroke="#355991" stroke-width="3" stroke-dasharray="6 4" points="'+path(a)+'"/>'+
 '<polyline fill="none" stroke="#00796d" stroke-width="3" points="'+path(b)+'"/>'+
 '<line x1="'+x(at)+'" x2="'+x(at)+'" y1="14" y2="196" stroke="#142c39"/><circle cx="'+x(at)+'" cy="'+y(b[at][0])+'" r="5" fill="#142c39"/></g></svg>'
}
function runLab(i){
 const [name,fields,metric,unit,formula,model]=experiments[i]
 const [k,e,task,eng,limit,enLimit]=guides[i]
 const tick=i===1?'ms':i===7?'round':'s'
 panel.innerHTML=choose(experiments.map(x=>x[0]),i,'lab')+
 '<section><b>'+k+'</b><div class="note">'+e+'</div></section><div class="grid"><aside id="params"><h2>조건 / Inputs</h2>'+
 fields.map(([label,v,min,max,step=1],j)=>{
 const props=' min="'+min+'" max="'+max+'" step="'+step+'" value="'+v+'"'
 return '<label for="n'+j+'">'+label+'</label><div class="row"><input aria-label="'+label+'" type="range" id="r'+j+'"'+props+'><input type="number" required id="n'+j+'"'+props+'></div>'
 }).join('')+'<button id="reset">초기화 / Reset</button><p role="status" class="bad" id="err"></p></aside>'+
 '<section><h2>'+metric+' · '+unit+'</h2><div class="key"><span>┄ 기준 / Baseline</span><b>━ 실험 / Scenario</b><em>16–35 '+tick+' · 변화 / Event</em></div>'+
 '<div id="results"><div id="chart"></div><div class="row"><button class="primary" id="play">▶ 재생 / Play</button><input id="seek" type="range" min="1" max="60" value="25" aria-label="시간 / Time"><b id="time"></b></div>'+
 '<div class="tiles"><div>기준 / Base<strong id="baseline"></strong></div><div>실험 / Test<strong id="current"></strong></div><div>차이 / Delta<strong id="diff"></strong></div></div>'+
 '<p id="detail"></p><div class="note">'+formula+'</div></div></section></div>'+
 '<section><h2>비교 실험 / Compare</h2><p>'+task+'</p><p>'+eng+'</p><details><summary>모델의 한계 / Assumptions</summary><p>'+limit+'</p><p>'+enLimit+'</p></details><details><summary>전체 수치 / All samples</summary><div id="table"></div></details></section>'
 let a,b
 function update(){
 const vals=fields.map((_,j)=>$('n'+j)),invalid=vals.find(n=>!n.validity.valid)
 const v=vals.map(n=>n.valueAsNumber)
 const badQuorum=i===8&&(v[1]>v[0]||v[2]>v[0]||v[3]>v[0])
 $('err').textContent=invalid?'범위 / Range '+invalid.min+'–'+invalid.max+' · step '+invalid.step:badQuorum?'R, W, Down ≤ N':''
 $('results').hidden=$('table').hidden=!!invalid||badQuorum
 if(invalid||badQuorum){stop();return}
 a=model(v,false);b=model(v,true)
 $('table').innerHTML='<small>'+tick+' · Base → Test</small>'+a.map(([x],j)=>'<div>'+(j+1)+' · '+fmt(x)+' → '+fmt(b[j][0])+' '+unit+'</div>').join('')
 point()
 }
 function point(){
 const t=+$('seek').value-1,v=b[t][0]
 plot(a,b,t)
 $('baseline').textContent=fmt(a[t][0]);$('current').textContent=fmt(v)
 $('diff').textContent=fmt(v-a[t][0]);$('detail').textContent=b[t][1];$('time').textContent=(t+1)+' '+tick
 }
 fields.forEach((_,j)=>{
 const range=$('r'+j),number=$('n'+j)
 range.oninput=()=>{number.value=range.value;update()}
 number.oninput=()=>{if(number.validity.valid)range.value=number.value;update()}
 })
 $('seek').oninput=()=>{stop();point()}
 $('reset').onclick=()=>{stop();runLab(i);$('choose').onchange=e=>gotoMode('lab',+e.target.value)}
 $('play').onclick=()=>{
 if(clock){stop();return}
 if(+$('seek').value>=60||+$('seek').value===25)$('seek').value=1
 point();$('play').textContent='Ⅱ 정지 / Pause'
 clock=setInterval(()=>{$('seek').value=+$('seek').value+1;point();if(+$('seek').value===60)stop()},300)
 }
 update()
}
function runQuiz(i){
 const [name,k,e,expression,answer,unit,q,response,lab]=lessons[i]
 panel.innerHTML=choose(lessons.map(x=>x[0]),i,'quiz')+
 '<section><h2>'+name+'</h2><p>'+k+'</p><p>'+e+'</p><p id="problem">'+expression+' = ?</p>'+
 '<form id="check"><label for="answer">결과 / Result · '+unit+' (소수 둘째 자리 / two decimals)</label><div class="row"><input required type="number" step="any" id="answer"><button class="primary">채점 / Check</button></div></form>'+
 '<p role="status" id="reply"></p><details><summary>답과 후속 질문 / Answer and follow-up</summary><p>'+expression+' → '+fmt(answer)+' '+unit+'</p><b>'+q+'</b><p>'+response+'</p></details>'+
 '<div class="row"><button id="again">오답 복습 / Retry missed</button><button id="related">관련 실습 / Related lab</button><button id="next">다음 / Next</button></div></section>'
 const note=$('reply')
 note.textContent=state['q'+i]===true?'통과 / Passed':state['q'+i]===false?'복습 필요 / Retry':''
 $('check').onsubmit=ev=>{
 ev.preventDefault()
 const val=$('answer').valueAsNumber,ok=Math.abs(val-answer)<0.005
 note.className=ok?'ok':'bad'
 note.textContent=ok?'정답 / Correct · '+fmt(answer)+' '+unit:
 (answer&&Math.abs(val/answer-1000)<0.01?'1,000배 차이 / Check milli and kilo units':val>answer?'너무 큽니다 / Too high':'너무 작습니다 / Too low')+' · '+unit
 save('q'+i,ok)
 }
 $('next').onclick=()=>gotoMode('quiz',(i+1)%70)
 $('related').onclick=()=>gotoMode('lab',lab-1)
 $('again').onclick=()=>{
 for(let j=1;j<=70;j++){const n=(i+j)%70;if(state['q'+n]===false){if(n===i)render();else gotoMode('quiz',n);return}}
 note.textContent='남은 오답 없음 / No missed questions'
 }
}
function runCase(i){
 const [name,k,e,math,answer,unit,q,response,lab]=lessons[60+i]
 const saved=state['m'+i]||{}
 panel.innerHTML=choose(lessons.slice(60).map(x=>x[0]),i,'case')+
 '<section><h2>'+name+'</h2><p>'+k+'</p><p>'+e+'</p><b>'+q+'</b>'+
 '<p>'+cases[i][0]+'</p><p>'+cases[i][1]+'</p><p class="note">검증 / Evidence · '+cases[i][2]+'</p>'+
 '<p class="note">범위 5분 · 산정 5분 · 구조 10분 · 상세 15분 · 장애 10분 · 대안 5분 / 50-minute self-assessment</p>'+
 '<label>영어 답변 / Answer in English<textarea id="draft" maxlength="12000"></textarea></label>'+
 '<details><summary>풀이 비교 / Compare</summary><p>'+math+' → '+answer+' '+unit+'</p><p>'+response+'</p></details>'+
 ['가정과 요구사항 / Assumptions','단위 포함 계산 / Units and math','요청 경로 / Request path','장애와 복구 검증 / Recovery test','대안과 비용 / Trade-offs','영어 후속 답변 / Follow-up'].map((item,j)=>'<label><input type="checkbox" id="c'+j+'"> '+item+'</label>').join('')+
 '<p class="note">답변과 여섯 항목으로 자가 평가 / Write an answer and check all six to mark complete.</p><button id="related">실험 / Lab</button></section>'
 const draft=$('draft'),checks=[...panel.querySelectorAll('input')]
 draft.value=saved.draft||''
 function sync(){save('m'+i,{draft:draft.value,checks:checks.map(x=>x.checked),done:!!draft.value.trim()&&checks.every(x=>x.checked)})}
 checks.forEach((x,j)=>{x.checked=!!saved.checks?.[j];x.onchange=sync})
 $('related').onclick=()=>gotoMode('lab',lab-1)
 draft.oninput=sync
}
document.querySelectorAll('nav button').forEach(b=>b.onclick=()=>gotoMode(b.dataset.mode,0))
window.addEventListener('hashchange',render)
window.addEventListener('storage',e=>{if(e.key===key){read();progress()}})
read()
render()
