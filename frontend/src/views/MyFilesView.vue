<template>
  <div class="my-files">
    <h1 class="page-title">Мои файлы</h1>

    <div v-if="loading" class="loading">Загрузка...</div>

    <div v-else-if="files.length === 0" class="empty">
      <p>У вас пока нет сжатых файлов.</p>
      <router-link to="/" class="link">Сжать первый файл</router-link>
    </div>

    <div v-else class="file-list">
      <div v-for="file in files" :key="file.id" class="file-card">
        <div class="file-info">
          <p class="file-name">{{ file.original_name }}</p>
          <div class="file-meta">
            <span class="badge">{{ file.compression_method }}</span>
            <span>Оригинал: {{ formatSize(file.original_size) }}</span>
            <span>Сжатый: {{ formatSize(file.compressed_size) }}</span>
            <span class="ratio">x{{ file.compression_ratio }}</span>
            <span>{{ formatDate(file.created_at) }}</span>
          </div>
        </div>
        <div class="file-actions">
          <button class="btn btn-sm" @click="downloadCompressed(file.id)">Скачать ARS</button>
          <button class="btn btn-sm btn-primary" @click="downloadDecompressed(file.id)">Скачать оригинал</button>
          <button class="btn btn-sm btn-danger" @click="confirmDelete(file)">Удалить</button>
        </div>
      </div>
    </div>

    <div v-if="deleteModal" class="modal-overlay" @click.self="deleteModal = null">
      <div class="modal">
        <h3>Удалить файл?</h3>
        <p>Вы уверены, что хотите удалить <strong>{{ deleteModal.original_name }}</strong>? Это действие необратимо.</p>
        <div class="modal-actions">
          <button class="btn btn-outline" @click="deleteModal = null">Отмена</button>
          <button class="btn btn-danger" :disabled="deleteLoading" @click="executeDelete">
            {{ deleteLoading ? 'Удаление...' : 'Удалить' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import axios from 'axios'

const files = ref([])
const loading = ref(true)
const deleteModal = ref(null)
const deleteLoading = ref(false)

const fetchFiles = async () => {
  try {
    const res = await axios.get('/api/my-files')
    files.value = res.data
  } catch (e) {
    console.error(e)
  } finally {
    loading.value = false
  }
}

const formatSize = (bytes) => {
  if (bytes === 0) return '0 B'
  const k = 1024
  const sizes = ['B', 'KB', 'MB', 'GB']
  const i = Math.floor(Math.log(bytes) / Math.log(k))
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
}

const formatDate = (date) => {
  return new Date(date).toLocaleString('ru-RU')
}

const downloadCompressed = (id) => {
  window.open(`/api/download-compressed/${id}`, '_blank')
}

const downloadDecompressed = (id) => {
  window.open(`/api/download-decompressed/${id}`, '_blank')
}

const confirmDelete = (file) => {
  deleteModal.value = file
}

const executeDelete = async () => {
  if (!deleteModal.value) return
  deleteLoading.value = true
  try {
    await axios.delete(`/api/files/${deleteModal.value.id}`)
    files.value = files.value.filter(f => f.id !== deleteModal.value.id)
    deleteModal.value = null
  } catch (e) {
    alert('Ошибка удаления')
  } finally {
    deleteLoading.value = false
  }
}

onMounted(fetchFiles)
</script>

<style scoped>
.page-title {
  font-size: 2rem;
  font-weight: 700;
  margin-bottom: 1.5rem;
}

.loading, .empty {
  text-align: center;
  padding: 3rem;
  color: #666666;
}

.empty .link {
  display: inline-block;
  margin-top: 1rem;
  color: #000000;
  font-weight: 600;
  text-decoration: underline;
}

.file-list {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.file-card {
  border: 1px solid #e5e5e5;
  border-radius: 10px;
  padding: 1.25rem;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
  transition: border-color 0.2s;
}

.file-card:hover {
  border-color: #000000;
}

.file-info {
  flex: 1;
}

.file-name {
  font-weight: 600;
  font-size: 1.05rem;
  margin-bottom: 0.5rem;
  word-break: break-all;
}

.file-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem;
  font-size: 0.85rem;
  color: #666666;
}

.badge {
  background: #000000;
  color: #ffffff;
  padding: 0.15rem 0.5rem;
  border-radius: 4px;
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
}

.ratio {
  color: #000000;
  font-weight: 700;
}

.file-actions {
  display: flex;
  gap: 0.5rem;
  flex-shrink: 0;
}

.btn-sm {
  padding: 0.5rem 0.875rem;
  font-size: 0.85rem;
  border-radius: 6px;
  border: 1px solid #e5e5e5;
  background: #ffffff;
  transition: all 0.2s;
}

.btn-sm:hover {
  border-color: #000000;
}

.btn-primary {
  background: #000000;
  color: #ffffff;
  border-color: #000000;
}

.btn-danger {
  background: #ffffff;
  color: #cc0000;
  border-color: #cc0000;
}

.btn-danger:hover {
  background: #cc0000;
  color: #ffffff;
}

.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(0,0,0,0.4);
  display: flex;
  justify-content: center;
  align-items: center;
  z-index: 100;
}

.modal {
  background: #ffffff;
  padding: 2rem;
  border-radius: 12px;
  max-width: 420px;
  width: 90%;
}

.modal h3 {
  font-size: 1.25rem;
  font-weight: 700;
  margin-bottom: 0.75rem;
}

.modal p {
  color: #444444;
  margin-bottom: 1.5rem;
  line-height: 1.5;
}

.modal-actions {
  display: flex;
  gap: 0.75rem;
  justify-content: flex-end;
}
</style>