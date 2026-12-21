# 가상 데이터센터 시뮬레이터 이미지: 서버(node_exporter + 앱), 스위치(SNMP), BMC(Redfish), CMDB, 알림 수신기를
# 하나의 이미지로 만들고 compose의 command로 역할을 고릅니다.
FROM prom/node-exporter:v1.13.1 AS nodeexp

FROM python:3.13-slim
COPY --from=nodeexp /bin/node_exporter /usr/local/bin/node_exporter
# 프록시가 TLS를 재암호화하는 환경이면 `--secret id=pipca,src=<CA 파일>`로 CA를 넘깁니다. 일반 환경은 무시됩니다.
RUN --mount=type=secret,id=pipca,required=false \
    if [ -s /run/secrets/pipca ]; then export PIP_CERT=/run/secrets/pipca; fi; \
    pip install --no-cache-dir --root-user-action=ignore -q \
      opentelemetry-sdk==1.46.1 opentelemetry-exporter-otlp-proto-http==1.46.1 \
      snmpsim==1.3.0 pysnmp==7.1.35 cryptography==51.0.1
COPY *.py *.sh /opt/sim/
RUN chmod +x /opt/sim/* && ln -s /opt/sim/fault.sh /usr/local/bin/fault \
 && ln -s /opt/sim/syslog_send.py /usr/local/bin/syslog-send && ln -s /opt/sim/snmpwalk.py /usr/local/bin/snmpwalk
ENV PYTHONUNBUFFERED=1
ENTRYPOINT ["/opt/sim/entry.sh"]
