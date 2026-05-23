from io import BytesIO
import re
import time
from datetime import datetime, timezone
from typing import Any

import requests
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def generate_test_cases(spec_summary: dict[str, Any], timeout_ms: int, include_edge: bool, include_error: bool) -> dict[str, Any]:
    raw_spec = spec_summary.get('rawSpec', {})
    paths = raw_spec.get('paths', {}) if isinstance(raw_spec, dict) else {}

    discovered: list[tuple[str, str]] = []
    for path, path_item in paths.items():
        if not isinstance(path_item, dict):
            continue
        for method in ['get', 'post', 'put', 'delete', 'patch']:
            if method in path_item:
                discovered.append((method.upper(), path))

    if not discovered:
        discovered = [('GET', '/health')]

    case_types = ['happy-path']
    if include_edge:
        case_types.append('edge-case')
    if include_error:
        case_types.append('error-case')

    tests = []
    index = 1
    for method, endpoint in discovered:
        for case_type in case_types:
            expected_status = 400 if case_type == 'error-case' else 200
            tests.append(
                {
                    'id': f'TC-{index:03d}',
                    'method': method,
                    'endpoint': endpoint,
                    'type': case_type,
                    'expectedStatus': expected_status,
                    'description': f'{case_type} validation for {method} {endpoint}',
                    'timeoutMs': timeout_ms,
                }
            )
            index += 1

    totals = {
        'happyPath': len([x for x in tests if x['type'] == 'happy-path']),
        'edgeCases': len([x for x in tests if x['type'] == 'edge-case']),
        'errorCases': len([x for x in tests if x['type'] == 'error-case']),
        'all': len(tests),
    }

    return {'tests': tests, 'totals': totals}


def _build_request_url(base_url: str, endpoint: str) -> str:
    base = (base_url or '').rstrip('/')
    path = re.sub(r'\{[^}]+\}', '1', endpoint or '')
    if not base:
        return path
    if not path.startswith('/'):
        path = f'/{path}'
    return f'{base}{path}'


def _parse_auth_header(auth_header: str) -> dict[str, str]:
    value = (auth_header or '').strip()
    if not value:
        return {}

    if ':' in value and not value.lower().startswith('bearer '):
        name, header_value = value.split(':', 1)
        if name.strip() and header_value.strip():
            return {name.strip(): header_value.strip()}

    return {'Authorization': value}


def execute_tests(test_cases: list[dict[str, Any]], base_url: str = '', auth_header: str = '', timeout_ms: int = 8000) -> dict[str, Any]:
    endpoint_results = []
    timeout_seconds = max(timeout_ms, 100) / 1000
    auth_headers = _parse_auth_header(auth_header)

    for test in test_cases:
        request_url = _build_request_url(base_url, test['endpoint'])
        method = str(test['method']).upper()
        request_kwargs: dict[str, Any] = {
            'headers': auth_headers,
            'timeout': timeout_seconds,
        }

        if method in {'POST', 'PUT', 'PATCH'}:
            request_kwargs['json'] = {}

        start_time = time.perf_counter()
        actual_status = None
        response_text = ''
        error_message = ''

        try:
            response = requests.request(method, request_url, **request_kwargs)
            actual_status = response.status_code
            response_text = (response.text or '')[:500]
        except requests.RequestException as exc:
            error_message = str(exc)
        finally:
            response_time = round((time.perf_counter() - start_time) * 1000, 1)

        passed = actual_status == test['expectedStatus'] if actual_status is not None else False
        if not passed and not error_message and actual_status is not None:
            error_message = f'Expected status {test["expectedStatus"]}, got {actual_status}'

        endpoint_results.append(
            {
                'testId': test['id'],
                'method': method,
                'endpoint': test['endpoint'],
                'requestUrl': request_url,
                'expectedStatus': test['expectedStatus'],
                'actualStatus': actual_status if actual_status is not None else 0,
                'responseTimeMs': response_time,
                'passed': passed,
                'error': error_message,
                'responsePreview': response_text,
            }
        )

    total = len(endpoint_results)
    passed = len([x for x in endpoint_results if x['passed']])
    failed = total - passed
    avg_response = round(sum(x['responseTimeMs'] for x in endpoint_results) / max(total, 1), 1)

    return {
        'runId': f'RUN-{int(time.time() * 1000)}',
        'timestamp': datetime.now(timezone.utc).isoformat(),
        'summary': {
            'total': total,
            'passed': passed,
            'failed': failed,
            'passRate': round((passed / max(total, 1)) * 100, 1),
            'coverage': round((passed / max(total, 1)) * 100, 1),
            'avgResponseTimeMs': avg_response,
        },
        'endpointResults': endpoint_results,
    }


def build_html_report(run_result: dict[str, Any]) -> str:
    rows = ''.join(
        [
            '<tr>'
            f"<td>{row['testId']}</td>"
            f"<td>{row['method']}</td>"
            f"<td>{row['endpoint']}</td>"
            f"<td>{row['expectedStatus']}</td>"
            f"<td>{row['actualStatus']}</td>"
            f"<td>{row['responseTimeMs']} ms</td>"
            f"<td>{'PASS' if row['passed'] else 'FAIL'}</td>"
            '</tr>'
            for row in run_result.get('endpointResults', [])
        ]
    )

    summary = run_result.get('summary', {})
    return f'''<!doctype html>
<html>
<head>
  <meta charset="UTF-8" />
  <title>API Test Report {run_result.get('runId', '')}</title>
  <style>
    body {{ font-family: Arial, sans-serif; margin: 24px; color: #222; }}
    h1 {{ margin-bottom: 8px; }}
    table {{ width: 100%; border-collapse: collapse; margin-top: 12px; }}
    th, td {{ border: 1px solid #ccc; padding: 8px; text-align: left; }}
    th {{ background: #f4f4f4; }}
  </style>
</head>
<body>
  <h1>API Test Report</h1>
  <p><strong>Run:</strong> {run_result.get('runId', '')}</p>
  <p><strong>Total:</strong> {summary.get('total', 0)} | <strong>Passed:</strong> {summary.get('passed', 0)} | <strong>Failed:</strong> {summary.get('failed', 0)}</p>
  <p><strong>Pass Rate:</strong> {summary.get('passRate', 0)}% | <strong>Coverage:</strong> {summary.get('coverage', 0)}%</p>
  <table>
    <thead>
      <tr><th>Test ID</th><th>Method</th><th>Endpoint</th><th>Expected</th><th>Actual</th><th>Response</th><th>Status</th></tr>
    </thead>
    <tbody>{rows}</tbody>
  </table>
</body>
</html>'''


def build_pdf_report(run_result: dict[str, Any]) -> bytes:
    buffer = BytesIO()
    document = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=24, leftMargin=24, topMargin=24, bottomMargin=24)
    styles = getSampleStyleSheet()
    story = []

    summary = run_result.get('summary', {})
    story.append(Paragraph('API Test Report', styles['Title']))
    story.append(Spacer(1, 12))
    story.append(Paragraph(f"Run ID: {run_result.get('runId', '')}", styles['Normal']))
    story.append(Paragraph(f"Timestamp: {run_result.get('timestamp', '')}", styles['Normal']))
    story.append(Paragraph(f"Total: {summary.get('total', 0)} | Passed: {summary.get('passed', 0)} | Failed: {summary.get('failed', 0)}", styles['Normal']))
    story.append(Paragraph(f"Pass Rate: {summary.get('passRate', 0)}% | Coverage: {summary.get('coverage', 0)}% | Avg Response: {summary.get('avgResponseTimeMs', 0)} ms", styles['Normal']))
    story.append(Spacer(1, 12))

    rows = [
        ['Test ID', 'Method', 'Endpoint', 'Expected', 'Actual', 'Response (ms)', 'Status']
    ]
    for row in run_result.get('endpointResults', []):
        rows.append(
            [
                row.get('testId', ''),
                row.get('method', ''),
                row.get('endpoint', ''),
                str(row.get('expectedStatus', '')),
                str(row.get('actualStatus', '')),
                f"{row.get('responseTimeMs', 0)}",
                'PASS' if row.get('passed') else 'FAIL',
            ]
        )

    table = Table(rows, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#f4f4f4')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 9),
                ('LEADING', (0, 0), (-1, -1), 11),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#fafafa')]),
            ]
        )
    )

    story.append(table)
    document.build(story)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes
