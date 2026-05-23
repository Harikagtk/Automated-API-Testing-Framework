<script setup>
const props = defineProps({
  modelValue: {
    type: Object,
    required: true,
  },
});

const emit = defineEmits(['update:modelValue']);

function updateField(key, value) {
  emit('update:modelValue', {
    ...props.modelValue,
    [key]: value,
  });
}
</script>

<template>
  <section class="card stack-md">
    <div class="row spread center">
      <h2>2. Run Configuration</h2>
      <div class="pill">Configurable</div>
    </div>

    <div class="field-grid">
      <label class="field">
        Base URL
        <input
          class="input"
          :value="modelValue.baseUrl"
          @input="updateField('baseUrl', $event.target.value)"
          placeholder="https://petstore.swagger.io/v2"
        />
      </label>

      <label class="field">
        Timeout (ms)
        <input
          class="input"
          type="number"
          min="100"
          step="100"
          :value="modelValue.timeoutMs"
          @input="updateField('timeoutMs', Number($event.target.value))"
        />
      </label>

      <label class="field full">
        Auth Header (optional)
        <input
          class="input"
          :value="modelValue.authHeader"
          @input="updateField('authHeader', $event.target.value)"
          placeholder="Bearer <token>"
        />
      </label>
    </div>

    <div class="switch-grid">
      <label class="switch">
        <input
          type="checkbox"
          :checked="modelValue.includeEdgeCases"
          @change="updateField('includeEdgeCases', $event.target.checked)"
        />
        Include Edge Cases
      </label>

      <label class="switch">
        <input
          type="checkbox"
          :checked="modelValue.includeErrorCases"
          @change="updateField('includeErrorCases', $event.target.checked)"
        />
        Include Error Scenarios
      </label>
    </div>

  </section>
</template>
