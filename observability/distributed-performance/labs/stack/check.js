import http from "k6/http";
import { check } from "k6";

export const options = {
  scenarios: {orders: {executor: "constant-arrival-rate", rate: 5,
    timeUnit: "1s", duration: "8s", preAllocatedVUs: 4, maxVUs: 8}},
  thresholds: {checks:["rate==1"], http_req_failed:["rate==0"], dropped_iterations:["count==0"]},
};

export default function () {
  const res = http.get("http://gateway:8080/order", {timeout:"5s"});
  check(res, {"valid order": r => r.status === 200 && r.json("total") === 18000 && r.json("stock") === 3});
}
