// DuckDB-Wasm npm 패키지와 SQL 엔진의 버전은 서로 다릅니다.
const moduleURL = 'https://cdn.jsdelivr.net/npm/@duckdb/duckdb-wasm@1.33.1-dev136.0/+esm';
const $ = id => document.getElementById(id);
const data = [
  [1, 1, 'seoul', 120], [2, 2, 'busan', 80], [3, 1, 'seoul', 200],
  [4, 3, 'jeju', 40], [5, 2, 'busan', 150], [6, 3, 'seoul', 90],
];
const fields = ['id','customer_id','city','amount'];
const csv = [fields, ...data].map(row => row.join(',')).join('\n') + '\n';
const load = "SELECT * FROM read_csv('orders.csv', header=true)";
const setup = `CREATE OR REPLACE TABLE orders AS
${load};
CREATE OR REPLACE TABLE people AS
SELECT * FROM (VALUES
  (1,'gold'), (2,'basic'), (3,'gold')
) t(customer_id,grade);`;
const steps = [
  {
    key:'read', label:'읽기', lesson:'01-storage',
    title:'조건을 통과하는 주문은 몇 건일까요?',
    why:'필터에 amount가 필요하고 결과에 id와 amount가 필요합니다. city와 customer_id는 이번 조회에서 빠집니다.',
    path:['열 선택','금액 필터','남은 행 반환'],
    choices:['100 이상','150 이상'], prompt:'남을 주문 번호와 합계를 예상해 보세요.',
    sql:i=>`SELECT id, amount FROM orders\nWHERE amount >= ${i ? 150 : 100}\nORDER BY id;`,
    reason:[
      '열을 고릅니다. id는 출력과 정렬에, amount는 필터와 출력에 필요합니다.',
      '큰 표에서는 통계의 최댓값이 기준보다 작은 구간을 생략할 수 있습니다. 이 여섯 행에는 200이 있어 두 조건 모두 구간 전체를 제외할 수 없습니다.',
      '남은 값 묶음에서 조건에 맞는 위치를 고릅니다. 100에서 150으로 올리면 금액 120인 1번만 빠집니다. 150인 5번은 남습니다.',
    ],
    note:'노란색은 조건에 맞아 결과에 남은 행입니다. 실제 디스크에서 읽은 행을 뜻하지 않습니다.',
    explain:'스캔의 Projections와 Filters를 보세요. 작은 표의 결과가 세 행이라고 해서 세 행만 읽었다고 결론 내릴 수는 없습니다. 01강에서 정렬 전후의 행 그룹 통계도 비교하세요.',
  },
  {
    key:'group', label:'집계', lesson:'02-execution',
    title:'그룹이 세 개인데 계산 방법이 왜 다를까요?',
    why:'도시 이름과 1~3의 정수 키를 번갈아 묶습니다. 각 주문의 금액은 한 그룹에 한 번만 더해집니다.',
    path:['키 확인','그룹별 합계 갱신','그룹 반환'],
    choices:['도시 이름','고객 번호'], prompt:'그룹 수와 전체 합계가 모두 같을까요?',
    sql:i=>`SELECT ${i ? "customer_id" : "city"}, sum(amount) AS amount\nFROM orders GROUP BY 1 ORDER BY 1;`,
    reason:[
      '도시 이름은 해시 값으로 후보 칸을 찾습니다. 다른 도시가 같은 해시 값을 가질 수 있어 원래 이름도 비교합니다.',
      '고객 번호는 1부터 3까지입니다. 통계로 이 좁은 범위를 알면 각 번호에서 그룹의 위치를 바로 계산할 수 있습니다. 가능한 범위가 아주 넓으면 빈칸의 비용이 커집니다.',
      '서울의 세 주문에는 고객 3의 90이 포함됩니다. 고객 1의 두 주문과 서울 주문의 합계가 90만큼 다른 이유입니다.',
    ],
    note:'고객 1의 합계는 120 + 200입니다. 서울 합계에는 고객 3의 주문 90도 들어갑니다.',
    explain:'Hash Group By는 키의 해시로 후보를 찾고 실제 키를 비교합니다. Perfect Hash Group By는 좁은 정수 범위를 이용해 그룹 위치를 바로 계산합니다. 그룹 수가 같아도 키의 형식과 범위가 다릅니다.',
  },
  {
    key:'join', label:'조인', lesson:'02-execution',
    title:'고객 등급은 주문에 어떻게 연결될까요?',
    why:'people에서 등급으로 고객을 추린 다음, 키가 같은 주문을 찾습니다. 고객 번호가 오른쪽 표에서 중복되면 한 주문이 두 번 출력될 수도 있습니다.',
    path:['고객 필터','키로 해시 테이블 구성','주문 키 대조'],
    choices:['gold 고객','basic 고객'], prompt:'고객 두 명이면 주문도 두 건일까요?',
    sql:i=>`SELECT o.id, o.amount FROM orders o\nJOIN people p USING (customer_id)\nWHERE p.grade = '${i ? "basic" : "gold"}'\nORDER BY o.id;`,
    reason:[
      '내부 조인이므로 등급 조건을 고객 표에 먼저 적용할 수 있습니다. gold의 키는 1과 3, basic의 키는 2입니다.',
      '동등 비교라서 한쪽의 고객 번호를 해시 테이블에 넣고 반대쪽 번호로 후보를 찾을 수 있습니다. 해시가 같아도 실제 번호가 달라지면 연결하지 않습니다.',
      '고객 1과 3은 각자 두 번 주문했습니다. 조인 결과는 주문 한 건당 한 행입니다. 이 예제는 고객 번호가 people에서 유일합니다.',
    ],
    note:'people의 고객 1과 3은 gold, 고객 2는 basic입니다. 주문과 고객을 customer_id로 연결합니다.',
    explain:'Hash Join의 두 입력에서 people의 등급 필터를 찾으세요. 보통 오른쪽 입력으로 해시 테이블을 만들고 왼쪽에서 키를 대조합니다. 실제 배치는 통계와 계획으로 확인합니다.',
  },
  {
    key:'sort', label:'정렬', lesson:'02-execution',
    title:'상위 두 건만 필요해도 전부 정렬할까요?',
    why:'금액이 큰 주문부터 봅니다. LIMIT이 작으면 엔진은 상위 후보를 유지하며 나머지를 버릴 수 있습니다.',
    path:['금액 읽기','순위 후보 비교','결과 반환'],
    choices:['전체 정렬','상위 2건'], prompt:'출력 순서와 실행 계획의 차이를 예상하세요.',
    sql:i=>`SELECT id, amount FROM orders\nORDER BY amount DESC${i ? " LIMIT 2" : ""};`,
    reason:[
      '모든 주문을 반환할 때는 금액의 내림차순에 맞춰 여섯 행의 순서를 정합니다.',
      '상위 두 건을 고를 때는 후보가 두 개 찬 뒤 더 작은 값을 버릴 수 있습니다. 입력 순서대로 비교한다면 120과 80에서 시작해 200이 80을, 150이 120을 밀어냅니다.',
      '이 설명은 후보를 좁히는 원리입니다. 실제 처리 순서는 달라질 수 있습니다. 계획에서 Top N을, 결과에서 200과 150을 각각 확인하세요.',
    ],
    note:'이 예제는 금액이 모두 다릅니다. 동점의 순서까지 정해야 하면 정렬 키에 id를 추가하세요.',
    explain:'LIMIT이 있을 때 계획 전체에서 Top N을 찾으세요. 결과를 다시 정렬하는 Order By가 함께 보일 수 있습니다. 상위 두 건을 반환해도 후보를 찾기 위해 더 많은 행을 검사할 수 있습니다.',
  },
  {
    key:'write', label:'쓰기', lesson:'03-transactions',
    title:'주문을 고치면 다른 연결에는 언제 보일까요?',
    why:'A가 1번 주문 금액을 50 올립니다. B는 매번 새 자동 커밋 쿼리로 같은 주문을 읽습니다.',
    path:['A에서 변경','B에서 관찰','확정 또는 취소','B에서 재조회'],
    choices:['COMMIT · 확정','ROLLBACK · 취소'], prompt:'변경 직후 B에 보이는 금액을 예상하세요.',
    sql:i=>`-- A\nBEGIN;\nUPDATE orders SET amount=amount+50 WHERE id=1;\n-- A와 B에서 각각 조회\nSELECT amount FROM orders WHERE id=1;\n-- A\n${i ? "ROLLBACK" : "COMMIT"};\n-- B에서 다시 조회\nSELECT amount FROM orders WHERE id=1;`,
    reason:[
      'UPDATE는 id가 1인 행을 찾아 새 금액을 씁니다. A는 자신이 아직 확정하지 않은 값도 읽을 수 있습니다.',
      'MVCC는 연결마다 읽을 수 있는 버전을 판단합니다. B의 첫 조회 때 A의 변경은 커밋되지 않아 B는 기존 버전 120을 읽습니다.',
      'B의 두 번째 조회는 새 트랜잭션입니다. 커밋은 새 값 170을 보이게 하고 롤백은 미확정 변경을 취소합니다. 파일에 영구 보존되는지는 이 실험으로 판단할 수 없습니다.',
    ],
    note:'A와 B는 같은 브라우저 엔진의 서로 다른 연결입니다. 1번 주문의 시작 금액은 120입니다.',
    explain:'A는 자신의 변경을 바로 읽습니다. B는 미커밋 값을 볼 수 없습니다. B가 이전 스냅샷을 계속 유지하는 경우는 03강에서 확인하세요. 파일 WAL과 강제 종료 복구는 로컬 실습 범위입니다.',
  },
  {
    key:'files', label:'커넥터', lesson:'08-connectors',
    title:'테이블을 바꾸면 원본 파일도 바뀔까요?',
    why:'CSV를 등록하고 그 내용을 orders로 복사했습니다. 1번 주문을 고친 뒤 내보내는 시점만 바꿔 Parquet 사본과 비교합니다.',
    path:['CSV 직접 읽기','테이블 적재','Parquet 내보내기','다시 읽기'],
    choices:['변경 전에 내보내기','변경 후에 내보내기'], prompt:'세 합계 중 730이 될 위치를 고르세요.',
    sql:i=> {
      const change = 'UPDATE orders SET amount=amount+50 WHERE id=1;';
      const save = "COPY orders TO 'snapshot.parquet' (FORMAT PARQUET);";
      return [i ? change : save, i ? save : change, totals].join('\n');
    },
    reason:[
      'JavaScript가 registerFileText로 CSV를 가상 파일에 등록합니다. read_csv가 텍스트를 열로 해석하고 CREATE TABLE AS가 여섯 행을 별도 테이블로 복사합니다.',
      'UPDATE가 바꾸는 대상은 orders입니다. COPY TO는 실행한 순간의 여섯 행을 Parquet으로 기록합니다. 그 뒤 테이블을 다시 고쳐도 이미 쓴 파일은 그대로입니다.',
      '마지막 SELECT는 원본 CSV, 테이블, Parquet을 각각 다시 읽습니다. 08강에서는 SQLite를 ATTACH로 연결하고 로컬 사본을 만든 뒤 연결을 끊습니다.',
    ],
    note:'브라우저의 가상 파일에만 씁니다. CSV는 항상 여섯 행, 합계 680으로 시작합니다.',
    explain:'read_csv는 원본을 읽습니다. CREATE TABLE AS는 별도 테이블을 만들고, COPY TO는 실행 시점의 값을 파일에 씁니다. 08강에서 ATTACH와 SQLite 연결도 비교하세요.',
  },
];
// 비교 표에는 이 페이지에서 실제로 실행한 결과만 표시합니다.
const observations = new Map();
const totals = `SELECT 'CSV' AS source, sum(amount) AS total
FROM read_csv('orders.csv', header=true)
UNION ALL SELECT 'orders', sum(amount) FROM orders
UNION ALL SELECT 'Parquet', sum(amount)
FROM read_parquet('snapshot.parquet');`;

let db, step, option, busy = false;
function el(tag,text) {
  const e=document.createElement(tag);
  e.textContent=text;
  return e;
}
function table(target, headers, rows) {
  const head=target.createTHead().insertRow();
  for (const field of headers) head.append(el('th',field));
  const body=target.createTBody();
  for (const values of rows) {
    const tr=body.insertRow();
    for (const val of values) tr.insertCell().textContent=String(val);
  }
}
function selectStep() {
  const index=Math.max(0,steps.findIndex(s=>'#'+s.key===location.hash));
  step=steps[index];
  for (const link of $('steps').children) {
    if (link.hash==='#'+step.key) link.setAttribute('aria-current','step');
    else link.removeAttribute('aria-current');
  }
  $('number').textContent='STEP 0'+(index+1)+' / 06';
  $('question').textContent=step.title;
  $('why').textContent=step.why;
  $('source-note').textContent=step.note;
  $('path').replaceChildren();
  step.path.forEach((name,i)=>{
    if (i) $('path').append('→');
    $('path').append(el('span', name));
  });
  $('choices').replaceChildren();
  step.choices.forEach((name,i)=>{
    const btn=el('button',name);
    btn.disabled=busy;
    btn.onclick=()=>choose(i);
    $('choices').append(btn);
  });
  $('predict').textContent=step.prompt;
  $('lesson').href='../lessons/'+step.lesson+'/';
  $('next').textContent=index===5?'처음부터 ↻':'다음 실습 →';
  $('next').onclick=()=>{location.hash=steps[(index+1)%steps.length].key};
  choose(0);
}
function choose(i) {
  option=i;
  Array.from($('choices').children).forEach((b,j)=>b.setAttribute('aria-pressed',String(i===j)));
  $('sql').textContent=step.sql(i);
  $('status').textContent='';
  $('result').hidden=true;
  $('plan-panel').open=false;
  highlight([]);
}
function highlight(ids) {
  Array.from($('orders').tBodies[0].rows).forEach((tr,j)=>tr.classList.toggle('hit', ids.includes(j+1)));
}
async function startEngine() {
  $('engine').textContent='엔진 준비 중…';
  const duckdb=await import(moduleURL);
  const bundle=await duckdb.selectBundle(duckdb.getJsDelivrBundles());
  const blob=new Blob(['importScripts('+JSON.stringify(bundle.mainWorker)+');'],{type:'text/javascript'});
  const url=URL.createObjectURL(blob);
  const worker=new Worker(url);
  const engine=new duckdb.AsyncDuckDB(new duckdb.VoidLogger(),worker);
  let timer;
  try {
    await Promise.race([
      engine.instantiate(bundle.mainModule,bundle.pthreadWorker),
      new Promise((_,reject)=>{
        worker.addEventListener('error',()=>reject(new Error('Worker 로드 실패')),{once:true});
        timer=setTimeout(()=>reject(new Error('엔진 로드 시간 초과')),60000);
      })
    ]);
    await engine.registerFileText('orders.csv',csv);
    $('engine').textContent='DuckDB-Wasm '+await engine.getVersion();
    return engine;
  } catch(e) {
    worker.terminate();
    throw e;
  } finally {
    clearTimeout(timer);
    URL.revokeObjectURL(url);
  }
}
async function visibility(a,rollback) {
  const b=await db.connect();
  const amount=async c=>String((await c.query('SELECT amount FROM orders WHERE id=1')).get(0).amount);
  try {
    await a.query('BEGIN');
    await a.query('UPDATE orders SET amount=amount+50 WHERE id=1');
    const rows=[['A · 변경 직후',await amount(a)],['B · 확정 전',await amount(b)]];
    const action=rollback?'ROLLBACK':'COMMIT';
    await a.query(action);
    rows.push(['B · '+action+' 후',await amount(b)]);
    return {headers:['관찰 시점','amount'],rows,measurement:'B가 읽은 금액 '+rows[1][1]+' → '+rows[2][1],title:'두 연결에서 본 1번 주문',ids:[1]};
  } finally {
    await b.close();
  }
}
async function execute(current,i) {
  if (!db) db=await startEngine();
  const c=await db.connect();
  try {
    await c.query(setup);
    if (current.key==='write') return await visibility(c,i);
    const sql=current.sql(i);
    const result=await c.query(sql);
    const headers=result.schema.fields.map(f=>f.name);
    const rows=result.toArray().map(r=>headers.map(h=>String(r[h])));
    if (current.key==='files') {
      const measurement=rows.map(([name,value])=>name+' '+value).join(' · ');
      return {headers,rows,measurement,title:'저장 위치별 합계',ids:[1]};
    }
    const plan=(await c.query('EXPLAIN ANALYZE '+sql)).get(0).explain_value;
    const names=[...new Set(plan.match(/Perfect Hash Group By|Hash Group By|Hash Join|Top N|Order By|Seq Scan|Table Scan/gi) || [])];
    const keyOp={read:/scan/i,group:/group by/i,join:/join/i,sort:i?/top n/i:/order by/i}[current.key];
    const op=names.find(name=>keyOp.test(name));
    const total=rows.reduce((s,row)=>s+Number(row[1]),0);
    const ids=headers[0]==='id'?rows.map(r=>Number(r[0])):[];
    return {headers,rows,plan,ids,title:rows.length+'행 · 합계 '+total+(op?' · '+op:'')};
  } finally {
    await c.close();
    if (current.key==='files') await db.dropFile('snapshot.parquet');
  }
}
$('run').onclick=async()=>{
  if (busy) return;
  const current=step, i=option;
  busy=true;
  $('run').disabled=true;
  $('result').hidden=true;
  for (const b of $('choices').children) b.disabled=true;
  $('status').textContent=db?'실행 중…':'DuckDB 엔진을 불러옵니다. 처음에는 몇 초 걸릴 수 있습니다.';
  try {
    const result=await execute(current,i);
    if (current!==step || i!==option) return;
    $('status').textContent='';
    $('output').replaceChildren();
    table($('output'),result.headers,result.rows);
    $('summary').textContent=result.title;
    if (!observations.has(current.key)) observations.set(current.key,[]);
    const pair=observations.get(current.key);
    pair[i]=result.measurement || result.title;
    $('comparison').hidden=!(pair[0] && pair[1]);
    $('measurements').replaceChildren();
    current.choices.forEach((choice,j)=>{
      if (pair[j]) $('measurements').append(el('dt',choice),el('dd',pair[j]));
    });
    $('interpret').textContent=current.explain;
    $('reason').replaceChildren(...current.reason.map(line=>el('li',line)));
    $('plan-panel').hidden=!result.plan;
    $('plan').textContent=result.plan || '';
    $('result').hidden=false;
    highlight(result.ids);
  } catch(err) {
    if (!db) $('engine').textContent='엔진 연결 실패';
    $('status').textContent=(db?'SQL 실행 실패. 같은 단계에서 조건을 다시 선택하세요. ':'엔진 로드 실패. 네트워크와 WebAssembly 지원을 확인한 뒤 다시 실행하세요. ')+err.message;
  } finally {
    busy=false;
    $('run').disabled=false;
    for (const b of $('choices').children) b.disabled=false;
  }
};
for (const [index,s] of steps.entries()) {
  const a=el('a','0'+(index+1)+' '+s.label);
  a.href='#'+s.key;
  $('steps').append(a);
}
table($('orders'),fields,data);
$('seed').textContent=setup;
window.addEventListener('hashchange',selectStep);
selectStep();
