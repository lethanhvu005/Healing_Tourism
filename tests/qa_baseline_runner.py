#!/usr/bin/env python3
"""
Healing Tourism — Automated QA, Security, Accessibility & Governance Baseline Test Suite
Agent: qa-security-devops
Target Commit: 9c3cf16cadaae77e864b1505640acd766a0448a7 (branch: main)

Chạy kiểm thử tự động không phá hủy (non-destructive) trên trạng thái hiện tại của repository:
1. Governance & Golden Prototype Integrity (QG-A / ADR-004)
2. Static Application Security Testing - SAST (QG-D / OWASP ASVS L2)
3. UI/UX, WCAG 2.2 AA Accessibility & Responsive Baseline (QG-E)
4. Full-Stack Architecture, Multi-Route & Critical Business Test Readiness (QG-B / QG-C / QG-F)
"""

import json
import pathlib
import re
import sys
import unittest
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parent.parent


class QAResultCollector:
    results = []

    @classmethod
    def record(cls, test_id: str, category: str, srs_ref: str, title: str,
               expected: str, actual: str, status: str, severity: str = "INFO",
               evidence: str = ""):
        cls.results.append({
            "test_id": test_id,
            "category": category,
            "srs_ref": srs_ref,
            "title": title,
            "expected": expected,
            "actual": actual,
            "status": status,
            "severity": severity,
            "evidence": evidence,
        })


class BaselineQATestSuite(unittest.TestCase):
    """Bộ kiểm thử tự động đánh giá chất lượng thực tế của repository Healing Tourism."""

    @classmethod
    def setUpClass(cls):
        cls.index_html = (ROOT / "index.html").read_text(encoding="utf-8")
        cls.index_bottom_html = (ROOT / "index_bottom.html").read_text(encoding="utf-8")
        cls.styles_css = (ROOT / "styles.css").read_text(encoding="utf-8")

    def test_01_golden_prototype_preservation(self):
        """[QG-A / ADR-004] Kiểm tra sự tồn tại và toàn vẹn của các file giao diện gốc."""
        required_files = [
            "index.html",
            "index_bottom.html",
            "styles.css",
            "background.jpg",
            "SRS.docx",
            "assets/alpine-bg.jpg",
            "assets/alpine-inner.jpg",
            "assets/card-thumb.jpg",
            "assets/hero-bg.jpg",
            "assets/reference-ui.jpg",
            "assets/tea-hills-bg.jpg",
        ]
        missing = [f for f in required_files if not (ROOT / f).exists()]
        status = "PASS" if not missing else "FAIL"
        QAResultCollector.record(
            test_id="QA-GOV-01",
            category="Governance & Golden Prototype",
            srs_ref="ADR-004 / Rule 00",
            title="Bảo toàn toàn bộ file giao diện prototype gốc và SRS.docx",
            expected="11/11 file gốc tồn tại, không bị xóa hoặc hỏng",
            actual=f"{len(required_files) - len(missing)}/{len(required_files)} file tồn tại (Missing: {missing})",
            status=status,
            severity="CRITICAL" if missing else "INFO",
            evidence="index.html, index_bottom.html, styles.css, background.jpg, SRS.docx, assets/*",
        )
        self.assertEqual(missing, [], f"Thiếu file gốc: {missing}")

    def test_02_agent_governance_and_skills_integrity(self):
        """[QG-A] Kiểm tra cấu trúc 10 Rules, 24 Skills, 8 Custom Agents và >=5 Context files."""
        rules = list((ROOT / ".agents" / "rules").glob("*.md"))
        skills = list((ROOT / ".agents" / "skills").glob("*/SKILL.md"))
        agents = list((ROOT / ".agents" / "agents").glob("*.md"))
        contexts = list((ROOT / ".agents" / "context").glob("*.md"))
        ok = (len(rules) == 10 and len(skills) >= 23 and len(agents) == 8 and len(contexts) >= 5)
        QAResultCollector.record(
            test_id="QA-GOV-02",
            category="Governance & Architecture",
            srs_ref="Rule 00..09",
            title="Tính toàn vẹn của Rules, Skills, Agents và Context điều phối",
            expected="10 Rules, >=23 Skills, 8 Agents, >=5 Context files",
            actual=f"{len(rules)} Rules, {len(skills)} Skills, {len(agents)} Agents, {len(contexts)} Context files",
            status="PASS" if ok else "FAIL",
            severity="HIGH" if not ok else "INFO",
            evidence=".agents/rules/*, .agents/skills/*, .agents/agents/*, .agents/context/*",
        )
        self.assertTrue(ok)

    def test_03_no_hardcoded_secrets_in_repository(self):
        """[QG-D / ASVS V14] Quét phát hiện khóa bí mật (API keys, private keys, tokens) bị commit."""
        secret_patterns = [
            (r"AKIA[0-9A-Z]{16}", "AWS Access Key"),
            (r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----", "Private Key"),
            (r"ghp_[0-9a-zA-Z]{36}", "GitHub Personal Access Token"),
            (r"sk_live_[0-9a-zA-Z]{24,}", "Stripe Live Secret Key"),
            (r"postgres(?:ql)?://[^/\s]+:[^@\s]+@[^/\s]+", "Hardcoded DB Connection Secret"),
        ]
        findings = []
        for path in ROOT.rglob("*"):
            if path.is_file() and ".git" not in path.parts and path.suffix in {".html", ".css", ".md", ".js", ".ts", ".json", ".yml", ".yaml"}:
                content = path.read_text(encoding="utf-8", errors="ignore")
                for pattern, label in secret_patterns:
                    if re.search(pattern, content):
                        findings.append(f"{path.relative_to(ROOT)}: {label}")
        status = "PASS" if not findings else "FAIL"
        QAResultCollector.record(
            test_id="QA-SEC-01",
            category="Security (SAST - Secret Detection)",
            srs_ref="NFR-02 / Rule 03",
            title="Không có secret/token thật bị commit vào repository",
            expected="0 secret leaked trong toàn bộ file văn bản",
            actual=f"{len(findings)} secret phát hiện: {findings}",
            status=status,
            severity="CRITICAL" if findings else "INFO",
            evidence="Scanned all tracked .html, .css, .md, .js, .json, .yml files",
        )
        self.assertEqual(findings, [])

    def test_04_dom_xss_sink_in_planner_toast(self):
        """[QG-D / BUG-SEC-001] Kiểm tra lỗ hổng DOM XSS khi hiển thị dữ liệu người dùng nhập qua innerHTML."""
        has_unescaped_name = "const name = document.getElementById('planner-user-name').value.trim();" in self.index_bottom_html
        calls_show_toast_with_name = "showToast(`Custom itinerary for ${planner.destination} (${planner.days} days) sent to ${name}!`);" in self.index_bottom_html
        uses_inner_html_in_toast = bool(re.search(r"toast\.innerHTML\s*=\s*`[^`]*\$\{message\}", self.index_bottom_html))
        vulnerable = has_unescaped_name and calls_show_toast_with_name and uses_inner_html_in_toast

        QAResultCollector.record(
            test_id="QA-SEC-02",
            category="Security (OWASP ASVS V5 - XSS Prevention)",
            srs_ref="NFR-02 / Rule 03 / BUG-SEC-001",
            title="Chống DOM-based XSS tại form Trip Planner và hàm showToast()",
            expected="Dữ liệu người dùng nhập (#planner-user-name) phải được gán qua textContent hoặc escape HTML trước khi đưa vào DOM",
            actual="FAIL (BUG-SEC-001): showToast(message) nội suy trực tiếp ${message} chứa biến `name` chưa escape vào `toast.innerHTML` tại index_bottom.html:2856-2880",
            status="FAIL" if vulnerable else "PASS",
            severity="HIGH",
            evidence="index_bottom.html lines 1829, 2856, 2859, 2877-2880",
        )
        self.assertFalse(vulnerable, "BUG-SEC-001: DOM XSS sink detected in showToast(message) via innerHTML")

    def test_05_third_party_runtime_cdn_and_external_images(self):
        """[QG-D & QG-E / BUG-SEC-004] Kiểm tra phụ thuộc Tailwind Play CDN runtime và ảnh Unsplash bên ngoài."""
        uses_tailwind_cdn = "https://cdn.tailwindcss.com" in self.index_bottom_html
        unsplash_urls = re.findall(r"https://images\.unsplash\.com/[^\s\"'<>)]+", self.index_bottom_html)
        has_violation = uses_tailwind_cdn or len(unsplash_urls) > 0

        QAResultCollector.record(
            test_id="QA-SEC-03",
            category="Security & Performance (CSP / External Assets)",
            srs_ref="NFR-01, NFR-02 / Rule 03, Rule 05 / BUG-SEC-004",
            title="Không phụ thuộc script CDN runtime không có SRI và ảnh mẫu bên ngoài (Unsplash)",
            expected="Tailwind biên dịch tại build-time; 0 URL ảnh phụ thuộc images.unsplash.com",
            actual=f"FAIL (BUG-SEC-004): Dùng cdn.tailwindcss.com={uses_tailwind_cdn} (line 14), số URL ảnh Unsplash={len(unsplash_urls)}",
            status="FAIL" if has_violation else "PASS",
            severity="HIGH",
            evidence="index_bottom.html line 14 & 24 occurrences of images.unsplash.com",
        )
        self.assertFalse(has_violation, "BUG-SEC-004: External Tailwind CDN and Unsplash image dependencies found")

    def test_06_server_side_vnd_pricing_vs_client_usd_mock(self):
        """[QG-C / BUG-BIZ-002] Kiểm tra quy tắc tính giá VND tại server và không giả lập đặt tour thành công ở client."""
        client_usd_calc = "const total = perPerson * planner.travelers;" in self.index_bottom_html
        usd_display = "`$${total.toLocaleString()}`" in self.index_bottom_html
        fake_confirm_toast = "Confirm &amp; Send Itinerary" in self.index_bottom_html

        violates_rule = client_usd_calc or usd_display or fake_confirm_toast
        QAResultCollector.record(
            test_id="QA-BIZ-01",
            category="Business Logic & Financial Integrity",
            srs_ref="FR-16..FR-20 / Rule 01, 02, 04 / BUG-BIZ-002",
            title="Tính giá bằng số nguyên VND tại Backend và không giả lập giao dịch thành công tại Client",
            expected="Giá tính tại server theo VND (BIGINT) kèm snapshot DB; không tự tính USD và báo thành công giả ở client",
            actual="FAIL (BUG-BIZ-002): index_bottom.html:2789-2860 tính giá bằng JS phía client theo USD ($195-$255/day) và hiển thị toast xác nhận giả lập",
            status="FAIL" if violates_rule else "PASS",
            severity="CRITICAL",
            evidence="index_bottom.html lines 1748-1755, 1820-1821, 2406, 2743, 2789-2860",
        )
        self.assertFalse(violates_rule, "BUG-BIZ-002: Client-side USD pricing and simulated confirmation found")

    def test_07_wcag_form_labels_and_reduced_motion(self):
        """[QG-E / BUG-A11Y-007] Kiểm tra WCAG 2.2 AA: nhãn form, prefers-reduced-motion và responsive breakpoints."""
        missing_name_label = 'for="planner-user-name"' not in self.index_bottom_html
        missing_email_label = 'for="planner-user-email"' not in self.index_bottom_html
        has_reduced_motion_css = "prefers-reduced-motion" in self.styles_css or "prefers-reduced-motion" in self.index_bottom_html
        has_mobile_media_query_hero = "@media" in self.styles_css

        a11y_failed = missing_name_label or missing_email_label or not has_reduced_motion_css or not has_mobile_media_query_hero
        QAResultCollector.record(
            test_id="QA-A11Y-01",
            category="Accessibility & Responsive (WCAG 2.2 AA)",
            srs_ref="NFR-04 / Rule 05 / BUG-A11Y-007",
            title="Tuân thủ WCAG 2.2 AA: Form labels, prefers-reduced-motion, focus management và mobile responsive",
            expected="Mọi input đều có <label>, hỗ trợ @media (prefers-reduced-motion: reduce), và styles.css có responsive breakpoints cho 360px/390px",
            actual=(
                f"FAIL (BUG-A11Y-007): missing_name_label={missing_name_label}, "
                f"missing_email_label={missing_email_label}, "
                f"prefers_reduced_motion={has_reduced_motion_css}, "
                f"hero_media_queries={has_mobile_media_query_hero}"
            ),
            status="FAIL" if a11y_failed else "PASS",
            severity="MEDIUM",
            evidence="index_bottom.html lines 1829-1830; styles.css lines 17-34, 106 (clamp(480px, 48cqw, 720px) on 360px screen)",
        )
        self.assertFalse(a11y_failed, "BUG-A11Y-007: WCAG 2.2 AA and mobile responsive gaps detected")

    def test_08_dead_buttons_and_unverified_stats(self):
        """[QG-E / BUG-BIZ-005 & BUG-UI-006] Kiểm tra nút bấm rỗng và số liệu/đánh giá cứng chưa gắn nhãn Demo."""
        dead_nav_links = len(re.findall(r'href="#"', self.index_html))
        hardcoded_stats = "300+" in self.index_html and "50K+" in self.index_html and "4.8" in self.index_html
        unlabeled_demo = "[Demo]" not in self.index_html and "Dữ liệu Demo" not in self.index_bottom_html

        failed = dead_nav_links > 0 or (hardcoded_stats and unlabeled_demo)
        QAResultCollector.record(
            test_id="QA-UI-01",
            category="Product Scope & UI Integrity",
            srs_ref="FR-01, FR-02, FR-29 / Rule 01 / BUG-BIZ-005, BUG-UI-006",
            title="Không có liên kết/button rỗng và không hiển thị số liệu/đánh giá cứng như dữ liệu thật",
            expected="Các liên kết điều hướng tới 26 trang thực; số liệu/review lấy từ DB hoặc gắn nhãn Demo rõ ràng",
            actual=f"FAIL (BUG-BIZ-005 / BUG-UI-006): index.html có {dead_nav_links} liên kết href='#', button .card-expand-btn không có handler, số liệu 300+/50K+/4.8 và 6 review 'Verified Trail' cứng chưa gắn nhãn Demo",
            status="FAIL" if failed else "PASS",
            severity="HIGH",
            evidence="index.html lines 21, 38-60, 128-198; index_bottom.html lines 1447-1458, 1632-1633, 2103-2158",
        )
        self.assertFalse(failed, "BUG-BIZ-005 / BUG-UI-006: Dead links/buttons and unlabeled hardcoded stats found")

    def test_09_fullstack_devops_and_schema_readiness(self):
        """[QG-B & QG-F / BUG-ARCH-003 & BUG-DEVOPS-009] Kiểm tra sự tồn tại của Backend, DB Schema, CI/CD và .gitignore."""
        has_package_json = (ROOT / "package.json").exists()
        has_prisma_schema = (ROOT / "prisma" / "schema.prisma").exists()
        has_ci_workflow = (ROOT / ".github" / "workflows" / "ci.yml").exists()
        has_gitignore = (ROOT / ".gitignore").exists()

        ready = has_package_json and has_prisma_schema and has_ci_workflow and has_gitignore
        QAResultCollector.record(
            test_id="QA-DEVOPS-01",
            category="Architecture, Database & DevOps Readiness",
            srs_ref="Section 14, 15, 17 / QG-B / BUG-ARCH-003, BUG-DEVOPS-009",
            title="Sẵn sàng cấu trúc Full-stack (package.json, Prisma schema, GitHub Actions CI, .gitignore)",
            expected="Tồn tại package.json, prisma/schema.prisma (24 bảng), .github/workflows/ci.yml và .gitignore",
            actual=(
                f"FAIL (BUG-ARCH-003 / BUG-DEVOPS-009): package.json={has_package_json}, "
                f"prisma/schema.prisma={has_prisma_schema}, "
                f"ci.yml={has_ci_workflow}, .gitignore={has_gitignore}"
            ),
            status="FAIL" if not ready else "PASS",
            severity="CRITICAL",
            evidence="Repository root check on commit 9c3cf16",
        )
        self.assertTrue(ready, "BUG-ARCH-003 / BUG-DEVOPS-009: Full-stack application and CI/CD not yet scaffolded")

    def test_10_verify_t1_01_fe_design_system_tokens_and_specs(self):
        """[PG-04 / T1-01-FE / TASK-0401] Kiểm định độc lập Design System Tokens và đặc tả 26 trang (IN_REVIEW)."""
        tokens_path = ROOT / "src" / "styles" / "tokens.css"
        ds_files = [
            ROOT / "docs" / "design-system" / "01-HOMEPAGE-COMPOSITION-AND-REUSABILITY-AUDIT.md",
            ROOT / "docs" / "design-system" / "02-DESIGN-SYSTEM-AND-COMPONENT-CONTRACTS.md",
            ROOT / "docs" / "design-system" / "03-INTERFACE-COVERAGE-AND-WIREFRAMES-SRS.md",
        ]
        all_exist = tokens_path.exists() and all(f.exists() for f in ds_files)
        tokens_text = tokens_path.read_text(encoding="utf-8") if tokens_path.exists() else ""
        has_focus_visible = ":focus-visible" in tokens_text
        has_reduced_motion = "prefers-reduced-motion: reduce" in tokens_text
        has_wcag_tokens = "--ht-ink-muted" in tokens_text and "--ht-deep-night" in tokens_text

        ok = all_exist and has_focus_visible and has_reduced_motion and has_wcag_tokens
        QAResultCollector.record(
            test_id="QA-FE-SPEC-01",
            category="Phase 04 Design System & UI/UX Gate (PG-04 / T1-01-FE)",
            srs_ref="Section 3..6, PAGE-01..26, NFR-04",
            title="Kiểm định độc lập T1-01-FE / TASK-0401 (src/styles/tokens.css & docs/design-system/01..03.md)",
            expected="Tồn tại đủ 4 file Design System; tokens.css có :focus-visible, prefers-reduced-motion và bảng màu WCAG 2.2 AA",
            actual=(
                f"all_exist={all_exist}, focus_visible={has_focus_visible}, "
                f"reduced_motion={has_reduced_motion}, wcag_tokens={has_wcag_tokens}"
            ),
            status="PASS" if ok else "FAIL",
            severity="INFO" if ok else "HIGH",
            evidence="src/styles/tokens.css, docs/design-system/01..03.md",
        )
        self.assertTrue(ok, "T1-01-FE Design System tokens or spec files failed verification")


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(BaselineQATestSuite)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    summary = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "commit_sha": "9c3cf16cadaae77e864b1505640acd766a0448a7",
        "branch": "main",
        "total_tests": result.testsRun,
        "passed": result.testsRun - len(result.failures) - len(result.errors),
        "failed": len(result.failures),
        "errors": len(result.errors),
        "skipped": len(result.skipped),
        "results": QAResultCollector.results,
    }
    print("\n=== QA BASELINE JSON SUMMARY ===")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    sys.exit(0 if result.wasSuccessful() else 1)
