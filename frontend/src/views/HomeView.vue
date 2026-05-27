<template>
  <div class="home">
    <h1 class="page-title">ARS Compression</h1>
    <p class="page-subtitle">Интеллектуальное сжатие и разжатие файлов</p>

    <div v-if="!auth.isAuthenticated" class="auth-banner">
      <p>Для работы с файлами необходимо <router-link to="/login">войти в систему</router-link></p>
    </div>

    <div class="tabs">
      <button
        class="tab-btn"
        :class="{ active: activeTab === 'compress' }"
        @click="activeTab = 'compress'"
      >
        Сжать файл
      </button>
      <button
        class="tab-btn"
        :class="{ active: activeTab === 'decompress' }"
        @click="activeTab = 'decompress'"
      >
        Разжать файл
      </button>
    </div>

    <div class="tab-content">
      <div v-if="activeTab === 'compress'">
        <FileDropZone accept="*/*" @file-selected="onCompressFileSelected" />
        <button
          class="btn btn-primary btn-block"
          :disabled="!compressFile || loading"
          @click="submitCompress"
        >
          {{ loading ? 'Сжатие...' : 'Сжать файл' }}
        </button>

        <div v-if="compressResult && compressResult.file" class="result">
          <p class="result-title">✓ Файл успешно сжат</p>
          <p>Коэффициент сжатия: <strong>x{{ compressResult.ratio }}</strong></p>
          <p v-if="compressResult.file.compression_method">
            Метод: <strong>{{ compressResult.file.compression_method }}</strong>
          </p>
        </div>
      </div>

      <div v-if="activeTab === 'decompress'">
        <FileDropZone accept=".ars" @file-selected="onDecompressFileSelected" />
        <button
          class="btn btn-primary btn-block"
          :disabled="!decompressFile || loading"
          @click="submitDecompress"
        >
          {{ loading ? 'Разжатие...' : 'Разжать файл' }}
        </button>
        <p v-if="decompressSuccess" class="result success">✓ Файл разжат и скачан</p>
      </div>
    </div>

    <div v-if="error" class="error">{{ error }}</div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useAuthStore } from '../store/auth.js'
import FileDropZone from '../components/FileDropZone.vue'
import axios from 'axios'

const auth = useAuthStore()
const activeTab = ref('compress')
const compressFile = ref(null)
const decompressFile = ref(null)
const loading = ref(false)
const error = ref(null)
const compressResult = ref(null)
const decompressSuccess = ref(false)

const onCompressFileSelected = (file) => {
  compressFile.value = file
  compressResult.value = null
  error.value = null
}

const onDecompressFileSelected = (file) => {
  decompressFile.value = file
  decompressSuccess.value = false
  error.value = null
}

const submitCompress = async () => {
  if (!compressFile.value) return
  loading.value = true
  error.value = null
  compressResult.value = null

  const formData = new FormData()
  formData.append('file', compressFile.value)

  try {
    const res = await axios.post('/api/compress', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
    compressResult.value = res.data
  } catch (err) {
    if (err.response?.status === 422) {
      const msg = err.response.data?.errors?.file?.[0] 
               || err.response.data?.message 
               || 'Ошибка загрузки файла (проверьте размер)'
      error.value = msg
    } else {
      error.value = err.response?.data?.error 
                 || err.response?.data?.message 
                 || 'Ошибка сжатия файла'
    }
  } finally {
    loading.value = false
  }
}

const submitDecompress = async () => {
  if (!decompressFile.value) return
  loading.value = true
  error.value = null

  const formData = new FormData()
  formData.append('file', decompressFile.value)

  try {
    const res = await axios.post('/api/decompress', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      responseType: 'blob'
    })
    
    const url = window.URL.createObjectURL(new Blob([res.data]))
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', decompressFile.value.name.replace('.ars', ''))
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)
    decompressSuccess.value = true
  } catch (err) {
    error.value = 'Ошибка разжатия файла'
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.home {
  text-align: center;
}

.page-title {
  font-size: 2.5rem;
  font-weight: 800;
  margin-bottom: 0.5rem;
  letter-spacing: -1px;
}

.page-subtitle {
  color: #666666;
  margin-bottom: 2rem;
  font-size: 1.1rem;
}

.auth-banner {
  background: #f5f5f5;
  border-radius: 8px;
  padding: 1rem;
  margin-bottom: 2rem;
}

.auth-banner a {
  color: #000000;
  font-weight: 600;
}

.tabs {
  display: flex;
  gap: 0.5rem;
  justify-content: center;
  margin-bottom: 2rem;
}

.tab-btn {
  padding: 0.75rem 2rem;
  border: 1px solid #e5e5e5;
  background: #ffffff;
  border-radius: 8px;
  font-size: 1rem;
  font-weight: 500;
  transition: all 0.2s;
}

.tab-btn.active {
  background: #000000;
  color: #ffffff;
  border-color: #000000;
}

.tab-content {
  max-width: 600px;
  margin: 0 auto;
}

.btn-block {
  width: 100%;
  margin-top: 1.5rem;
  padding: 1rem;
  font-size: 1rem;
}

.btn-primary:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.result {
  margin-top: 1.5rem;
  padding: 1.5rem;
  background: #f5f5f5;
  border-radius: 8px;
}

.result-title {
  font-weight: 700;
  font-size: 1.1rem;
  margin-bottom: 0.5rem;
}

.success {
  color: #000000;
  font-weight: 600;
}

.error {
  margin-top: 1.5rem;
  padding: 1rem;
  background: #000000;
  color: #ffffff;
  border-radius: 8px;
  max-width: 600px;
  margin-left: auto;
  margin-right: auto;
}
</style>