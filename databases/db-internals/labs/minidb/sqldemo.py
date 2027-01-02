"""01강: 관계 대수와 SQL을 sqlite3로 확인."""
import sqlite3

SCHEMA = """
CREATE TABLE artist(id INTEGER PRIMARY KEY, name TEXT, year INT, country TEXT);
CREATE TABLE album(id INTEGER PRIMARY KEY, name TEXT, artist_id INT REFERENCES artist(id), year INT);
INSERT INTO artist VALUES (1,'Wu-Tang Clan',1992,'USA'),(2,'Notorious BIG',1992,'USA'),
  (3,'GZA',1990,'USA'),(4,'Ice Cube',1984,'USA'),(5,'Epik High',2001,'KOR');
INSERT INTO album VALUES (11,'Enter the Wu-Tang',1,1993),(12,'Liquid Swords',3,1995),
  (13,'Ready to Die',2,1994),(14,'Wu-Tang Forever',1,1997),(15,'Map the Soul',5,2009);
"""

QUERIES = [
    ("선택 σ(year<1993)", "SELECT name, year FROM artist WHERE year < 1993"),
    ("투영 π(name)", "SELECT name FROM artist"),
    ("조인 ⋈", "SELECT a.name, b.name FROM artist a JOIN album b ON a.id = b.artist_id ORDER BY b.year"),
    ("집계 + GROUP BY", "SELECT a.name, COUNT(*) n FROM artist a JOIN album b ON a.id=b.artist_id GROUP BY a.name ORDER BY n DESC, a.name"),
    ("차집합(앨범 없는 아티스트)", "SELECT name FROM artist EXCEPT SELECT a.name FROM artist a JOIN album b ON a.id=b.artist_id"),
    ("윈도 함수(연도별 순위)", "SELECT name, year, RANK() OVER (ORDER BY year) r FROM album"),
    ("CTE 재귀(1~5)", "WITH RECURSIVE c(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM c WHERE n<5) SELECT group_concat(n) FROM c"),
    ("NULL 비교(= NULL은 항상 거짓)", "SELECT (NULL = NULL) eq, (NULL IS NULL) is_null"),
]


def cmd_sql(args):
    db = sqlite3.connect(":memory:")
    db.executescript(SCHEMA)
    for title, q in QUERIES:
        rows = db.execute(q).fetchall()
        print(f"[{title}] {q}")
        for r in rows:
            print("   ", r)
    print("\n[실행 계획] 인덱스 없을 때 vs 있을 때")
    q = "SELECT * FROM album WHERE artist_id = 1"
    print("  ", db.execute("EXPLAIN QUERY PLAN " + q).fetchall()[0][3])
    db.execute("CREATE INDEX album_artist ON album(artist_id)")
    print("  ", db.execute("EXPLAIN QUERY PLAN " + q).fetchall()[0][3])
    print(f"sqlite {sqlite3.sqlite_version}")
