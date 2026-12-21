#!/usr/bin/env python3
"""가상 스위치 2대의 SNMP 데이터 파일(snmpsim .snmprec)을 만듭니다.

형식: OID|태그|값  (태그 2=INTEGER 4=OCTET STRING 6=OID 65=Counter32 66=Gauge32 67=TimeTicks 70=Counter64)
'태그:numeric|rate=R'는 snmpsim numeric 변형 모듈로, 값이 초당 R씩 늘어나는 카운터가 됩니다.
OID는 숫자 순서로 정렬해야 GETNEXT(walk)가 동작합니다.  실행: python3 gen_snmprec.py
"""
import pathlib

SW = {
    "sw-tor-a": {"loc": "DC1 Row1 Rack A U42", "ports": [
        ("Gi1/0/1", "web-01 eth0", 1000, 1, 2_500_000, 1_800_000),
        ("Gi1/0/2", "web-02 eth0", 1000, 1, 2_400_000, 1_700_000),
        ("Gi1/0/3", "unused", 1000, 2, 0, 0),
        ("Te1/1/1", "uplink core-01 Te1/0/1", 10000, 1, 3_500_000, 4_900_000)]},
    "sw-tor-b": {"loc": "DC1 Row1 Rack B U42", "ports": [
        ("Gi1/0/1", "api-01 eth0", 1000, 1, 3_000_000, 3_200_000),
        ("Gi1/0/2", "db-01 eth0", 1000, 1, 6_000_000, 4_000_000),
        ("Gi1/0/3", "unused", 1000, 2, 0, 0),
        ("Te1/1/1", "uplink core-01 Te1/0/2", 10000, 1, 7_200_000, 9_000_000)]},
}


def key(oid):
    return tuple(int(x) for x in oid.split("."))


for name, sw in SW.items():
    r = {
        "1.3.6.1.2.1.1.1.0": ("4", f"SimSwitch 48G Software, Version 17.9.5, {name}"),
        "1.3.6.1.2.1.1.2.0": ("6", "1.3.6.1.4.1.8072.3.2.10"),
        "1.3.6.1.2.1.1.3.0": ("67:numeric", "rate=100,initial=0"),  # sysUpTime: 1/100초 단위
        "1.3.6.1.2.1.1.4.0": ("4", "noc@example.internal"),
        "1.3.6.1.2.1.1.5.0": ("4", name),
        "1.3.6.1.2.1.1.6.0": ("4", sw["loc"]),
        "1.3.6.1.2.1.2.1.0": ("2", str(len(sw["ports"]))),
    }
    for i, (ifname, alias, mbps, admin, rx, tx) in enumerate(sw["ports"], 1):
        t, x = "1.3.6.1.2.1.2.2.1", "1.3.6.1.2.1.31.1.1.1"
        r[f"{t}.1.{i}"] = ("2", str(i))                       # ifIndex
        r[f"{t}.2.{i}"] = ("4", ifname)                       # ifDescr
        r[f"{t}.3.{i}"] = ("2", "6")                          # ifType ethernetCsmacd
        r[f"{t}.5.{i}"] = ("66", str(min(mbps * 1_000_000, 4294967295)))  # ifSpeed (bps, 32bit 상한)
        r[f"{t}.7.{i}"] = ("2", str(admin))                   # ifAdminStatus 1=up 2=down
        r[f"{t}.8.{i}"] = ("2", str(admin))                   # ifOperStatus 1=up 2=down
        r[f"{t}.13.{i}"] = ("65", "0")                        # ifInDiscards
        r[f"{t}.14.{i}"] = ("65", "0")                        # ifInErrors (CRC 등)
        r[f"{t}.20.{i}"] = ("65", "0")                        # ifOutErrors
        r[f"{x}.1.{i}"] = ("4", ifname)                       # ifName
        r[f"{x}.6.{i}"] = ("70:numeric", f"rate={rx},initial=0") if rx else ("70", "0")   # ifHCInOctets
        r[f"{x}.10.{i}"] = ("70:numeric", f"rate={tx},initial=0") if tx else ("70", "0")  # ifHCOutOctets
        r[f"{x}.15.{i}"] = ("66", str(mbps))                  # ifHighSpeed (Mbps)
        r[f"{x}.18.{i}"] = ("4", alias)                       # ifAlias (포트 설명)
    lines = [f"{oid}|{tag}|{val}" for oid, (tag, val) in sorted(r.items(), key=lambda kv: key(kv[0]))]
    pathlib.Path(__file__).with_name(f"{name}.snmprec").write_text("\n".join(lines) + "\n")
    print(f"{name}.snmprec: {len(lines)}줄")
