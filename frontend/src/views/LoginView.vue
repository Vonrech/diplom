<template>
  <div class="auth-page">
    <div class="auth-card">
      <div class="tabs">
        <button
          class="tab"
          :class="{ active: mode === 'login' }"
          @click="mode = 'login'"
        >
          Вход
        </button>
        <button
          class="tab"
          :class="{ active: mode === 'register' }"
          @click="mode = 'register'"
        >
          Регистрация
        </button>
      </div>

      <form @submit.prevent="handleSubmit">
        <div v-if="mode === 'register'" class="form-group">
          <label>Имя</label>
          <input v-model="form.name" type="text" required placeholder="Ваше имя" />
        </div>

        <div class="form-group">
          <label>Email</label>
          <input v-model="form.email" type="email" required placeholder="email@example.com" />
        </div>

        <div class="form-group">
          <label>Пароль</label>
          <input v-model="form.password" type="password" required placeholder="Минимум 8 символов" />
        </div>

        <div v-if="mode === 'register'" class="form-group">
          <label>Подтвердите пароль</label>
          <input v-model="form.password_confirmation" type="password" required placeholder="Повторите пароль" />
        </div>

        <button type="submit" class="btn btn-primary btn-block" :disabled="loading">
          {{ loading ? 'Загрузка...' : (mode === 'login' ? 'Войти' : 'Зарегистрироваться') }}
        </button>

        <div v-if="error" class="error">{{ error }}</div>
      </form>
    </div>
  </div>
</template>

<script setup>
import { reactive, ref } from 'vue'
import { useAuthStore } from '../store/auth.js'
import { useRouter } from 'vue-router'

const mode = ref('login')
const loading = ref(false)
const error = ref(null)
const auth = useAuthStore()
const router = useRouter()

const form = reactive({
  name: '',
  email: '',
  password: '',
  password_confirmation: ''
})

const handleSubmit = async () => {
  loading.value = true
  error.value = null

  try {
    if (mode.value === 'login') {
      await auth.login(form.email, form.password)
    } else {
      if (form.password !== form.password_confirmation) {
        throw new Error('Пароли не совпадают')
      }
      await auth.register(form.name, form.email, form.password, form.password_confirmation)
    }
    router.push('/')
  } catch (err) {
    error.value = err.response?.data?.message || err.message || 'Ошибка'
  } finally {
    loading.value = false
  }
}
</script>

<style scoped>
.auth-page {
  display: flex;
  justify-content: center;
  align-items: flex-start;
  padding-top: 4rem;
}

.auth-card {
  width: 100%;
  max-width: 420px;
  background: #ffffff;
  border: 1px solid #e5e5e5;
  border-radius: 12px;
  padding: 2rem;
}

.tabs {
  display: flex;
  margin-bottom: 1.5rem;
  border-bottom: 1px solid #e5e5e5;
}

.tab {
  flex: 1;
  padding: 0.75rem;
  background: none;
  border: none;
  font-size: 1rem;
  font-weight: 500;
  color: #888888;
  cursor: pointer;
  border-bottom: 2px solid transparent;
  margin-bottom: -1px;
}

.tab.active {
  color: #000000;
  border-bottom-color: #000000;
}

.form-group {
  margin-bottom: 1.25rem;
  text-align: left;
}

.form-group label {
  display: block;
  font-size: 0.85rem;
  font-weight: 600;
  margin-bottom: 0.4rem;
  color: #444444;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}

.form-group input {
  width: 100%;
  padding: 0.75rem 1rem;
  border: 1px solid #e5e5e5;
  border-radius: 6px;
  font-size: 1rem;
  transition: border-color 0.2s;
}

.form-group input:focus {
  outline: none;
  border-color: #000000;
}

.btn-block {
  width: 100%;
  padding: 0.875rem;
  font-size: 1rem;
}

.error {
  margin-top: 1rem;
  padding: 0.75rem;
  background: #000000;
  color: #ffffff;
  border-radius: 6px;
  font-size: 0.9rem;
}
</style>