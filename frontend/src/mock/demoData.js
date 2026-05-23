function randomInt(min, max) {
  return Math.floor(Math.random() * (max - min + 1)) + min;
}

export function demoAnalysis() {
  return {
    specName: 'Petstore OpenAPI',
    version: '3.0.3',
    endpointCount: 14,
    schemaCount: 11,
    operations: {
      GET: 6,
      POST: 4,
      PUT: 2,
      DELETE: 2,
    },
  };
}

export function demoGeneratedTests(config) {
  const methods = ['GET', 'POST', 'PUT', 'DELETE'];
  const endpoints = ['/pet', '/pet/{petId}', '/store/order', '/user/login', '/user/{username}'];
  const caseTypes = ['happy-path', 'edge-case', 'error-case'];

  const tests = Array.from({ length: 18 }).map((_, index) => {
    const method = methods[index % methods.length];
    const endpoint = endpoints[index % endpoints.length];
    const type = caseTypes[index % caseTypes.length];

    return {
      id: `TC-${String(index + 1).padStart(3, '0')}`,
      method,
      endpoint,
      type,
      expectedStatus: type === 'error-case' ? 400 : 200,
      description: `${type} validation for ${method} ${endpoint}`,
      timeoutMs: config.timeoutMs,
    };
  });

  return {
    tests,
    totals: {
      happyPath: tests.filter((t) => t.type === 'happy-path').length,
      edgeCases: tests.filter((t) => t.type === 'edge-case').length,
      errorCases: tests.filter((t) => t.type === 'error-case').length,
      all: tests.length,
    },
  };
}

export function demoRunResult(generatedTests) {
  const endpointResults = generatedTests.tests.map((test) => {
    const passed = Math.random() > 0.18;
    const actualStatus = passed ? test.expectedStatus : randomInt(400, 503);
    const responseTimeMs = randomInt(60, 760);

    return {
      testId: test.id,
      method: test.method,
      endpoint: test.endpoint,
      expectedStatus: test.expectedStatus,
      actualStatus,
      responseTimeMs,
      passed,
      error: passed ? '' : 'Contract mismatch in response payload',
    };
  });

  const passedCount = endpointResults.filter((x) => x.passed).length;
  const failedCount = endpointResults.length - passedCount;
  const avgResponseTimeMs =
    endpointResults.reduce((acc, item) => acc + item.responseTimeMs, 0) /
    Math.max(endpointResults.length, 1);

  return {
    runId: `RUN-${Date.now()}`,
    timestamp: new Date().toISOString(),
    summary: {
      total: endpointResults.length,
      passed: passedCount,
      failed: failedCount,
      passRate: Number(((passedCount / Math.max(endpointResults.length, 1)) * 100).toFixed(1)),
      coverage: Number((70 + Math.random() * 20).toFixed(1)),
      avgResponseTimeMs: Number(avgResponseTimeMs.toFixed(1)),
    },
    endpointResults,
  };
}
