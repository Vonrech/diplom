<template>
  <div
    class="drop-zone"
    :class="{ active: isDragging }"
    @dragover.prevent="isDragging = true"
    @dragleave.prevent="isDragging = false"
    @drop.prevent="handleDrop"
    @click="triggerFileInput"
  >
    <input
      ref="fileInput"
      type="file"
      class="file-input"
      @change="handleFileSelect"
      :accept="accept"
    />
    <div class="drop-content">
      <div class="icon">
        <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
          <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>
          <polyline points="17 8 12 3 7 8"/>
          <line x1="12" y1="3" x2="12" y2="15"/>
        </svg>
      </div>
      <p class="title">Перетащите файл сюда</p>
      <p class="subtitle">или нажмите для выбора</p>
      <p v-if="selectedFile" class="file-name">{{ selectedFile.name }}</p>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'

const props = defineProps({
  accept: {
    type: String,
    default: '*/*'
  }
})

const emit = defineEmits(['file-selected'])

const isDragging = ref(false)
const fileInput = ref(null)
const selectedFile = ref(null)

const triggerFileInput = () => {
  fileInput.value.click()
}

const handleFileSelect = (e) => {
  const file = e.target.files[0]
  if (file) {
    selectedFile.value = file
    emit('file-selected', file)
  }
}

const handleDrop = (e) => {
  isDragging.value = false
  const file = e.dataTransfer.files[0]
  if (file) {
    selectedFile.value = file
    emit('file-selected', file)
  }
}
</script>

<style scoped>
.drop-zone {
  border: 2px dashed #cccccc;
  border-radius: 12px;
  padding: 3rem 2rem;
  text-align: center;
  cursor: pointer;
  transition: all 0.2s;
  background: #fafafa;
}

.drop-zone.active {
  border-color: #000000;
  background: #f0f0f0;
}

.drop-zone:hover {
  border-color: #000000;
}

.file-input {
  display: none;
}

.icon {
  color: #888888;
  margin-bottom: 1rem;
}

.title {
  font-size: 1.1rem;
  font-weight: 600;
  color: #000000;
  margin-bottom: 0.25rem;
}

.subtitle {
  font-size: 0.9rem;
  color: #888888;
}

.file-name {
  margin-top: 1rem;
  padding: 0.5rem 1rem;
  background: #000000;
  color: #ffffff;
  border-radius: 6px;
  display: inline-block;
  font-size: 0.9rem;
  font-weight: 500;
}
</style>