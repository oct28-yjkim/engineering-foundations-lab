// Neo4j LAB 공통 데이터: 사용자 1,000명, 상품 200개, 카테고리 5개, 팔로우 4,996개, 구매 4,000건
// 실행: docker exec -i neo4j-lab cypher-shell -u neo4j -p neo4jlab-password < setup.cypher
MATCH (n) DETACH DELETE n;

UNWIND ['book', 'music', 'game', 'food', 'sport'] AS cname
CREATE (:Category {name: cname});

UNWIND range(0, 999) AS i
CREATE (:User {id: i, name: 'user' + i, city: ['seoul', 'busan', 'incheon', 'daegu'][i % 4]});

UNWIND range(0, 199) AS i
MATCH (c:Category {name: ['book', 'music', 'game', 'food', 'sport'][i % 5]})
CREATE (:Product {id: i, name: 'product' + i, price: 1000 + (i * 37) % 9000})-[:IN]->(c);

MATCH (u:User)
UNWIND range(1, 5) AS k
MATCH (v:User {id: (u.id * 7 + k * 101) % (k * 200)})   // 번호가 작은 사용자일수록 팔로워가 많음
WHERE v <> u
CREATE (u)-[:FOLLOWS {since: 2020 + (u.id + k) % 6}]->(v);

MATCH (u:User)
UNWIND range(0, 3) AS k
MATCH (p:Product {id: (u.id * 13 + k * 31) % ((k + 1) * 50)})   // 번호가 작은 상품일수록 인기
CREATE (u)-[:BOUGHT {qty: 1 + (u.id + k) % 3}]->(p);

MATCH (n) RETURN labels(n)[0] AS label, count(*) AS cnt ORDER BY label;
MATCH ()-[r]->() RETURN type(r) AS type, count(*) AS cnt ORDER BY type;
