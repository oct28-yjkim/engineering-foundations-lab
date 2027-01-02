#!/usr/bin/env python3
"""서버 메인보드의 BMC(iDRAC·iLO·XClarity 같은 관리 칩)를 흉내 내는 최소 Redfish 서버.

Redfish 스키마의 필드 이름(Thermal.Temperatures[].ReadingCelsius, Fans[].Reading, Power.PowerSupplies[].Status.Health,
Systems.PowerState·Status.Health)을 그대로 씁니다. 실제 BMC처럼 HTTP Basic 인증이 필요합니다.
장애 주입: fault fan|temp|psu|ok (상태 파일 /run/sim/bmc_fault 를 바꿈).
"""
import base64, json, os, random
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

SERVER = os.environ.get("MANAGED_SERVER", "db-01")
USER, PASS = os.environ.get("BMC_USER", "monitor"), os.environ.get("BMC_PASS", "monitor-pass")
AUTH = "Basic " + base64.b64encode(f"{USER}:{PASS}".encode()).decode()


def fault():
    try:
        with open("/run/sim/bmc_fault") as f:
            return f.read().strip()
    except OSError:
        return "ok"


def status(ok):
    return {"State": "Enabled", "Health": "OK" if ok else "Critical"}


def resource(path):
    f = fault()
    j = lambda: random.uniform(-0.5, 0.5)  # 센서 흔들림
    if path == "/redfish/v1":
        return {"@odata.id": "/redfish/v1", "RedfishVersion": "1.17.0", "Name": "Simulated BMC",
                "Systems": {"@odata.id": "/redfish/v1/Systems"}, "Chassis": {"@odata.id": "/redfish/v1/Chassis"}}
    if path == "/redfish/v1/Systems":
        return {"Members": [{"@odata.id": "/redfish/v1/Systems/1"}], "Members@odata.count": 1}
    if path == "/redfish/v1/Systems/1":
        return {"@odata.id": path, "Id": "1", "HostName": SERVER, "Model": "SimServer R650",
                "SerialNumber": f"SIM-{SERVER.upper()}", "PowerState": "On",
                "Status": status(f not in ("psu", "fan", "temp"))}
    if path == "/redfish/v1/Chassis":
        return {"Members": [{"@odata.id": "/redfish/v1/Chassis/1"}], "Members@odata.count": 1}
    if path == "/redfish/v1/Chassis/1":
        return {"@odata.id": path, "Id": "1", "ChassisType": "RackMount",
                "Thermal": {"@odata.id": path + "/Thermal"}, "Power": {"@odata.id": path + "/Power"}}
    if path == "/redfish/v1/Chassis/1/Thermal":
        cpu = (91 if f == "temp" else 54) + j()
        return {"@odata.id": path, "Temperatures": [
            {"Name": "CPU1 Temp", "ReadingCelsius": round(cpu, 1), "UpperThresholdCritical": 90, "Status": status(cpu < 90)},
            {"Name": "Inlet Temp", "ReadingCelsius": round((31 if f == "temp" else 23) + j(), 1),
             "UpperThresholdCritical": 42, "Status": status(True)}],
            "Fans": [
            {"Name": "Fan1", "Reading": 0 if f == "fan" else round(7200 + j() * 100), "ReadingUnits": "RPM",
             "Status": status(f != "fan")},
            {"Name": "Fan2", "Reading": round((9800 if f == "fan" else 7300) + j() * 100), "ReadingUnits": "RPM",
             "Status": status(True)}]}
    if path == "/redfish/v1/Chassis/1/Power":
        return {"@odata.id": path, "PowerControl": [{"Name": "System Power", "PowerConsumedWatts": round(310 + j() * 20)}],
                "PowerSupplies": [
                    {"Name": "PSU1", "PowerInputWatts": 0 if f == "psu" else 160, "Status": status(f != "psu")},
                    {"Name": "PSU2", "PowerInputWatts": 320 if f == "psu" else 160, "Status": status(True)}]}
    return None


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        path = self.path.split("?")[0].rstrip("/")
        if path != "/redfish/v1" and self.headers.get("Authorization") != AUTH:
            self.send_response(401)
            self.send_header("WWW-Authenticate", 'Basic realm="Redfish"')
            self.end_headers()
            return
        body = resource(path)
        data = json.dumps(body if body else {"error": "not found"}).encode()
        self.send_response(200 if body else 404)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 8000), H).serve_forever()
