---
trigger: always_on
description: Bảo mật, phân quyền và quyền riêng tư
---

# Bảo mật, phân quyền và quyền riêng tư

- Security-by-design; dùng OWASP ASVS Level 2 làm mục tiêu kiểm chứng, OWASP Top 10 làm checklist bổ sung. Không tuyên bố chứng nhận. Threat model cho auth, object/tenant access, booking, webhook, uploads, admin và privacy.
- Deny by default; quyền server-side theo role + ownership + tenant. Không tin client role, giá, trạng thái. MFA cho admin; session expiry/revocation; password hash bằng thư viện chuẩn; cookie HttpOnly/Secure/SameSite phù hợp, CSRF protection theo mô hình auth. Rate limit auth, reset, search, hold và API nhạy cảm; phản hồi không lộ tài khoản.
- Parameterized queries; output escaping; sanitize rich text bằng allowlist; CSP có kiểm thử, HSTS production, frame-ancestors, Referrer-Policy, CORS allowlist. Kiểm tra outbound URL chống SSRF; upload giới hạn size/type, xác minh nội dung, tên ngẫu nhiên, storage private cho dữ liệu nhạy cảm.
- Secret chỉ qua environment/secret manager; không commit, log, gửi prompt hoặc expose client. Tách credentials và quyền tối thiểu theo môi trường; rotate nếu nghi rò rỉ. Không lưu PAN/CVV, dùng hosted payment flow.
- Thu thập dữ liệu tối thiểu, retention/delete/export có kiểm soát, consent marketing riêng, không ghi PII/token vào log. Audit log thao tác nhạy cảm, actor/target/time/request ID; bảo vệ log khỏi sửa và hạn chế quyền đọc.
- Chỉ kiểm thử bảo mật trên môi trường được cấp phép; không chạy scan chủ động lên hệ thống bên ngoài. Block release nếu lỗi nghiêm trọng/cao chưa xử lý hoặc rủi ro chưa được phê duyệt.
