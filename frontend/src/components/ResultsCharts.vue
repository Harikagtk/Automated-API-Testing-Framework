<script setup>
import { computed } from 'vue';
import {
  ArcElement,
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Legend,
  LinearScale,
  Title,
  Tooltip,
} from 'chart.js';
import { Bar, Doughnut } from 'vue-chartjs';

ChartJS.register(ArcElement, BarElement, CategoryScale, LinearScale, Title, Tooltip, Legend);

const props = defineProps({
  summary: {
    type: Object,
    default: () => null,
  },
  endpointResults: {
    type: Array,
    default: () => [],
  },
});

const passFailData = computed(() => {
  if (!props.summary) return null;
  return {
    labels: ['Passed', 'Failed'],
    datasets: [
      {
        data: [props.summary.passed, props.summary.failed],
        backgroundColor: ['#2ca58d', '#f2545b'],
        borderWidth: 0,
      },
    ],
  };
});

const responseTimeData = computed(() => {
  if (!props.endpointResults.length) return null;
  return {
    labels: props.endpointResults.map((row) => row.testId),
    datasets: [
      {
        label: 'Response Time (ms)',
        data: props.endpointResults.map((row) => row.responseTimeMs),
        borderRadius: 8,
        backgroundColor: '#2f88ff',
      },
    ],
  };
});

const chartOptions = {
  responsive: true,
  maintainAspectRatio: false,
  plugins: {
    legend: {
      labels: {
        color: '#f5f7ff',
      },
    },
  },
  scales: {
    x: {
      ticks: {
        color: '#d8ddf7',
      },
      grid: {
        color: 'rgba(216, 221, 247, 0.1)',
      },
    },
    y: {
      ticks: {
        color: '#d8ddf7',
      },
      grid: {
        color: 'rgba(216, 221, 247, 0.1)',
      },
    },
  },
};
</script>

<template>
  <section class="card stack-md" v-if="summary">
    <div class="row spread center">
      <h2>4. Execution Report</h2>
      <div class="pill">Coverage {{ summary.coverage }}%</div>
    </div>

    <div class="kpi-grid">
      <div class="kpi-card">
        <span>Total Tests</span>
        <strong>{{ summary.total }}</strong>
      </div>
      <div class="kpi-card">
        <span>Pass Rate</span>
        <strong>{{ summary.passRate }}%</strong>
      </div>
      <div class="kpi-card">
        <span>Average Response</span>
        <strong>{{ summary.avgResponseTimeMs }} ms</strong>
      </div>
      <div class="kpi-card">
        <span>Failed</span>
        <strong>{{ summary.failed }}</strong>
      </div>
    </div>

    <div class="chart-grid">
      <div class="chart-card">
        <h3>Pass / Fail Distribution</h3>
        <div class="chart-wrap"><Doughnut v-if="passFailData" :data="passFailData" :options="chartOptions" /></div>
      </div>
      <div class="chart-card">
        <h3>Response Time by Test</h3>
        <div class="chart-wrap"><Bar v-if="responseTimeData" :data="responseTimeData" :options="chartOptions" /></div>
      </div>
    </div>
  </section>
</template>
