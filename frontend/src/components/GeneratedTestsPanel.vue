<script setup>
const props = defineProps({
  totals: {
    type: Object,
    default: () => null,
  },
  tests: {
    type: Array,
    default: () => [],
  },
  loading: {
    type: Boolean,
    default: false,
  },
});

function prettyType(type) {
  return type.replace('-', ' ');
}
</script>

<template>
  <section class="card stack-md">
    <div class="row spread center">
      <h2>3. Generated Test Cases</h2>
      <div class="pill" v-if="totals">{{ totals.all }} cases</div>
    </div>

    <div v-if="loading" class="text-muted">Generating intelligent test cases from schema constraints...</div>

    <template v-else-if="tests.length">
      <div class="metric-row" v-if="totals">
        <div class="metric-chip">Happy Path: {{ totals.happyPath }}</div>
        <div class="metric-chip">Edge Cases: {{ totals.edgeCases }}</div>
        <div class="metric-chip">Error Cases: {{ totals.errorCases }}</div>
      </div>

      <div class="list">
        <article class="list-item" v-for="item in tests" :key="item.id">
          <div class="row spread center">
            <strong>{{ item.id }}</strong>
            <span class="badge" :class="item.type">{{ prettyType(item.type) }}</span>
          </div>
          <div class="endpoint-line">
            <span class="method" :class="item.method.toLowerCase()">{{ item.method }}</span>
            <span>{{ item.endpoint }}</span>
          </div>
          <div class="text-muted small">Expected status: {{ item.expectedStatus }} | {{ item.description }}</div>
        </article>
      </div>
    </template>

    <div v-else class="text-muted">No tests yet. Parse spec and generate cases to preview them here.</div>
  </section>
</template>
