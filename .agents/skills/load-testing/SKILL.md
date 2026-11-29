---
name: load-testing
description: Plans and executes authorized staging capacity tests for 1000 concurrent active users and 2000-user spikes.
---

# load-testing

## Quy trình

1. Use only explicitly authorized staging target, synthetic dataset/accounts, sandbox payments, email sink and disabled real outbound integrations. Require an operator-defined test window, max traffic/cost and abort limits. Never target public production by default.
2. Define CCU as active virtual user sessions with realistic think time. Estimate RPS via measured cycle time; separate browsing and writes. Initial workload assumption: 70% catalog/search, 20% detail, 8% booking/hold, 2% sandbox payment/status; adjust to measured traffic and document.
3. Use repo-compatible k6/Locust or equivalent. Smoke at 10 VUs, step 100/250/500/1000, hold target 20–30 min; only after safe pass and approval test brief 2000 spike and a 1–2h soak. Stop on sustained error >2%, excessive latency, resource saturation or integrity anomalies. Use synthetic departure pools sized for normal traffic and separate last-seat race scenario.
4. Measure throughput, p95/p99, error rate, DB locks/connections, CPU/memory, queue lag, cache hit, provider stub latency and cost. Verify no duplicate bookings/payment effects, oversell or orphan holds. Separate intentional 4xx/sold-out from 5xx/timeouts; report all categories.
5. Acceptance target at 1000: reads p95 <=300ms, booking internal p95 <=800ms, errors <0.5%, zero integrity failures; spike recovery with no corruption. If failed, profile, fix and retest. Report exact config, achieved VUs/RPS, environment, duration, results and gaps; never claim load passed without actual measurement.

## Kết thúc
Áp dụng Rules của workspace. Báo cáo file đã thay đổi, bằng chứng kiểm tra, giới hạn, rủi ro và bước tiếp theo. Không đánh dấu đạt nếu chưa xác minh.
