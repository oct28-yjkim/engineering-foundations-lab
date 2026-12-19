#!/usr/bin/env python3
"""net-snmp의 snmpwalk 대신 쓰는 작은 도구(pysnmp). 사용: snmpwalk <장비> <OID> [community]

예: snmpwalk sw-tor-a 1.3.6.1.2.1.1        (system 그룹)
    snmpwalk sw-tor-a 1.3.6.1.2.1.31.1.1.1.6 (ifHCInOctets: 포트별 수신 바이트)
"""
import asyncio, sys
from pysnmp.hlapi.v3arch.asyncio import (CommunityData, ContextData, ObjectIdentity, ObjectType,
                                          SnmpEngine, UdpTransportTarget, walk_cmd)


async def main(host, oid, community):
    engine = SnmpEngine()
    target = await UdpTransportTarget.create((host, 161), timeout=2, retries=1)
    async for err, status, _, binds in walk_cmd(engine, CommunityData(community, mpModel=1), target, ContextData(),
                                               ObjectType(ObjectIdentity(oid)), lexicographicMode=False):
        if err or status:
            print("오류:", err or status.prettyPrint())
            return 1
        for name, val in binds:
            print(f"{name.prettyPrint()} = {val.__class__.__name__}: {val.prettyPrint()}")
    engine.close_dispatcher()


sys.exit(asyncio.run(main(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "public")) or 0)
