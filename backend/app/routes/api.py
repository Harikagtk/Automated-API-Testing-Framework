from datetime import datetime, timezone
import json

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse, Response
from pymongo.errors import PyMongoError
from app.db.mongo import mongo_store
from app.models import AnalyzeTextPayload, ExecutePayload, GeneratePayload
from app.services.spec_service import parse_spec_text, summarize_spec
from app.services.test_service import build_html_report, build_pdf_report, execute_tests, generate_test_cases

router = APIRouter(prefix='/api')

# In-memory fallback for environments where MongoDB is unavailable.
RUN_CACHE: dict[str, dict] = {}


async def _ensure_mongo():
    await mongo_store.ensure_connected()
    return mongo_store.db

@router.post('/spec/analyze')
async def analyze_spec(request: Request):
    content_type = request.headers.get('content-type', '').lower()
    content = ''

    if 'multipart/form-data' in content_type:
        form = await request.form()
        upload = form.get('spec_file')
        if upload is None:
            raise HTTPException(status_code=400, detail='Missing spec_file in multipart payload.')
        content = (await upload.read()).decode('utf-8', errors='ignore')
    elif 'application/json' in content_type:
        try:
            body = await request.json()
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f'Invalid JSON body: {exc}') from exc
        content = (body or {}).get('spec_text', '')
    else:
        body = await request.body()
        content = body.decode('utf-8', errors='ignore')

    if not content.strip():
        raise HTTPException(status_code=400, detail='Provide non-empty specification content.')

    spec = parse_spec_text(content)
    summary = summarize_spec(spec)

    doc = {
        'specName': summary['specName'],
        'version': summary['version'],
        'endpointCount': summary['endpointCount'],
        'schemaCount': summary['schemaCount'],
        'operations': summary['operations'],
        'validation': summary['validation'],
        'uploadedAt': datetime.now(timezone.utc).isoformat(),
        # Store as JSON text because MongoDB rejects field names that begin with '$' (e.g. '$ref').
        'rawSpecText': json.dumps(summary['rawSpec']),
    }

    db = await _ensure_mongo()
    if db is not None:
        try:
            await db.specifications.insert_one(doc)
        except PyMongoError:
            # Non-fatal for analyze response; generation can still use client-provided spec text.
            pass

    return {
        'specName': summary['specName'],
        'version': summary['version'],
        'endpointCount': summary['endpointCount'],
        'schemaCount': summary['schemaCount'],
        'operations': summary['operations'],
        'validation': summary['validation'],
        'rawSpec': summary['rawSpec'],
    }


@router.post('/tests/generate')
async def generate_tests(payload: GeneratePayload):
    spec_data = payload.spec

    def looks_like_openapi_doc(value: dict) -> bool:
        return isinstance(value.get('paths'), dict) or isinstance(value.get('openapi'), str)

    if isinstance(spec_data, AnalyzeTextPayload) and (spec_data.spec_text or '').strip():
        spec = parse_spec_text(spec_data.spec_text)
        summary = summarize_spec(spec)
    elif isinstance(spec_data, dict) and isinstance(spec_data.get('spec_text'), str) and spec_data.get('spec_text', '').strip():
        spec = parse_spec_text(spec_data['spec_text'])
        summary = summarize_spec(spec)
    elif isinstance(spec_data, dict) and isinstance(spec_data.get('text'), str) and spec_data.get('text', '').strip():
        spec = parse_spec_text(spec_data['text'])
        summary = summarize_spec(spec)
    elif isinstance(spec_data, dict) and isinstance(spec_data.get('rawSpec'), dict):
        summary = spec_data
    elif isinstance(spec_data, dict) and looks_like_openapi_doc(spec_data):
        summary = summarize_spec(spec_data)
    else:
        summary = None

    if summary is None:
        db = await _ensure_mongo()
        if db is not None:
            latest = await db.specifications.find_one(sort=[('uploadedAt', -1)])
            raw_spec_text = (latest or {}).get('rawSpecText')
            if isinstance(raw_spec_text, str) and raw_spec_text.strip():
                summary = summarize_spec(json.loads(raw_spec_text))

    if summary is None:
        raise HTTPException(status_code=400, detail='Spec payload is required to generate tests.')
    generated = generate_test_cases(
        summary,
        timeout_ms=payload.config.timeoutMs,
        include_edge=payload.config.includeEdgeCases,
        include_error=payload.config.includeErrorCases,
    )
    return generated
@router.post('/tests/execute')
async def execute_tests_route(payload: ExecutePayload):
    if not payload.testCases:
        raise HTTPException(status_code=400, detail='No test cases provided.')

    run_result = execute_tests(
        [item.model_dump() for item in payload.testCases],
        base_url=payload.config.baseUrl,
        auth_header=payload.config.authHeader,
        timeout_ms=payload.config.timeoutMs,
    )
    run_document = {
        'runId': run_result['runId'],
        'timestamp': run_result['timestamp'],
        'summary': run_result['summary'],
        'endpointResults': run_result['endpointResults'],
    }

    RUN_CACHE[run_result['runId']] = run_document

    db = await _ensure_mongo()
    if db is not None:
        await db.test_runs.insert_one(run_document)

    return run_result


@router.get('/runs')
async def get_runs():
    runs = []
    db = await _ensure_mongo()
    if db is not None:
        cursor = db.test_runs.find({}, {'_id': 0}).sort('timestamp', -1).limit(10)
        runs = await cursor.to_list(length=10)

    if not runs:
        runs = sorted(RUN_CACHE.values(), key=lambda x: x['timestamp'], reverse=True)[:10]

    return {'runs': runs}


@router.get('/reports/{run_id}')
async def download_report(run_id: str, format: str = 'html'):
    run_result = None

    db = await _ensure_mongo()
    if db is not None:
        run_result = await db.test_runs.find_one({'runId': run_id}, {'_id': 0})

    if run_result is None:
        run_result = RUN_CACHE.get(run_id)

    if run_result is None:
        raise HTTPException(status_code=404, detail='Run ID not found.')

    report_format = format.lower()
    if report_format == 'html':
        html = build_html_report(run_result)
        return HTMLResponse(content=html)

    if report_format == 'pdf':
        pdf_bytes = build_pdf_report(run_result)
        return Response(
            content=pdf_bytes,
            media_type='application/pdf',
            headers={'Content-Disposition': f'attachment; filename="test-report-{run_id}.pdf"'},
        )

    raise HTTPException(status_code=400, detail='Only html and pdf report formats are supported.')
