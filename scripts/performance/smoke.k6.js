import http from 'k6/http';
import { check, sleep } from 'k6';

// Fixed local target: never accidentally load-test production.
const BASE = 'http://127.0.0.1:8731';
export const options = {
  vus: 2,
  duration: '20s',
  thresholds: {
    http_req_failed: ['rate<0.01'],
    http_req_duration: ['p(95)<1000'],
    checks: ['rate==1'],
  },
};
export default function () {
  const r = http.get(BASE + '/healthz/', { redirects: 0, timeout: '5s' });
  check(r, { 'health status is 200': x => x.status === 200 });
  sleep(1);
}
