<script setup>
import { ref } from 'vue';

const emit = defineEmits(['analyze']);

const mode = ref('upload');
const specText = ref('');
const selectedFile = ref(null);
const dragActive = ref(false);

const props = defineProps({
  loading: {
    type: Boolean,
    default: false,
  },
});

function onFileChange(event) {
  const [file] = event.target.files;
  selectedFile.value = file || null;
}

function onDrop(event) {
  dragActive.value = false;
  const [file] = event.dataTransfer.files;
  if (file) selectedFile.value = file;
}

function analyze() {
  if (mode.value === 'upload' && !selectedFile.value) {
    return;
  }

  if (mode.value === 'paste' && !specText.value.trim()) {
    return;
  }

  emit('analyze', {
    mode: mode.value,
    file: selectedFile.value,
    text: specText.value,
  });
}
</script>

<template>
  <section class="card stack-md">
    <div class="row spread center">
      <h2>1. OpenAPI Specification</h2>
      <div class="pill">JSON / YAML</div>
    </div>

    <div class="tab-group">
      <button class="tab" :class="{ active: mode === 'upload' }" @click="mode = 'upload'">
        Upload File
      </button>
      <button class="tab" :class="{ active: mode === 'paste' }" @click="mode = 'paste'">
        Paste Content
      </button>
    </div>

    <div v-if="mode === 'upload'" class="stack-sm">
      <label
        class="dropzone"
        :class="{ active: dragActive }"
        @dragenter.prevent="dragActive = true"
        @dragleave.prevent="dragActive = false"
        @dragover.prevent
        @drop.prevent="onDrop"
      >
        <input
          type="file"
          class="file-input"
          accept=".json,.yaml,.yml"
          @change="onFileChange"
        />
        <span class="drop-title">Drag and drop your OpenAPI file</span>
        <span class="drop-subtitle">or click to browse .json / .yaml / .yml</span>
      </label>
      <div class="text-muted" v-if="selectedFile">Selected: {{ selectedFile.name }}</div>
    </div>

    <textarea
      v-else
      v-model="specText"
      rows="11"
      class="input textarea"
      placeholder="Paste OpenAPI JSON/YAML content here"
    />

    <button class="btn btn-primary" :disabled="loading" @click="analyze">
      {{ loading ? 'Parsing specification...' : 'Parse Specification' }}
    </button>
  </section>
</template>
