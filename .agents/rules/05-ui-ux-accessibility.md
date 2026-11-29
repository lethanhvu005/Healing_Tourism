---
trigger: always_on
description: UI/UX, khả năng tiếp cận, SEO
---

# UI/UX, khả năng tiếp cận, SEO

- Phong cách cinematic nature + glassmorphism + editorial typography cho home/explore; checkout/admin ưu tiên rõ ràng, ít hiệu ứng. Tôn trọng design system có sẵn, dùng tokens, component tái sử dụng. Không sao chép thương hiệu/hình ảnh thiếu quyền. Không phụ thuộc vào ảnh mẫu bên ngoài.
- Multi-page routing, deep links, refresh/back-forward, semantic HTML, metadata riêng, sitemap/canonical/robots đúng; không index private routes. Structured data chỉ phản ánh dữ liệu thật, không bịa review.
- Mobile-first, kiểm tra 360/390/768/1024/1440px, không overflow; keyboard/focus, label, error association, live announcements, contrast WCAG 2.2 AA, reduced motion, alt text. Không chỉ dùng màu biểu thị trạng thái.
- Loading, empty, error, offline/retry, 403/404/500, disabled và success state; form không mất dữ liệu vô cớ. Search filters đồng bộ URL; booking hiển thị giá cuối, điều kiện, chính sách trước confirm. Không dùng dark patterns.
- Ảnh responsive srcset/sizes, kích thước cố định chống CLS, AVIF/WebP khi phù hợp, chỉ ưu tiên hero LCP, lazy load ảnh dưới fold, không autoplay nặng. Giảm JS client, không làm animation cản thao tác.
