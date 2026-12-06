import { exercise, limits } from './common.js';

const thresholds = { ...limits };
for (const users of [100, 300, 600, 1200]) {
  thresholds[`http_req_duration{phase:hold_${users}}`] = ['p(95)<250'];
}
export const options = {
  stages: [
    { duration: '5s', target: 100 }, { duration: '10s', target: 100 },
    { duration: '5s', target: 300 }, { duration: '10s', target: 300 },
    { duration: '5s', target: 600 }, { duration: '10s', target: 600 },
    { duration: '5s', target: 1200 }, { duration: '10s', target: 1200 },
    { duration: '5s', target: 0 },
  ],
  thresholds,
};

export default function () { exercise(true); }
