// Mixed-traffic load test for the nearby-services API.
//
//   docker compose -f docker-compose.yml -f docker-compose.loadtest.yml --profile loadtest run --rm k6
//
// Environment: TARGET_RPS (default 500), HOLD (default 3m), BASE_URL, RUN_NAME.
import http from 'k6/http';
import { check } from 'k6';
import { Counter } from 'k6/metrics';
import { SharedArray } from 'k6/data';

const BASE_URL = __ENV.BASE_URL || 'http://web:8000';
const TARGET_RPS = parseInt(__ENV.TARGET_RPS || '500', 10);
const HOLD = __ENV.HOLD || '3m';

const tokens = new SharedArray('tokens', () => JSON.parse(open('./tokens.json')).tokens);
const meta = new SharedArray('meta', () => {
  const d = JSON.parse(open('./tokens.json'));
  return [{
    bookable: d.bookable,
    categories: d.category_ids,
    offerings: d.offering_ids,
    center: d.center,
  }];
})[0];
const customers = tokens.filter((t) => t.kind === 'customer' && t.booking_id);

const throttled = new Counter('throttled_429');

export const options = {
  scenarios: {
    mixed: {
      executor: 'ramping-arrival-rate',
      startRate: 20,
      timeUnit: '1s',
      preAllocatedVUs: 200,
      maxVUs: 2000,
      stages: [
        { target: TARGET_RPS, duration: '1m' },
        { target: TARGET_RPS, duration: HOLD },
        { target: 0, duration: '20s' },
      ],
    },
  },
  thresholds: {
    http_req_failed: ['rate<0.01'],
    http_req_duration: ['p(95)<500'],
    'http_req_duration{endpoint:nearby}': ['p(95)<500'],
    'http_req_duration{endpoint:bookings}': ['p(95)<500'],
    'http_req_duration{endpoint:notifications}': ['p(95)<500'],
    'http_req_duration{endpoint:categories}': ['p(95)<500'],
    'http_req_duration{endpoint:messages}': ['p(95)<500'],
    'http_req_duration{endpoint:reviews}': ['p(95)<500'],
    'http_req_duration{endpoint:booking_create}': ['p(95)<800'],
  },
};

const pick = (list) => list[Math.floor(Math.random() * list.length)];

function request(method, path, token, endpoint, body) {
  const params = {
    headers: {
      Authorization: `Token ${token}`,
      'Content-Type': 'application/json',
      // The app only accepts HTTPS and "localhost"; the load test talks to gunicorn directly.
      Host: 'localhost',
      'X-Forwarded-Proto': 'https',
    },
    tags: { endpoint },
    responseCallback: http.expectedStatuses(200, 201, 429),
  };
  const res = body
    ? http.request(method, `${BASE_URL}${path}`, JSON.stringify(body), params)
    : http.request(method, `${BASE_URL}${path}`, null, params);
  if (res.status === 429) {
    throttled.add(1);
    return res;
  }
  check(res, { [`${endpoint} ok`]: (r) => r.status === 200 || r.status === 201 });
  return res;
}

const actions = [
  [45, () => {
    const lat = meta.center[0] + (Math.random() - 0.5) * 0.3;
    const lon = meta.center[1] + (Math.random() - 0.5) * 0.3;
    const radius = pick([5, 10, 20]);
    request('GET', `/api/nearby/?latitude=${lat}&longitude=${lon}&category=${pick(meta.categories)}&radius=${radius}`, pick(tokens).token, 'nearby');
  }],
  [15, () => request('GET', '/api/bookings/?limit=20', pick(tokens).token, 'bookings')],
  [10, () => request('GET', '/api/notifications/', pick(tokens).token, 'notifications')],
  [10, () => request('GET', '/api/categories/', pick(tokens).token, 'categories')],
  [10, () => {
    const user = pick(customers);
    request('GET', `/api/bookings/${user.booking_id}/messages/?limit=50`, user.token, 'messages');
  }],
  [5, () => request('GET', `/api/offerings/${pick(meta.offerings)}/reviews/`, pick(tokens).token, 'reviews')],
  [5, () => {
    const offering = pick(meta.bookable);
    const payload = {
      offering_id: offering.id,
      details: 'Load test booking',
      address: 'Nairobi',
      scheduled_for: new Date(Date.now() + 86400000).toISOString(),
    };
    // Quote offerings reject an accepted price, even null.
    if (offering.pricing === 'fixed') payload.accepted_fixed_price_kes = offering.price;
    request('POST', '/api/bookings/', pick(customers).token, 'booking_create', payload);
  }],
];
const totalWeight = actions.reduce((sum, [w]) => sum + w, 0);

export default function () {
  let roll = Math.random() * totalWeight;
  for (const [weight, run] of actions) {
    roll -= weight;
    if (roll <= 0) return run();
  }
}
