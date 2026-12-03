"""Validate requirement IDs, real code/test references and the rendered RTM."""
import ast
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]


def render(data):
    e = data['baseline']
    lines = ['# Ma trận truy vết Healing Tourism', '', f"Cập nhật: {data['date']}. Nguồn dữ liệu: [traceability.json](traceability.json). Sinh lại bằng `python tests/verify_traceability.py --write`.", '',
        f"**E1 — bằng chứng CI đã xác minh:** SHA `{e['sha']}`, [run]({e['ci']}); `pytest` {e['backend']}, `npm run test` {e['frontend']}, Playwright {e['browser']} ({e['browser'] - 1} có dữ liệu + 1 DB trống), QA baseline {e['baselineChecks']}; các lệnh exit 0, không job skipped.", '',
        '`IMPLEMENTED_SCOPE`/`VERIFIED_SCOPE` chỉ mô tả phạm vi ứng dụng và assertions bên dưới tại E1. Không đồng nghĩa toàn bộ SRS/production đã đạt. `PARTIAL` và `MISSING` là phần còn thiếu. `LOCAL_NEW` thuộc thay đổi #13, chưa dùng E1 để chứng nhận; bằng chứng commit mới ghi ở issue #13.', '',
        'Test backend dùng PostgreSQL; browser dùng Django thật trừ những test chủ động chặn/tiêm phản hồi để kiểm tra lỗi, XSS hoặc carousel. Vitest là unit/component với mock. Payment provider và email locmem là boundary tổng hợp, không phải giao dịch/email production.', '',
        '## 42 yêu cầu chức năng', '', '| ID | Yêu cầu | Nhóm bằng chứng | Trạng thái | Giới hạn |', '|---|---|---|---|---|']
    for r in data['requirements']:
        lines.append(f"| {r['id']} | {r['title']} | [{r['group']}](#{r['group'].lower()}) | {r['state']} | {r['note']} |")
    lines += ['', '## 26 trang', '', '| ID | Trang | Route thực tế | Nhóm | Trạng thái |', '|---|---|---|---|---|']
    for r in data['pages']:
        lines.append(f"| {r['id']} | {r['title']} | `{r['route']}` | [{r['group']}](#{r['group'].lower()}) | {r['state']} |")
    lines += ['', '## 8 yêu cầu phi chức năng', '', '| ID | Yêu cầu | Nhóm | Trạng thái | Giới hạn |', '|---|---|---|---|---|']
    for r in data['nonfunctional']:
        lines.append(f"| {r['id']} | {r['title']} | [{r['group']}](#{r['group'].lower()}) | {r['state']} | {r['note']} |")
    lines += ['', '## 16 tình huống bắt buộc', '', 'Không suy ra PASS cả tình huống từ tên test gộp. Các assertions và phần chưa thực hiện được ghi riêng.', '', '| ID | Tình huống | Test thật / assertion | Trạng thái | Giới hạn |', '|---|---|---|---|---|']
    for r in data['scenarios']:
        test = f"[{r['test']}](../../{r['test']}) · `{r['function']}`"
        if r['browser']: test += f" · [{r['browser']}](../../{r['browser']})"
        lines.append(f"| {r['id']} | {r['title']} | {test} | {r['state']} | {r['note']} |")
    lines += ['', '## Code, API, UI, test, phase và issue theo nhóm', '']
    for key, g in data['groups'].items():
        lines += [f'### {key}', '', f"Phase: **{g['phase']}**. Issue: " + ', '.join(f'[#{i}](https://github.com/lethanhvu005/Healing_Tourism/issues/{i})' for i in g['issues']) + '.', '']
        for label, prop in [('Code', 'code'), ('UI', 'ui'), ('Test', 'tests')]:
            lines.append(label + ': ' + (', '.join(f'[{p}](../../{p})' for p in g[prop]) or 'Chưa có / không áp dụng') + '.')
            lines.append('')
        lines += ['API: ' + ', '.join(f'`{p}`' for p in g['api']) + '.', '']
    lines += ['Đối chiếu mô hình dữ liệu: [SRS–ERD–runtime](DATABASE_TRACEABILITY.md). Gates và giới hạn nghiệm thu: [QUALITY_GATES](QUALITY_GATES.md).', '']
    return '\n'.join(lines)


def verify(data):
    for section, prefix, count in [('requirements', 'FR', 42), ('pages', 'PAGE', 26), ('nonfunctional', 'NFR', 8), ('scenarios', 'TC', 16)]:
        assert [r['id'] for r in data[section]] == [f'{prefix}-{i:02}' for i in range(1, count+1)], section
        for r in data[section]: assert r['group'] in data['groups'], r['id']
    for name, g in data['groups'].items():
        assert g['phase'] and g['issues'] and g['api'], name
        for path in g['code'] + g['ui'] + g['tests']: assert (ROOT/path).is_file(), path
    for r in data['scenarios']:
        path = ROOT/r['test']
        names = {n.name for n in ast.walk(ast.parse(path.read_text(encoding='utf-8-sig'))) if isinstance(n, ast.FunctionDef)}
        assert r['function'] in names, r
        if r['browser']: assert (ROOT/r['browser']).is_file(), r


if __name__ == '__main__':
    data = json.loads((ROOT/'docs/project/traceability.json').read_text(encoding='utf-8'))
    verify(data)
    expected = render(data)
    target = ROOT/'docs/project/TRACEABILITY_MATRIX.md'
    if '--write' in sys.argv:
        target.write_text(expected, encoding='utf-8')
    else:
        assert target.read_text(encoding='utf-8') == expected, 'RTM drift: run python tests/verify_traceability.py --write'
    print('PASS: 42 FR / 8 NFR / 26 PAGE / 16 TC, code paths, test functions and rendered RTM.')
