// Deterministic teaching models. One tick is a second except scheduler (ms) and consensus (round).
const experiments = [
 // [label, initial value, min, max, step]. All series start with a fresh state.
 ['대기열 / Queue', [['유입 / Arrivals per s',160,0,400],['처리 / Service per s',200,1,500],['추가 유입 / Burst per s',120,0,400]],
 '대기 건수 / Backlog','requests','Q(t+1) = max(0, Q(t) + arrivals − service)',
 ([a,b,c],event)=>{let q=0;return ticks((t,on)=>{const r=a+(on?c:0),out=Math.min(q+r,b);q+=r-out;return [q,out+' completions · '+fmt(q/b)+' s to drain if arrivals stop']},event)}],
 ['CPU 순환 할당 / Round robin',[['작업 수 / Tasks',4,1,12],['시간 조각 / Quantum ms',4,1,12],['전환 비용 / Switch ms',1,0,5]],
 '누적 유효 시간 / Useful CPU','ms','useful = elapsed − switch time',
 ([n,k,c],event)=>{let job=0,left=k,wait=0,total=0;return ticks((t,on)=>{
 if(wait){wait--;return [total,'문맥 전환 / switching']}
 total++;const note='T'+(job+1)+' · '+fmt(100*total/t)+'% useful'
 if(--left===0){job=(job+1)%n;left=k;wait=n>1&&on?c:0}
 return [total,note]},event)}],
 ['자동 확장 / HPA & nodes',[['평시 / Base RPS',300,10,1200],['피크 / Peak RPS',1200,100,5000],['파드당 / Safe RPS',100,10,500],['노드 준비 / Node delay s',12,0,40]],
 '누적 미처리 / Backlog','requests','needed = ceil((RPS + backlog / 10) / safe RPS)',
 ([base,peak,p,d],event)=>{let pods=Math.ceil(base/p),q=0,pending=0,due=0;return ticks((t,on)=>{
 const a=on?peak:base
 if(pending&&t>=due){pods+=pending;pending=0}
 if(t%5===0&&!pending){pending=Math.max(0,Math.ceil((a+q/10)/p)-pods);due=t+d;if(!d){pods+=pending;pending=0}}
 q=Math.max(0,q+a-pods*p);return [q,pods+' ready · '+pending+' pending · '+a+' RPS']},event)}],
 ['TCP 전송 한계 / TCP window',[['윈도 / Window KiB',256,8,4096],['왕복 / RTT ms',40,1,300],['회선 / Link Mbps',1000,10,5000],['손실 간격 / Loss every N s',4,1,20]],
 '처리량 상한 / Rate ceiling','Mbps','min(link, window bytes × 8 / RTT seconds / 10⁶)',
 ([w,r,l,n],event)=>{let current=w;return ticks((t,on)=>{const loss=on&&(t-16)%n===0;current=loss?Math.max(1,current/2):Math.min(w,current+8)
 return [Math.min(l,current*1024*8/(1000*r)),fmt(current)+' KiB · '+(loss?'loss':'no loss')]},event)}],
 ['연결 풀 / Connection pool',[['유입 / Calls per s',500,1,2000],['연결 / Slots',12,1,120],['점유 / Hold ms',20,1,500],['지연 배수 / Slowdown',3,1,10]],
 '대기 건수 / Waiting','calls','capacity = slots × 1,000 / hold ms',
 ([a,n,h,m],event)=>{let q=0;return ticks((t,on)=>{const cap=n*1000/(h*(on?m:1));q=Math.max(0,q+a-cap);return [q,fmt(cap)+' calls/s · '+fmt(q/cap)+' s wait estimate']},event)}],
 ['캐시 동시 만료 / Stampede',[['요청 / RPS',1000,10,10000],['키 / Hot keys',10,1,100],['조회 / Fill time s',4,1,15],['중복 병합 / Coalesce 0–1',0,0,1]],
 '원본 조회 / Origin reads','calls/s','miss traffic = all requests or one call per cold key',
 ([r,k,d,merge],event)=>ticks((t,on)=>{const cold=on&&t<16+d;return [cold?(merge?(t===16?Math.min(k,r):0):r):0,cold?'채우는 중 / cold':'적중 / warm']},event)],
 ['재시도 폭주 / Retry storm',[['원 요청 / Calls per s',100,1,500],['정상 한도 / Normal cap',150,10,1000],['재시도 / Max retries',3,0,6],['초기 대기 / First delay s',1,1,8]],
 '총 시도 / Attempts','calls/s','attempts = new calls + retries due now',
 ([a,c,n,d],event)=>{const queue={};return ticks((t,on)=>{const items=queue[t]||[];items[0]=a;let free=on?Math.floor(c/3):c,total=0,lost=0
 items.forEach((count,j)=>{total+=count;const ok=Math.min(count,free);free-=ok;const fail=count-ok;if(j===n)lost+=fail;else{const slot=queue[t+d*2**j]??=[];slot[j+1]=(slot[j+1]||0)+fail}})
 return [total,total-a+' retries · '+lost+' exhausted']},event)}],
 ['Raft 선거 / Leader election',[['투표 노드 / Voters',5,3,9,2],['격리 / Isolated voters',1,1,3],['타임아웃 / Timeout rounds',3,1,10]],
 '리더가 쓸 수 있는 표 / Leader votes','votes','majority = floor(N / 2) + 1',
 ([n,f,d],event)=>{let term=1;return ticks((t,on)=>{const live=on?Math.max(0,n-f):n,need=Math.floor(n/2)+1,waiting=on&&t<16+d
 if(on&&t===16+d)term++
 const ready=!waiting&&live>=need
 return [ready?live:0,'term '+term+' · '+live+'/'+need+' · '+(ready?(term===1?'leader A':'leader B'):waiting?'election timeout':'no majority')]},event)}],
 ['정족수 / Quorum',[['복제본 / N',5,2,9],['읽기 / R',3,1,9],['쓰기 / W',3,1,9],['중단 / Down',2,0,9]],
 '가능한 연산 종류 / Available modes','of 2','read if live ≥ R · write if live ≥ W',
 ([n,r,w,f],event)=>ticks((t,on)=>{let l=on?Math.max(0,n-f):n
 return [Number(l>=r)+Number(l>=w),l+' live · R '+(l>=r?'✓':'×')+' W '+(l>=w?'✓':'×')+' · '+(r>n||w>n?'invalid R/W':r+w>n?'sets overlap':'may be disjoint')]},event)],
 ['샤드 편향 / Hot shard',[['총 요청 / RPS',1000,100,20000],['샤드 / Shards',4,1,32],['인기 키 / Hot share %',60,0,100],['읽기 분산 / Read copies',1,1,8]],
 '최대 샤드 부하 / Busiest shard','RPS','peak = hot / copies + remaining / shards',
 ([a,n,h,k],event)=>ticks((t,on)=>{const p=on?h/100:0,v=a*(p/Math.min(k,n)+(1-p)/n);return [v,fmt(a/n)+' mean · '+fmt(v*n/a)+'× mean']},event)],
 ['Kafka 적체 / Consumer lag',[['유입 / Events per s',800,1,5000],['파티션 / Partitions',8,1,30],['소비자 / Consumers',5,1,30],['개별 / Rate per worker',200,10,500],['중단 / Lost workers',3,0,30]],
 '누적 지연 / Lag','events','capacity = min(partitions, live consumers) × rate',
 ([a,p,c,r,f],event)=>{let q=0;return ticks((t,on)=>{const n=Math.min(p,Math.max(0,c-(on?f:0)));q=Math.max(0,q+a-n*r);return [q,n+' active · '+(n*r-a)+' spare/s']},event)}],
 ['리전 전환 / Failover',[['총 부하 / RPS',1000,50,5000],['보조 한도 / Standby RPS',800,0,5000],['감지 / Detect s',4,0,30],['전환 / Switch s',3,0,30]],
 '누적 실패 / Lost requests','requests','lost += max(0, demand − active capacity)',
 ([a,b,d,s],event)=>{let lost=0;return ticks((t,on)=>{const phase=!on?'primary':t<16+d?'detect':t<16+d+s?'switch':'standby',cap=!on?a:phase==='standby'?b:0;lost+=Math.max(0,a-cap);return [lost,phase+' · '+cap+' RPS available']},event)}],
 ['오류 예산 / SLO',[['목표 / Target %',99.9,95,99.99,0.01],['요청 / RPS',1000,100,10000],['기본 오류 / Base %',0.02,0,5,0.01],['장애 오류 / Incident %',1,0,30,0.1]],
 '남은 오류 예산 / Remaining budget','requests','budget = 60 × RPS × (1 − SLO) − errors',
 ([s,r,b,f],event)=>{let errors=0;return ticks((t,on)=>{const p=on?f:b;errors+=r*p/100;return [60*r*(100-s)/100-errors,fmt(p/(100-s))+'× burn · '+fmt(errors)+' errors']},event)}],
 ['부하 분산 / Balancing',[['요청 / RPS',240,10,1000],['노드당 / RPS per node',100,10,500],['느린 노드 / Capacity %',30,0,100],['가중치 / Weighted 0–1',0,0,1]],
 '전체 대기 / Total queue','requests','each queue = max(0, old + assigned − capacity)',
 ([r,c,p,w],event)=>{let q=[0,0,0];return ticks((t,on)=>{const caps=[c,c,on?c*p/100:c],total=caps.reduce((x,y)=>x+y)
 q=q.map((v,i)=>Math.max(0,v+r*(w?caps[i]/total:1/3)-caps[i]));return [q.reduce((x,y)=>x+y),q.map(x=>fmt(x)).join(' / ')+' queued']},event)}],
 ['여유 용량과 비용 / Headroom',[['요청 / RPS',2400,100,20000,100],['파드당 / Safe RPS',120,10,500],['영역 / AZs',3,2,6],['파드 / Pods',30,1,150],['시간당 / USD per pod-hour',0.1,0.01,3,0.01]],
 '목표 용량 대비 부족 / Shortfall','RPS','monthly cost = pods × hourly price × 720',
 ([r,p,z,n,c],event)=>ticks((t,on)=>{const live=n-(on?Math.ceil(n/z):0),need=Math.ceil(r/p)
 return [Math.max(0,r-live*p),live+' ready · '+(need+Math.ceil(need/(z-1)))+' required · $'+fmt(n*c*720)+'/mo']},event)]
]
function fmt(x){return Number(x.toFixed(3)).toLocaleString('en-US')}
function ticks(step,event){return Array.from({length:60},(_,i)=>step(i+1,event&&i>=15&&i<35))}
