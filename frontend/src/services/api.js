import axios from 'axios';

const http = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000',
  timeout: 30000,
});

export async function analyzeSpec({ mode, file, text }) {
  if (mode === 'upload') {
    const formData = new FormData();
    formData.append('spec_file', file);

    const { data } = await http.post('/api/spec/analyze', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });

    return data;
  }

  const { data } = await http.post('/api/spec/analyze', {
    spec_text: text,
    format: detectSpecFormat(text),
  });

  return data;
}

export async function generateTests(payload) {
  const { data } = await http.post('/api/tests/generate', payload);
  return data;
}

export async function executeTests(payload) {
  const { data } = await http.post('/api/tests/execute', payload);
  return data;
}

export async function getRunHistory() {
  const { data } = await http.get('/api/runs');
  return data;
}

export async function downloadReport(runId, format = 'html') {
  const { data } = await http.get(`/api/reports/${runId}`, {
    params: { format },
    responseType: 'blob',
  });

  return data;
}

function detectSpecFormat(content) {
  const trimmed = (content || '').trim();
  if (!trimmed) return 'json';
  return trimmed.startsWith('{') || trimmed.startsWith('[') ? 'json' : 'yaml';
}
