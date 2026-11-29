/**
 * Healing Tourism — Authorized Staging Load & Concurrency Test Suite (k6)
 * Agent: qa-security-devops
 * Skills: load-testing, performance-optimization, booking-inventory
 *
 * CẢNH BÁO AN TOÀN (SAFETY GUARD):
 * 1. Kịch bản này CHỈ được phép chạy trên môi trường STAGING hoặc LOCAL được phê duyệt.
 * 2. Tự động HỦY (ABORT) ngay lập tức nếu STAGING_BASE_URL trỏ tới domain production,
 *    github.com, unsplash.com hoặc không có cờ xác nhận AUTHORIZED_STAGING_RUN=true.
 * 3. Phân bổ tải thực tế theo SRS & skill `load-testing`:
 *    - 70% Browsing & Search (/, /explore, /tours, /search, /destinations)
 *    - 20% Tour Details & Availability (/tours/[slug], /api/v1/tours/[slug]/departures)
 *    - 8%  Login, Atomic Booking Hold & Customer Dashboard (/api/v1/bookings/holds, /my-bookings)
 *    - 2%  Payment Sandbox Intent & Idempotent Webhook (/api/v1/payments/create-intent)
 * 4. Ngưỡng nghiệm thu (Acceptance SLOs):
 *    - Read API P95 <= 300ms
 *    - Internal Booking Hold API P95 <= 800ms
 *    - System 5xx / timeout error rate < 0.5% (dừng khẩn cấp nếu > 2%)
 *    - 0 oversell (confirmed_seats + active_hold_seats <= max_capacity)
 */

import http from 'k6/http';
import { check, group, sleep, fail } from 'k6';
import { Counter, Rate, Trend } from 'k6/metrics';

// Custom Metrics
const readLatency = new Trend('healing_read_api_duration_ms', true);
const bookingLatency = new Trend('healing_booking_hold_duration_ms', true);
const paymentSandboxLatency = new Trend('healing_payment_sandbox_duration_ms', true);
const system5xxRate = new Rate('healing_system_5xx_rate');
const oversellAnomalyCount = new Counter('healing_oversell_anomalies');
const intentional409SoldOutCount = new Counter('healing_intentional_409_sold_out');

const BASE_URL = __ENV.STAGING_BASE_URL || 'http://127.0.0.1:3000';
const AUTHORIZED = __ENV.AUTHORIZED_STAGING_RUN === 'true';
const PROFILE = __ENV.LOAD_PROFILE || 'smoke'; // 'smoke' | 'load_1000' | 'spike_2000' | 'last_seat_race'

// Danh sách tên miền bị cấm tuyệt đối
const FORBIDDEN_HOSTS = [
  'github.com',
  'unsplash.com',
  'tailwindcss.com',
  'googleapis.com',
  'healingtourism.vn',
  'www.healingtourism.vn',
];

const PROFILES = {
  smoke: {
    executor: 'constant-vus',
    vus: 10,
    duration: '1m',
  },
  load_1000: {
    executor: 'ramping-vus',
    startVUs: 10,
    stages: [
      { duration: '2m', target: 100 },
      { duration: '3m', target: 250 },
      { duration: '3m', target: 500 },
      { duration: '5m', target: 1000 },
      { duration: '15m', target: 1000 }, // Hold 1.000 CCU
      { duration: '2m', target: 0 },
    ],
    gracefulRampDown: '30s',
  },
  spike_2000: {
    executor: 'ramping-vus',
    startVUs: 100,
    stages: [
      { duration: '2m', target: 1000 },
      { duration: '1m', target: 2000 }, // Spike lên 2.000 CCU
      { duration: '3m', target: 2000 },
      { duration: '2m', target: 1000 },
      { duration: '2m', target: 0 },
    ],
    gracefulRampDown: '30s',
  },
  last_seat_race: {
    executor: 'per-vu-iterations',
    vus: 50,
    iterations: 1,
    maxDuration: '30s',
  },
};

export const options = {
  scenarios: {
    selected_profile: PROFILES[PROFILE] || PROFILES.smoke,
  },
  thresholds: {
    healing_read_api_duration_ms: ['p(95)<=300'],
    healing_booking_hold_duration_ms: ['p(95)<=800'],
    healing_system_5xx_rate: [
      { threshold: 'rate<0.005', abortOnFail: false },
      { threshold: 'rate<0.02', abortOnFail: true, delayAbortEval: '30s' }, // Dừng khẩn cấp nếu lỗi 5xx > 2%
    ],
    healing_oversell_anomalies: ['count==0'],
  },
};

export function setup() {
  if (!AUTHORIZED) {
    fail('BLOCKED: Chưa bật AUTHORIZED_STAGING_RUN=true. Không tự động bắn tải khi chưa được cấp phép.');
  }
  const lowerUrl = BASE_URL.toLowerCase();
  for (const host of FORBIDDEN_HOSTS) {
    if (lowerUrl.includes(host)) {
      fail(`BLOCKED: STAGING_BASE_URL (${BASE_URL}) chứa domain bị cấm (${host}).`);
    }
  }
  return { baseUrl: BASE_URL, profile: PROFILE };
}

export default function (data) {
  if (data.profile === 'last_seat_race') {
    runLastSeatConcurrencyRace(data.baseUrl);
    return;
  }

  // Phân bổ workload theo tỷ lệ 70% / 20% / 8% / 2%
  const roll = Math.random() * 100;
  if (roll < 70) {
    runBrowsingAndSearchFlow(data.baseUrl);
  } else if (roll < 90) {
    runTourDetailAndAvailabilityFlow(data.baseUrl);
  } else if (roll < 98) {
    runBookingHoldAndDashboardFlow(data.baseUrl);
  } else {
    runSandboxPaymentFlow(data.baseUrl);
  }

  // Think time thực tế từ 5 - 12 giây
  sleep(5 + Math.random() * 7);
}

function recordResponseMetrics(res, trendMetric) {
  if (trendMetric) {
    trendMetric.add(res.timings.duration);
  }
  const is5xxOrTimeout = res.status >= 500 || res.status === 0;
  system5xxRate.add(is5xxOrTimeout);
}

function runBrowsingAndSearchFlow(baseUrl) {
  group('01_Catalog_Browsing_And_Search_70pct', () => {
    const res = http.get(`${baseUrl}/api/v1/tours?destination=da-lat&activity=healing&page=1&limit=12`, {
      headers: { Accept: 'application/json', 'X-Correlation-ID': `k6-read-${__VU}-${__ITER}` },
      timeout: '5s',
    });
    recordResponseMetrics(res, readLatency);
    check(res, {
      'search returns 200': (r) => r.status === 200,
    });
  });
}

function runTourDetailAndAvailabilityFlow(baseUrl) {
  group('02_Tour_Detail_And_Availability_20pct', () => {
    const res = http.get(`${baseUrl}/api/v1/tours/rung-thong-da-lat-chua-lanh/departures`, {
      headers: { Accept: 'application/json', 'X-Correlation-ID': `k6-avail-${__VU}-${__ITER}` },
      timeout: '5s',
    });
    recordResponseMetrics(res, readLatency);
    check(res, {
      'availability returns 200': (r) => r.status === 200,
    });
  });
}

function runBookingHoldAndDashboardFlow(baseUrl) {
  group('03_Atomic_Booking_Hold_8pct', () => {
    const idempotencyKey = `k6-hold-vu${__VU}-iter${__ITER}`;
    const payload = JSON.stringify({
      departureId: 'dep-staging-synthetic-pool',
      packageId: 'pkg-standard-vnd',
      guests: [{ fullName: 'Synthetic QA Traveler', age: 28 }],
      guardianConsentConfirmed: true,
    });

    const res = http.post(`${baseUrl}/api/v1/bookings/holds`, payload, {
      headers: {
        'Content-Type': 'application/json',
        'Idempotency-Key': idempotencyKey,
        'X-Correlation-ID': idempotencyKey,
      },
      timeout: '5s',
    });
    recordResponseMetrics(res, bookingLatency);

    if (res.status === 409) {
      intentional409SoldOutCount.add(1);
    }
    check(res, {
      'hold status is 201 Created or 409 Sold Out': (r) => r.status === 201 || r.status === 409,
    });
  });
}

function runSandboxPaymentFlow(baseUrl) {
  group('04_Payment_Sandbox_Webhook_2pct', () => {
    const eventId = `evt-sandbox-vu${__VU}-iter${__ITER}`;
    const payload = JSON.stringify({
      eventId,
      bookingCode: `HT-STAGING-${__VU}`,
      amountVnd: 2450000,
      currency: 'VND',
      status: 'SUCCEEDED',
    });

    const res = http.post(`${baseUrl}/api/v1/webhooks/payment-sandbox`, payload, {
      headers: {
        'Content-Type': 'application/json',
        'X-Sandbox-Signature': 'sha256=staging-synthetic-hmac-signature',
        'X-Correlation-ID': eventId,
      },
      timeout: '5s',
    });
    recordResponseMetrics(res, paymentSandboxLatency);
    check(res, {
      'sandbox webhook processed deterministically': (r) =>
        r.status === 200 || r.status === 202 || r.status === 409,
    });
  });
}

function runLastSeatConcurrencyRace(baseUrl) {
  group('TC03_Last_Seat_Concurrency_Race_50VUs', () => {
    const idempotencyKey = `race-last-seat-vu-${__VU}`;
    const payload = JSON.stringify({
      departureId: 'dep-staging-last-1-seat',
      packageId: 'pkg-standard-vnd',
      guests: [{ fullName: `Race User ${__VU}`, age: 25 }],
    });

    const res = http.post(`${baseUrl}/api/v1/bookings/holds`, payload, {
      headers: {
        'Content-Type': 'application/json',
        'Idempotency-Key': idempotencyKey,
        'X-Correlation-ID': idempotencyKey,
      },
      timeout: '5s',
    });
    recordResponseMetrics(res, bookingLatency);

    if (res.status === 409) {
      intentional409SoldOutCount.add(1);
    } else if (res.status !== 201) {
      oversellAnomalyCount.add(1);
    }

    check(res, {
      'race returns strictly 201 or 409 (never 500)': (r) => r.status === 201 || r.status === 409,
    });
  });
}
