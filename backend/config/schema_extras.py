"""Contracts for plain Django endpoints and the shared exception handler."""
def obj(**properties):
    return {'type': 'object', 'properties': properties, 'required': list(properties)}


TEXT = {'type': 'string'}
NUMBER = {'type': 'integer'}
Health = obj(status=TEXT, service=TEXT)
Ready = obj(status=TEXT, database=TEXT, service=TEXT)
Metrics = obj(service=TEXT, generated_at=TEXT,
    process={'type': 'object', 'additionalProperties': True},
    database={'type': 'object', 'additionalProperties': True},
    alerts={'type': 'array', 'items': {'type': 'object', 'additionalProperties': True}})
Metadata = obj(title=TEXT, description=TEXT, canonical=TEXT, image=TEXT,
    schema={'type': ['object', 'null'], 'additionalProperties': True}, robots=TEXT, status=NUMBER)


def response(schema):
    return {'description': 'Response', 'content': {'application/json': {'schema': schema}}}


APPEND_PATHS = {
    '/api/v1/health/': {'get': {'operationId': 'health', 'security': [], 'responses': {'200': response(Health)}}},
    '/api/v1/ready/': {'get': {'operationId': 'readiness', 'security': [], 'responses': {'200': response(Ready), '503': response(Ready)}}},
    '/api/v1/health/ready/': {'get': {'operationId': 'readiness_legacy', 'security': [], 'responses': {'200': response(Ready), '503': response(Ready)}}},
    '/api/v1/metrics/': {'get': {'operationId': 'operational_metrics', 'security': [], 'parameters': [{'name': 'X-Metrics-Token', 'in': 'header', 'schema': TEXT}], 'responses': {'200': response(Metrics), '404': {'description': 'Metrics are disabled or token is invalid'}}}},
    '/api/v1/catalog/metadata/': {'get': {'operationId': 'public_metadata', 'security': [],
        'parameters': [{'name': 'path', 'in': 'query', 'schema': TEXT, 'description': 'Public frontend path, default /.'}], 'responses': {'200': response(Metadata)}}},
    '/api/v1/catalog/images/{image_id}/': {'get': {'operationId': 'catalog_image_bytes', 'security': [],
        'parameters': [{'name': 'image_id', 'in': 'path', 'required': True, 'schema': {'type': 'string', 'format': 'uuid'}},
            {'name': 'If-None-Match', 'in': 'header', 'schema': TEXT}],
        'responses': {'200': {'description': 'Original image stored in PostgreSQL', 'content': {mime: {'schema': {'type': 'string', 'format': 'binary'}} for mime in ('image/jpeg', 'image/png', 'image/webp')}},
            '304': {'description': 'ETag unchanged'}, '404': {'description': 'Image is missing or its tour is not public'}}}},
}


def add_problem_responses(result, generator, request, public):
    """Document the existing JSON error envelope without suppressing schema warnings."""
    field_error = obj(field=TEXT, message=TEXT, code=TEXT)
    problem = obj(type=TEXT, title=TEXT, status=NUMBER, detail=TEXT, code=TEXT, errorCode=TEXT,
        correlation_id=TEXT, correlationId=TEXT, instance=TEXT, timestamp={'type': 'string', 'format': 'date-time'},
        errors={'type': 'array', 'items': field_error}, fieldErrors={'type': 'array', 'items': field_error})
    result.setdefault('components', {}).setdefault('schemas', {})['Problem'] = problem
    for path, methods in result['paths'].items():
        for method, operation in methods.items():
            if method not in ('get', 'post', 'put', 'patch', 'delete'): continue
            if path in APPEND_PATHS: continue  # Plain Django views have their own errors.
            operation.setdefault('responses', {}).setdefault('default', {
                'description': 'Validation, authentication, permission, conflict, throttling or server error. See status/code.',
                'content': {'application/json': {'schema': {'$ref': '#/components/schemas/Problem'}}},
            })
            # MFA rejects an invalid/replayed TOTP without raising so its audit
            # entry survives the transaction. Preserve that existing response.
            if path == '/api/v1/auth/mfa/verify/' and method == 'post':
                operation['responses']['403'] = response({'oneOf': [
                    {'$ref': '#/components/schemas/Problem'},
                    obj(code={'type': 'string', 'enum': ['INVALID_MFA_CODE']}, title=TEXT, detail=TEXT),
                ]})
    return result
