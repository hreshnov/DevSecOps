import { exercise, limits } from './common.js';

export const options = {
  stages: [{ duration: '5s', target: 100 }, { duration: '60s', target: 100 }, { duration: '5s', target: 0 }],
  thresholds: limits,
};

export default function () { exercise(false); }
