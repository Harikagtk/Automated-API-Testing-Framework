<script setup>
import { computed, ref } from 'vue';

const props = defineProps({
  rows: {
    type: Array,
    default: () => [],
  },
});

const query = ref('');

const filteredRows = computed(() => {
  const term = query.value.trim().toLowerCase();
  if (!term) return props.rows;

  return props.rows.filter((row) => {
    return (
      row.testId.toLowerCase().includes(term) ||
      row.method.toLowerCase().includes(term) ||
      row.endpoint.toLowerCase().includes(term)
    );
  });
});
</script>

<template>
  <section class="card stack-md" v-if="rows.length">
    <div class="row spread center wrap">
      <h2>Endpoint Results</h2>
      <input v-model="query" class="input table-search" placeholder="Search by test id, method or endpoint" />
    </div>

    <div class="table-wrap">
      <table>
        <thead>
          <tr>
            <th></th>
            <th>Method</th>
            <th>Endpoint</th>
            <th>Expected</th>
            <th>Actual</th>
            <th>Response</th>
            <th>Status</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="row in filteredRows" :key="row.testId" :class="row.passed ? 'row-pass' : 'row-fail'">
            <td>{{ row.testId }}</td>
            <td>
              <span class="method" :class="row.method.toLowerCase()">{{ row.method }}</span>
            </td>
            <td>{{ row.endpoint }}</td>
            <td>{{ row.expectedStatus }}</td>
            <td>{{ row.actualStatus }}</td>
            <td>{{ row.responseTimeMs }} ms</td>
            <td>
              <span class="status" :class="row.passed ? 'pass' : 'fail'">
                {{ row.passed ? 'PASS' : 'FAIL' }}
              </span>
            </td>
          </tr>
        </tbody>
      </table>
    </div>
  </section>
</template>

