-- 합성 SSB 데이터: 공식 dbgen이 아닌 SQL 생성기. 값의 범위와 이름 규칙(지역 5·국가 25·도시 250, MFGR#12 같은
-- 카테고리, MFGR#2221 같은 브랜드, 'UNITED KI1' 같은 도시)은 SSB 명세를 따르므로 공식 13개 쿼리가 그대로 동작합니다.
-- {sf:UInt32}: 스케일 팩터. SF1 = 6,000,000행
INSERT INTO lineorder_flat
WITH
    ['ALGERIA','ETHIOPIA','KENYA','MOROCCO','MOZAMBIQUE',
     'ARGENTINA','BRAZIL','CANADA','PERU','UNITED STATES',
     'INDIA','INDONESIA','JAPAN','CHINA','VIETNAM',
     'FRANCE','GERMANY','ROMANIA','RUSSIA','UNITED KINGDOM',
     'EGYPT','IRAN','IRAQ','JORDAN','SAUDI ARABIA'] AS nations,
    ['AFRICA','AMERICA','ASIA','EUROPE','MIDDLE EAST'] AS regions,
    cityHash64(number, 5) % 25 AS cn,
    cityHash64(number, 7) % 25 AS sn,
    1 + cityHash64(number, 9) % 5 AS m,
    1 + cityHash64(number, 10) % 5 AS c,
    1 + cityHash64(number, 11) % 40 AS b,
    toUInt8(1 + cityHash64(number, 2) % 50) AS qty,
    toUInt8(cityHash64(number, 3) % 11) AS disc,
    toUInt32(qty * (90000 + cityHash64(number, 4) % 110000) / 100) AS price
SELECT
    toUInt32(number + 1),
    toDate('1992-01-01') + toUInt32(cityHash64(number, 1) % 2557),
    qty,
    disc,
    price,
    toUInt32(intDiv(price * (100 - disc), 100)),
    toUInt32(price * 0.6),
    concat(substring(rightPad(nations[cn + 1], 9, ' '), 1, 9), toString(cityHash64(number, 6) % 10)),
    nations[cn + 1],
    regions[intDiv(cn, 5) + 1],
    concat(substring(rightPad(nations[sn + 1], 9, ' '), 1, 9), toString(cityHash64(number, 8) % 10)),
    nations[sn + 1],
    regions[intDiv(sn, 5) + 1],
    concat('MFGR#', toString(m)),
    concat('MFGR#', toString(m), toString(c)),
    concat('MFGR#', toString(m), toString(c), toString(b))
FROM numbers(6000000 * {sf:UInt32});
