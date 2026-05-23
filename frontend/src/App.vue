<script setup>
import { computed, onMounted, ref } from 'vue';
import EndpointTable from './components/EndpointTable.vue';
import GeneratedTestsPanel from './components/GeneratedTestsPanel.vue';
import ResultsCharts from './components/ResultsCharts.vue';
import RunConfigPanel from './components/RunConfigPanel.vue';
import SpecUploader from './components/SpecUploader.vue';
import { demoAnalysis, demoGeneratedTests, demoRunResult } from './mock/demoData';
import {
  analyzeSpec,
  downloadReport,
  executeTests,
  generateTests,
  getRunHistory,
} from './services/api';

const analysis = ref(null);
const generated = ref({ tests: [], totals: null });
const runResult = ref(null);
const runHistory = ref([]);
const alertMessage = ref('');
const usingDemoData = ref(false);
const lastSpecPayload = ref(null);

const config = ref({
  baseUrl: 'https://petstore.swagger.io/v2',
  timeoutMs: 8000,
  authHeader: '',
  includeEdgeCases: true,
  includeErrorCases: true,
});

const loading = ref({
  analyze: false,
  generate: false,
  run: false,
  download: false,
});


const operationList = computed(() => {
  if (!analysis.value?.operations) return [];
  return Object.entries(analysis.value.operations);
});

const latestRunBadge = computed(() => {
  if (!runResult.value?.summary) return '';
  return `${runResult.value.summary.passed}/${runResult.value.summary.total} passed`;
});

onMounted(async () => {
  try {
    const response = await getRunHistory();
    runHistory.value = Array.isArray(response?.runs) ? response.runs.slice(0, 5) : [];
  } catch {
    runHistory.value = [];
  }
});

async function handleAnalyze(payload) {
  alertMessage.value = '';
  loading.value.analyze = true;
  lastSpecPayload.value = payload;

  try {
    const response = await analyzeSpec(payload);
    analysis.value = normalizeAnalysis(response);
    generated.value = { tests: [], totals: null };
    runResult.value = null;
    usingDemoData.value = false;
  } catch {
    analysis.value = demoAnalysis();
    generated.value = { tests: [], totals: null };
    runResult.value = null;
    usingDemoData.value = true;
    alertMessage.value =
      'Backend analyze endpoint is unreachable right now, so demo analysis data is shown for UI exploration.';
  } finally {
    loading.value.analyze = false;
  }

  if (analysis.value) {
    await handleGenerate();
  }
}

async function handleGenerate() {
  if (!analysis.value) return;

  alertMessage.value = '';
  loading.value.generate = true;

  try {
    const response = await generateTests({
      spec: lastSpecPayload.value,
      config: config.value,
    });
    generated.value = normalizeGenerated(response);
    usingDemoData.value = false;
  } catch {
    generated.value = demoGeneratedTests(config.value);
    usingDemoData.value = true;
    alertMessage.value =
      'Using demo-generated test cases because the backend generation endpoint is currently unavailable.';
  } finally {
    loading.value.generate = false;
  }

  if (generated.value.tests.length) {
    await handleRun();
  }
}

async function handleRun() {
  if (!generated.value.tests.length) return;

  alertMessage.value = '';
  loading.value.run = true;

  try {
    const response = await executeTests({
      testCases: generated.value.tests,
      config: config.value,
    });
    runResult.value = normalizeRunResult(response);
    usingDemoData.value = false;
  } catch {
    runResult.value = demoRunResult(generated.value);
    usingDemoData.value = true;
    alertMessage.value =
      'Showing demo execution output because the backend execution engine could not be reached.';
  } finally {
    loading.value.run = false;
  }

  if (runResult.value) {
    runHistory.value = [
      {
        runId: runResult.value.runId,
        timestamp: runResult.value.timestamp,
        summary: runResult.value.summary,
      },
      ...runHistory.value,
    ].slice(0, 5);
  }
}

async function handleDownload(format) {
  if (!runResult.value?.runId) return;

  loading.value.download = true;

  try {
    const blob = await downloadReport(runResult.value.runId, format);
    triggerDownload(blob, `test-report-${runResult.value.runId}.${format === 'pdf' ? 'pdf' : 'html'}`);
  } catch {
    if (format === 'html') {
      const html = buildLocalHtmlReport(runResult.value);
      const blob = new Blob([html], { type: 'text/html' });
      triggerDownload(blob, `test-report-${runResult.value.runId}.html`);
      alertMessage.value = 'Downloaded a locally generated HTML report from current dashboard data.';
    } else {
      alertMessage.value =
        'PDF export is handled by the backend. If the backend is unreachable, HTML export still falls back to the local dashboard data.';
    }
  } finally {
    loading.value.download = false;
  }
}

function normalizeAnalysis(response) {
  return {
    specName: response.specName || response.info?.title || 'Uploaded Spec',
    version: response.version || response.info?.version || 'N/A',
    endpointCount: response.endpointCount || response.stats?.endpointCount || 0,
    schemaCount: response.schemaCount || response.stats?.schemaCount || 0,
    operations: response.operations || response.stats?.operations || {},
  };
}

function normalizeGenerated(response) {
  const tests = response.tests || response.testCases || [];
  const totals = response.totals || {
    happyPath: tests.filter((t) => t.type === 'happy-path').length,
    edgeCases: tests.filter((t) => t.type === 'edge-case').length,
    errorCases: tests.filter((t) => t.type === 'error-case').length,
    all: tests.length,
  };

  return { tests, totals };
}

function normalizeRunResult(response) {
  return {
    runId: response.runId || `RUN-${Date.now()}`,
    timestamp: response.timestamp || new Date().toISOString(),
    summary: response.summary || {
      total: response.endpointResults?.length || 0,
      passed: 0,
      failed: 0,
      passRate: 0,
      coverage: 0,
      avgResponseTimeMs: 0,
    },
    endpointResults: response.endpointResults || [],
  };
}

function triggerDownload(blob, filename) {
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = filename;
  anchor.click();
  URL.revokeObjectURL(url);
}

function buildLocalHtmlReport(result) {
  const rows = result.endpointResults
    .map(
      (row) =>
        `<tr><td>${row.testId}</td><td>${row.method}</td><td>${row.endpoint}</td><td>${row.expectedStatus}</td><td>${row.actualStatus}</td><td>${row.responseTimeMs} ms</td><td>${row.passed ? 'PASS' : 'FAIL'}</td></tr>`,
    )
    .join('');

  return `<!doctype html>
<html>
<head>
  <meta charset="UTF-8" />
  <title>API Test Report ${result.runId}</title>
  <style>
    body { font-family: Arial, sans-serif; margin: 24px; color: #222; }
    h1 { margin-bottom: 4px; }
    .meta { color: #555; margin-bottom: 18px; }
    table { width: 100%; border-collapse: collapse; }
    th, td { border: 1px solid #ccc; padding: 8px; text-align: left; }
    th { background: #f5f5f5; }
  </style>
</head>
<body>
  <h1>API Test Report</h1>
  <div class="meta">Run: ${result.runId} | Timestamp: ${result.timestamp}</div>
  <div><strong>Total:</strong> ${result.summary.total} | <strong>Passed:</strong> ${result.summary.passed} | <strong>Failed:</strong> ${result.summary.failed}</div>
  <div><strong>Pass Rate:</strong> ${result.summary.passRate}% | <strong>Coverage:</strong> ${result.summary.coverage}%</div>
  <h2>Endpoint Results</h2>
  <table>
    <thead>
      <tr><th>Test ID</th><th>Method</th><th>Endpoint</th><th>Expected</th><th>Actual</th><th>Response Time</th><th>Status</th></tr>
    </thead>
    <tbody>${rows}</tbody>
  </table>
</body>
</html>`;
}
</script>

<template>
  <div class="app-shell">
    <div class="bg-orb orb-a"></div>
    <div class="bg-orb orb-b"></div>

    <header class="hero card">
      <div>
        <h1>Automated Software Testing Framework Generator</h1>
        <p class="hero-copy">
          Upload or paste your OpenAPI/Swagger spec, auto-generate robust test cases, run them against a live API,
          and export rich reports for your team.
        </p>
      </div>
      <div class="hero-stats">
        <div class="hero-stat">
          <span>Latest Run</span>
          <strong>{{ latestRunBadge || 'No run yet' }}</strong>
        </div>
        <div class="hero-stat">
          <span>API Status</span>
          <strong class="api-state" :class="usingDemoData ? 'invalid' : 'healthy'">
            {{ usingDemoData ? 'Invalid / Unreachable API' : 'Healthy API Connection' }}
          </strong>
        </div>
      </div>
    </header>

    <p class="alert" v-if="alertMessage">{{ alertMessage }}</p>

    <main class="layout">
      <section class="left-column stack-lg">
        <SpecUploader :loading="loading.analyze" @analyze="handleAnalyze" />

        <section class="card stack-sm" v-if="analysis">
          <div class="row spread center">
            <h2>Specification Insights</h2>
            <div class="pill">v{{ analysis.version }}</div>
          </div>
          <div class="insight-grid">
            <div class="insight">
              <span>Spec Name</span>
              <strong>{{ analysis.specName }}</strong>
            </div>
            <div class="insight">
              <span>Endpoints</span>
              <strong>{{ analysis.endpointCount }}</strong>
            </div>
            <div class="insight">
              <span>Schemas</span>
              <strong>{{ analysis.schemaCount }}</strong>
            </div>
          </div>
          <div class="metric-row" v-if="operationList.length">
            <div class="metric-chip" v-for="entry in operationList" :key="entry[0]">
              {{ entry[0] }}: {{ entry[1] }}
            </div>
          </div>
        </section>

        <RunConfigPanel
          v-model="config"
        />
      </section>

      <section class="right-column stack-lg">
        <GeneratedTestsPanel
          :tests="generated.tests"
          :totals="generated.totals"
          :loading="loading.generate"
        />

        <ResultsCharts
          v-if="runResult"
          :summary="runResult.summary"
          :endpoint-results="runResult.endpointResults"
        />

        <section class="card row gap-sm wrap" v-if="runResult">
          <button class="btn btn-secondary" :disabled="loading.download" @click="handleDownload('html')">
            {{ loading.download ? 'Preparing...' : 'Download HTML Report' }}
          </button>
          <button class="btn btn-ghost" :disabled="loading.download" @click="handleDownload('pdf')">
            Download PDF Report
          </button>
        </section>

        <EndpointTable v-if="runResult" :rows="runResult.endpointResults" />

        <section class="card stack-sm" v-if="runHistory.length">
          <h2>Recent Test Runs</h2>
          <div class="history-list">
            <article class="history-item" v-for="run in runHistory" :key="run.runId">
              <div>
                <strong>{{ run.runId }}</strong>
                <div class="text-muted small">{{ new Date(run.timestamp).toLocaleString() }}</div>
              </div>
              <div class="text-right">
                <div class="status" :class="run.summary.failed ? 'fail' : 'pass'">
                  {{ run.summary.failed ? 'Attention Needed' : 'Healthy Run' }}
                </div>
                <div class="text-muted small">{{ run.summary.passed }}/{{ run.summary.total }} passed</div>
              </div>
            </article>
          </div>
        </section>
      </section>
    </main>
  </div>
</template>
