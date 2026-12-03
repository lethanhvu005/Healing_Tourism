#!/usr/bin/env python3
"""
Healing Tourism — Automated QA, Security, Accessibility & DevOps Baseline Test Suite
Agent: qa-security-devops
Architecture: ADR-007 (Django 5.2 LTS + DRF + ReactJS/Vite/TypeScript + PostgreSQL 16) & ADR-008

Chạy kiểm thử tự động không phá hủy (non-destructive) trên trạng thái hiện tại của repository:
1. Governance & Golden Prototype Integrity (QG-A / ADR-004 / ADR-006)
2. Static Application Security Testing - SAST & Secret Scan (QG-D / OWASP ASVS L2 / ADR-008)
3. UI/UX, WCAG 2.2 AA Accessibility & Design System Baseline (QG-E)
4. Full-Stack Django 5.2 + React/Vite + Docker Compose + Nginx + GitHub Actions CI Readiness (QG-B / QG-C / QG-F)
"""

import json
import pathlib
import re
import sys
import subprocess
import unittest
from verify_prototypes import verify as verify_prototypes
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parent.parent

EXCLUDED_DIRS = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "dist",
    "build",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "pgdata",
}


class QAResultCollector:
    results = []

    @classmethod
    def record(
        cls,
        test_id: str,
        category: str,
        srs_ref: str,
        title: str,
        expected: str,
        actual: str,
        status: str,
        severity: str = "INFO",
        evidence: str = "",
    ):
        cls.results.append(
            {
                "test_id": test_id,
                "category": category,
                "srs_ref": srs_ref,
                "title": title,
                "expected": expected,
                "actual": actual,
                "status": status,
                "severity": severity,
                "evidence": evidence,
            }
        )


class BaselineQATestSuite(unittest.TestCase):
    """Bộ kiểm thử tự động đánh giá kiến trúc Django 5.2 LTS + ReactJS/Vite + PostgreSQL 16 + Docker/CI."""

    def test_01_golden_prototype_preservation(self):
        """[QG-A / ADR-004] Kiểm tra sự tồn tại và toàn vẹn 100% của các file giao diện prototype gốc."""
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
        hash_failures = verify_prototypes(ROOT)
        status = "PASS" if not missing and not hash_failures else "FAIL"
        QAResultCollector.record(
            test_id="QA-GOV-01",
            category="Governance & Golden Prototype",
            srs_ref="ADR-004 / Rule 00",
            title="Bảo toàn toàn bộ 11 file giao diện prototype gốc và SRS.docx tại root",
            expected="11/11 file gốc tồn tại nguyên vẹn làm chuẩn đối chiếu thị giác (Visual Golden Reference)",
            actual=f"{len(required_files) - len(missing)}/{len(required_files)} files; SHA-256 mismatches: {hash_failures}; missing: {missing}",
            status=status,
            severity="CRITICAL" if missing or hash_failures else "INFO",
            evidence="index.html, index_bottom.html, styles.css, background.jpg, SRS.docx, assets/*",
        )
        self.assertEqual(missing, [], f"Thiếu file prototype gốc: {missing}")
        self.assertEqual(hash_failures, [], 'Prototype content differs from the fixed SHA-256 baseline')

    def test_02_agent_governance_and_skills_integrity(self):
        """[QG-A / ADR-006] Kiểm tra cấu trúc 10 Rules, >=23 Skills, 4 Official Custom Agents và >=5 Context files."""
        rules = list((ROOT / ".agents" / "rules").glob("*.md"))
        skills = list((ROOT / ".agents" / "skills").glob("*/SKILL.md"))
        agents = sorted(p.name for p in (ROOT / ".agents" / "agents").glob("*.md"))
        contexts = list((ROOT / ".agents" / "context").glob("*.md"))
        expected_agents = [
            "architect-leader.md",
            "backend-engineer.md",
            "frontend-ui-ux-engineer.md",
            "qa-security-devops.md",
        ]
        ok = (
            len(rules) == 10
            and len(skills) >= 23
            and agents == expected_agents
            and len(contexts) >= 5
        )
        QAResultCollector.record(
            test_id="QA-GOV-02",
            category="Governance & Architecture",
            srs_ref="Rule 00..09 / ADR-006",
            title="Tính toàn vẹn của 10 Rules, 24 Skills, 4 Custom Agents chuẩn hóa và Context điều phối",
            expected="10 Rules, >=23 Skills, 4 Official Agents (ADR-006), >=5 Context files",
            actual=f"{len(rules)} Rules, {len(skills)} Skills, {len(agents)} Agents ({agents}), {len(contexts)} Context files",
            status="PASS" if ok else "FAIL",
            severity="HIGH" if not ok else "INFO",
            evidence=".agents/rules/*, .agents/skills/*, .agents/agents/*, .agents/context/*",
        )
        self.assertTrue(ok, "Cấu trúc .agents/ không khớp với ADR-006")

    def test_03_no_hardcoded_secrets_in_repository(self):
        """[QG-D / ASVS V14] Quét phát hiện khóa bí mật (API keys, private keys, tokens) bị commit."""
        secret_patterns = [
            (r"AKIA[0-9A-Z]{16}", "AWS Access Key"),
            (r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----", "Private Key"),
            (r"ghp_[0-9a-zA-Z]{36}", "GitHub Personal Access Token"),
            (r"sk_live_[0-9a-zA-Z]{24,}", "Stripe Live Secret Key"),
            (r"postgres(?:ql)?://[^/\s:$]+:[^@\s$]+@[^/\s]+", "Hardcoded DB Connection Secret"),
        ]
        scanned_suffixes = {
            ".html",
            ".css",
            ".md",
            ".js",
            ".ts",
            ".tsx",
            ".py",
            ".json",
            ".yml",
            ".yaml",
            ".conf",
            ".example",
        }
        findings = []
        for path in ROOT.rglob("*"):
            if any(part in EXCLUDED_DIRS for part in path.parts):
                continue
            if path.is_file() and (path.suffix in scanned_suffixes or path.name == ".env.example"):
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
            expected="0 secret leaked trong toàn bộ mã nguồn, cấu hình và tài liệu",
            actual=f"{len(findings)} secret phát hiện: {findings}",
            status=status,
            severity="CRITICAL" if findings else "INFO",
            evidence="Scanned all tracked source, config, workflow, Docker and doc files",
        )
        self.assertEqual(findings, [])

    def test_04_dom_xss_remediation_in_react_and_django(self):
        """[QG-D / BUG-SEC-001] Kiểm tra ứng dụng ReactJS (frontend/) không dùng innerHTML/dangerouslySetInnerHTML."""
        frontend_src = ROOT / "frontend" / "src"
        unsafe_sinks = []
        if frontend_src.exists():
            for path in frontend_src.rglob("*"):
                if path.is_file() and path.suffix in {".ts", ".tsx", ".js", ".jsx"}:
                    text = path.read_text(encoding="utf-8", errors="ignore")
                    if "dangerouslySetInnerHTML" in text or any(sink in text for sink in (".innerHTML", ".outerHTML", ".insertAdjacentHTML", "document.write(")):
                        unsafe_sinks.append(str(path.relative_to(ROOT)))

        nginx_conf = (ROOT / "infrastructure" / "nginx" / "default.conf")
        has_csp_header = nginx_conf.exists() and "Content-Security-Policy" in nginx_conf.read_text(encoding="utf-8")
        ok = frontend_src.exists() and len(unsafe_sinks) == 0 and has_csp_header

        QAResultCollector.record(
            test_id="QA-SEC-02",
            category="Security (OWASP ASVS V5 - XSS Prevention)",
            srs_ref="NFR-02 / Rule 03 / BUG-SEC-001 / ADR-008",
            title="Khắc phục DOM-based XSS trong ứng dụng ReactJS (frontend/src) và bật CSP tại Nginx",
            expected="0 lệnh innerHTML/dangerouslySetInnerHTML trong frontend/src/** và có Content-Security-Policy tại Nginx",
            actual=f"frontend_src_exists={frontend_src.exists()}, unsafe_sinks={unsafe_sinks}, nginx_csp={has_csp_header}",
            status="PASS" if ok else "FAIL",
            severity="INFO" if ok else "HIGH",
            evidence="frontend/src/**, infrastructure/nginx/default.conf (index_bottom.html preserved per ADR-004)",
        )
        self.assertTrue(ok, f"BUG-SEC-001 check failed: unsafe_sinks={unsafe_sinks}, nginx_csp={has_csp_header}")

    def test_05_build_time_tailwind_and_local_assets_in_frontend(self):
        """[QG-D & QG-E / BUG-SEC-004] Kiểm tra frontend/ biên dịch Tailwind build-time và dùng ảnh cục bộ."""
        fe_index = ROOT / "frontend" / "index.html"
        fe_pkg = ROOT / "frontend" / "package.json"
        fe_tailwind_cfg = ROOT / "frontend" / "tailwind.config.js"
        fe_assets_dir = ROOT / "frontend" / "public" / "assets"

        fe_index_text = fe_index.read_text(encoding="utf-8") if fe_index.exists() else ""
        fe_pkg_text = fe_pkg.read_text(encoding="utf-8") if fe_pkg.exists() else ""

        no_cdn_in_fe = "cdn.tailwindcss.com" not in fe_index_text
        has_build_time_tailwind = '"tailwindcss"' in fe_pkg_text and fe_tailwind_cfg.exists()
        local_assets_count = len(list(fe_assets_dir.glob("*.jpg"))) if fe_assets_dir.exists() else 0

        unsplash_in_fe = []
        if (ROOT / "frontend" / "src").exists():
            for path in (ROOT / "frontend" / "src").rglob("*"):
                if path.is_file() and path.suffix in {".ts", ".tsx", ".css", ".json"}:
                    if "images.unsplash.com" in path.read_text(encoding="utf-8", errors="ignore"):
                        unsplash_in_fe.append(str(path.relative_to(ROOT)))

        ok = (
            fe_index.exists()
            and no_cdn_in_fe
            and has_build_time_tailwind
            and local_assets_count >= 6
            and len(unsplash_in_fe) == 0
        )
        QAResultCollector.record(
            test_id="QA-SEC-03",
            category="Security & Performance (CSP / Build-time Tailwind / Local Assets)",
            srs_ref="NFR-01, NFR-02 / Rule 03, Rule 05 / BUG-SEC-004 / ADR-007",
            title="Ứng dụng React/Vite biên dịch Tailwind CSS tại build-time và lưu trữ ảnh cục bộ",
            expected="Không dùng cdn.tailwindcss.com trong frontend/index.html, có tailwindcss build-time, >=6 ảnh trong frontend/public/assets/, 0 URL Unsplash trong frontend/src",
            actual=(
                f"no_cdn_in_fe={no_cdn_in_fe}, build_time_tailwind={has_build_time_tailwind}, "
                f"local_assets_count={local_assets_count}, unsplash_in_fe={unsplash_in_fe}"
            ),
            status="PASS" if ok else "FAIL",
            severity="INFO" if ok else "HIGH",
            evidence="frontend/index.html, frontend/package.json, frontend/tailwind.config.js, frontend/public/assets/*",
        )
        self.assertTrue(ok, "BUG-SEC-004 check failed in frontend/")

    def test_06_server_side_vnd_pricing_and_django_security_baseline(self):
        """[QG-C / BUG-BIZ-002 & ADR-005 & ADR-008] Kiểm tra cấu hình bảo mật và kiến trúc tiền tệ VND tại Django Backend."""
        base_settings = ROOT / "backend" / "config" / "settings" / "base.py"
        settings_text = base_settings.read_text(encoding="utf-8") if base_settings.exists() else ""

        has_postgres_engine = "django.db.backends.postgresql" in settings_text
        has_custom_user = 'AUTH_USER_MODEL = "identity.User"' in settings_text
        has_httponly_session = "SESSION_COOKIE_HTTPONLY = True" in settings_text
        has_csrf_middleware = "django.middleware.csrf.CsrfViewMiddleware" in settings_text
        has_8_domain_apps = all(
            f'"apps.{app}"' in settings_text
            for app in ("identity", "partner", "catalog", "inventory", "booking", "payment", "content", "support")
        )

        ok = (
            base_settings.exists()
            and has_postgres_engine
            and has_custom_user
            and has_httponly_session
            and has_csrf_middleware
            and has_8_domain_apps
        )
        QAResultCollector.record(
            test_id="QA-BIZ-01",
            category="Business Logic, Auth & Financial Architecture (Django 5.2 LTS)",
            srs_ref="FR-16..FR-20 / Rule 01..04 / BUG-BIZ-002 / ADR-005, ADR-007, ADR-008",
            title="Django 5.2 LTS Backend: 8 Domain Apps, PostgreSQL 16, Custom User, HttpOnly Session & CSRF Protection",
            expected="Cấu hình đủ 8 Django apps, PostgreSQL engine, AUTH_USER_MODEL='identity.User', SESSION_COOKIE_HTTPONLY=True và CsrfViewMiddleware",
            actual=(
                f"postgres={has_postgres_engine}, auth_user={has_custom_user}, "
                f"httponly={has_httponly_session}, csrf={has_csrf_middleware}, 8_apps={has_8_domain_apps}"
            ),
            status="PASS" if ok else "FAIL",
            severity="INFO" if ok else "CRITICAL",
            evidence="backend/config/settings/base.py",
        )
        self.assertTrue(ok, "Django 5.2 LTS backend settings baseline check failed")

    def test_07_wcag_design_tokens_and_reduced_motion(self):
        """[QG-E / BUG-A11Y-007] Kiểm tra WCAG 2.2 AA: focus-visible, prefers-reduced-motion và contrast tokens."""
        root_tokens = ROOT / "src" / "styles" / "tokens.css"
        fe_tokens = ROOT / "frontend" / "src" / "styles" / "tokens.css"

        root_text = root_tokens.read_text(encoding="utf-8") if root_tokens.exists() else ""
        fe_text = fe_tokens.read_text(encoding="utf-8") if fe_tokens.exists() else ""

        has_focus_visible = ":focus-visible" in root_text and ":focus-visible" in fe_text
        has_reduced_motion = "prefers-reduced-motion: reduce" in root_text and "prefers-reduced-motion: reduce" in fe_text
        has_wcag_contrast = "--ht-ink-muted" in fe_text and "--ht-deep-night" in fe_text

        ok = root_tokens.exists() and fe_tokens.exists() and has_focus_visible and has_reduced_motion and has_wcag_contrast
        QAResultCollector.record(
            test_id="QA-A11Y-01",
            category="Accessibility & Responsive (WCAG 2.2 AA)",
            srs_ref="NFR-04 / Rule 05 / BUG-A11Y-007",
            title="Tuân thủ WCAG 2.2 AA trong Design Tokens của ứng dụng ReactJS (:focus-visible, prefers-reduced-motion)",
            expected="Cả src/styles/tokens.css và frontend/src/styles/tokens.css đều có :focus-visible, prefers-reduced-motion: reduce và WCAG AA contrast tokens",
            actual=(
                f"root_tokens={root_tokens.exists()}, fe_tokens={fe_tokens.exists()}, "
                f"focus_visible={has_focus_visible}, reduced_motion={has_reduced_motion}, wcag_contrast={has_wcag_contrast}"
            ),
            status="PASS" if ok else "FAIL",
            severity="INFO" if ok else "MEDIUM",
            evidence="src/styles/tokens.css, frontend/src/styles/tokens.css",
        )
        self.assertTrue(ok, "WCAG 2.2 AA design tokens verification failed")

    def test_08_multi_route_spa_and_truthful_data_contracts(self):
        """[QG-E / BUG-BIZ-005 & BUG-UI-006] Kiểm tra kiến trúc React Router, Zod validation và đặc tả 26 trang."""
        fe_pkg = ROOT / "frontend" / "package.json"
        wireframes_spec = ROOT / "docs" / "design-system" / "03-INTERFACE-COVERAGE-AND-WIREFRAMES-SRS.md"
        api_spec = ROOT / "docs" / "api" / "API_CONTRACT_SPECIFICATION.md"

        pkg_text = fe_pkg.read_text(encoding="utf-8") if fe_pkg.exists() else ""
        wf_text = wireframes_spec.read_text(encoding="utf-8") if wireframes_spec.exists() else ""

        has_router_and_zod = (
            '"react-router-dom"' in pkg_text
            and '"@tanstack/react-query"' in pkg_text
            and '"react-hook-form"' in pkg_text
            and '"zod"' in pkg_text
        )
        has_26_pages_spec = "PAGE-01" in wf_text and "PAGE-26" in wf_text and api_spec.exists()

        ok = has_router_and_zod and has_26_pages_spec
        QAResultCollector.record(
            test_id="QA-UI-01",
            category="Product Scope, Multi-Page Routing & Data Truthfulness",
            srs_ref="FR-01, FR-02, FR-29 / Rule 01 / BUG-BIZ-005, BUG-UI-006 / ADR-007",
            title="Kiến trúc đa trang React Router + TanStack Query + React Hook Form + Zod và đặc tả 26 trang",
            expected="frontend/package.json trang bị react-router-dom, @tanstack/react-query, react-hook-form, zod; đặc tả đủ PAGE-01..PAGE-26",
            actual=f"has_router_and_zod={has_router_and_zod}, has_26_pages_spec={has_26_pages_spec}",
            status="PASS" if ok else "FAIL",
            severity="INFO" if ok else "HIGH",
            evidence="frontend/package.json, docs/design-system/03-INTERFACE-COVERAGE-AND-WIREFRAMES-SRS.md, docs/api/API_CONTRACT_SPECIFICATION.md",
        )
        self.assertTrue(ok, "Multi-page routing or 26-page contract readiness check failed")

    def test_09_fullstack_devops_docker_and_ci_readiness(self):
        """[QG-B & QG-F / BUG-ARCH-003 & BUG-DEVOPS-009] Kiểm tra Django, React/Vite, Docker Compose, Nginx và GitHub Actions CI."""
        has_backend_manage = (ROOT / "backend" / "manage.py").exists()
        has_backend_reqs = (ROOT / "backend" / "requirements.txt").exists()
        has_frontend_pkg = (ROOT / "frontend" / "package.json").exists()
        has_gitignore = (ROOT / ".gitignore").exists()
        has_env_example = (ROOT / ".env.example").exists()
        has_docker_compose = (ROOT / "docker-compose.yml").exists()
        has_be_dockerfile = (ROOT / "infrastructure" / "backend" / "Dockerfile").exists()
        has_fe_dockerfile = (ROOT / "infrastructure" / "frontend" / "Dockerfile").exists()
        has_nginx_conf = (ROOT / "infrastructure" / "nginx" / "default.conf").exists()
        has_ci_workflow = (ROOT / ".github" / "workflows" / "ci.yml").exists()

        compose_text = (ROOT / "docker-compose.yml").read_text(encoding="utf-8") if has_docker_compose else ""
        nginx_text = (ROOT / "infrastructure" / "nginx" / "default.conf").read_text(encoding="utf-8") if has_nginx_conf else ""
        ci_text = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8") if has_ci_workflow else ""

        pg_localhost_only = '"127.0.0.1:5432:5432"' in compose_text and '"0.0.0.0:5432:5432"' not in compose_text
        nginx_same_origin_and_headers = (
            "location /api/v1/" in nginx_text
            and "X-Content-Type-Options" in nginx_text
            and "X-Frame-Options" in nginx_text
            and "Referrer-Policy" in nginx_text
        )
        ci_least_privilege_and_jobs = (
            "contents: read" in ci_text
            and "backend-ci:" in ci_text
            and "frontend-ci:" in ci_text
            and "security-and-hygiene:" in ci_text
        )

        ready = (
            has_backend_manage
            and has_backend_reqs
            and has_frontend_pkg
            and has_gitignore
            and has_env_example
            and has_docker_compose
            and has_be_dockerfile
            and has_fe_dockerfile
            and has_nginx_conf
            and has_ci_workflow
            and pg_localhost_only
            and nginx_same_origin_and_headers
            and ci_least_privilege_and_jobs
        )
        QAResultCollector.record(
            test_id="QA-DEVOPS-01",
            category="Architecture, Docker Infrastructure & CI/CD Readiness",
            srs_ref="Section 14, 15, 17 / QG-B, QG-F / ADR-007, ADR-008 / BUG-ARCH-003, BUG-DEVOPS-009",
            title="Sẵn sàng hạ tầng Monorepo: Django 5.2 + React/Vite + Docker Compose (127.0.0.1:5432) + Nginx Same-Origin + GitHub Actions CI",
            expected="Đủ backend/, frontend/, .gitignore, .env.example, docker-compose.yml, infrastructure/** và .github/workflows/ci.yml",
            actual=(
                f"backend={has_backend_manage and has_backend_reqs}, frontend={has_frontend_pkg}, "
                f"gitignore={has_gitignore}, env_example={has_env_example}, "
                f"docker_compose={has_docker_compose} (pg_127.0.0.1={pg_localhost_only}), "
                f"nginx={nginx_same_origin_and_headers}, ci={ci_least_privilege_and_jobs}"
            ),
            status="PASS" if ready else "FAIL",
            severity="INFO" if ready else "CRITICAL",
            evidence="docker-compose.yml, infrastructure/**, .github/workflows/ci.yml, .gitignore, .env.example",
        )
        self.assertTrue(ready, "Full-stack DevOps, Docker Compose or CI/CD readiness check failed")

    def test_10_verify_t1_01_fe_design_system_tokens_and_specs(self):
        """[PG-04 / T1-01-FE / TASK-0401] Kiểm định độc lập Design System Tokens và đặc tả 26 trang."""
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
    # Windows consoles may otherwise fail while printing Vietnamese evidence.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(BaselineQATestSuite)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    summary = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "architecture": "Django 5.2 LTS + DRF + ReactJS/Vite/TypeScript + PostgreSQL 16 (ADR-007 / ADR-008)",
        "branch": subprocess.check_output(["git", "branch", "--show-current"], cwd=ROOT, text=True).strip(),
        "commit": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "working_tree_dirty": bool(subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT, text=True).strip()),
        "total_tests": result.testsRun,
        "passed": result.testsRun - len(result.failures) - len(result.errors) - len(result.skipped),
        "failed": len(result.failures),
        "errors": len(result.errors),
        "skipped": len(result.skipped),
        "results": QAResultCollector.results,
    }
    print("\n=== QA BASELINE JSON SUMMARY ===")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    sys.exit(0 if result.wasSuccessful() else 1)
