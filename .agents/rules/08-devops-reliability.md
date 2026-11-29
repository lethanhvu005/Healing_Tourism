---
trigger: always_on
description: Vận hành, quan sát và khôi phục
---

# Vận hành, quan sát và khôi phục

- Dev/staging/prod tách secrets, DB, storage và payment. CI/CD build artifact tái lập, least privilege, review protected branch. IaC hoặc cấu hình versioned khi phù hợp. Health/readiness checks không lộ thông tin; rollout có kiểm tra và rollback.
- Mục tiêu SLO đề xuất 99,9% tháng cho luồng chính, RPO 15 phút, RTO 60 phút; phải xác minh hạ tầng hỗ trợ và diễn tập. Không hứa SLA chỉ dựa vào thiết kế. Backup mã hóa, retention, restore drill, kiểm chứng toàn vẹn booking/payment.
- Structured logs có correlation ID, metrics RED (rate/errors/duration), saturation, traces khi phù hợp; cảnh báo SLO burn, 5xx, latency, DB pool, queue lag, payment reconciliation, booking exceptions. Không PII/secret trong telemetry.
- Runbook cho outage, provider down, DB saturation, webhook delay, oversell anomaly, rollback. Freeze risky changes trong incident, ưu tiên bảo toàn dữ liệu; thông báo trạng thái trung thực. Chi phí/quota phải theo dõi và có alert.
