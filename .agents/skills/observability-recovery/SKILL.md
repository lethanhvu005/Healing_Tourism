---
name: observability-recovery
description: Builds monitoring, alerting, SLOs, incident response, backup and recovery procedures.
---

# observability-recovery

## Quy trình

1. Define critical user journeys and SLI/SLO. Instrument request rate/errors/duration, DB pool/locks, queue lag, booking holds, payment discrepancies and uptime. Correlate logs/traces via IDs; exclude PII/secrets.
2. Configure health/readiness, actionable alerts and ownership. Set burn-rate/error/latency thresholds from observed baseline; avoid excessive alerts.
3. Plan encrypted backups and retention, verify provider RPO/RTO support; restore to isolated environment and validate orders, payments, capacity and audit. Never overwrite prod as a test.
4. Prepare incident runbook: detect/triage, protect data, limit traffic or disable affected mutations, communicate, recover and reconcile. Use approved rollback/restore; preserve evidence.
5. Record drill duration, achieved RPO/RTO, monitoring coverage and gaps. Review after incidents; do not claim recovery ability without a drill.

## Kết thúc
Áp dụng Rules của workspace. Báo cáo file đã thay đổi, bằng chứng kiểm tra, giới hạn, rủi ro và bước tiếp theo. Không đánh dấu đạt nếu chưa xác minh.
