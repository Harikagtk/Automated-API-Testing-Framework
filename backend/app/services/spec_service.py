import json
from collections import Counter
from typing import Any

import yaml
from openapi_spec_validator import validate_spec


def parse_spec_text(spec_text: str) -> dict[str, Any]:
    text = (spec_text or '').strip()
    if not text:
        raise ValueError('Specification text is empty.')

    try:
        if text.startswith('{') or text.startswith('['):
            parsed = json.loads(text)
        else:
            parsed = yaml.safe_load(text)
    except Exception as exc:
        raise ValueError(f'Could not parse spec content: {exc}') from exc

    if not isinstance(parsed, dict):
        raise ValueError('The specification must parse into an object/document.')

    return parsed


def summarize_spec(spec: dict[str, Any]) -> dict[str, Any]:
    try:
        validate_spec(spec)
        validation = 'valid'
    except Exception as exc:
        validation = f'invalid: {exc}'

    info = spec.get('info', {}) if isinstance(spec.get('info'), dict) else {}
    paths = spec.get('paths', {}) if isinstance(spec.get('paths'), dict) else {}

    operations = Counter()
    endpoint_count = 0
    for _, path_item in paths.items():
        if not isinstance(path_item, dict):
            continue
        for method in ['get', 'post', 'put', 'delete', 'patch', 'options', 'head']:
            if method in path_item:
                operations[method.upper()] += 1
                endpoint_count += 1

    schema_count = len(((spec.get('components') or {}).get('schemas') or {}))

    return {
        'specName': info.get('title', 'Uploaded Spec'),
        'version': info.get('version', 'N/A'),
        'endpointCount': endpoint_count,
        'schemaCount': schema_count,
        'operations': dict(operations),
        'validation': validation,
        'rawSpec': spec,
    }
