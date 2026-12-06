import http from 'k6/http';
import { check, sleep } from 'k6';
import execution from 'k6/execution';

const BASE = __ENV.BASE_URL || 'http://127.0.0.1:8000';
export const limits = {
  'http_req_duration{kind:ok}': ['p(95)<250'],
  'http_req_duration{kind:business_error}': ['p(95)<250'],
  http_req_failed: ['rate<0.01'],
  checks: ['rate>0.99'],
};

export function exercise(stress = false) {
  const invalid = (__VU + __ITER) % 5 === 0;
  const elapsed = invalid ? -1 : 60 + ((__VU * 61 + __ITER * 37) % 3600);
  const hints = (__VU + __ITER) % 5;
  const start = Date.UTC(2026, 11, 1, 12, 0, 0);
  const expected = Math.max(3600 - elapsed - 120 * Math.max(hints - 1, 0), 0);
  const seconds = execution.instance.currentTestRunDuration / 1000;
  const phases = [[5, 'ramp_100'], [15, 'hold_100'], [20, 'ramp_300'],
    [30, 'hold_300'], [35, 'ramp_600'], [45, 'hold_600'],
    [50, 'ramp_1200'], [60, 'hold_1200'], [Infinity, 'cooldown']];
  const phase = stress ? phases.find(([end]) => seconds < end)[1] : 'load';
  const response = http.post(`${BASE}/games/score`, JSON.stringify({
    team_id: `team-${__VU % 50}`,
    started_at: new Date(start).toISOString(),
    finished_at: new Date(start + elapsed * 1000).toISOString(),
    hints,
  }), {
    headers: { 'Content-Type': 'application/json' },
    tags: { kind: invalid ? 'business_error' : 'ok', phase },
    responseCallback: http.expectedStatuses(invalid ? 400 : 200),
    timeout: '30s',
  });
  if (invalid) {
    check(response, {
      'expected 400': r => r.status === 400,
      'business message': r => r.status === 400 && r.json('detail') === 'Час завершення раніший за початок гри',
    });
  } else {
    check(response, {
      'expected 200': r => r.status === 200,
      'exact score': r => r.status === 200 && r.json('score') === expected,
      'eligibility': r => r.status === 200 && r.json('eligible_for_record') === (hints <= 3),
    });
  }
  sleep(0.1);
}
