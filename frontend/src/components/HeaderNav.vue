<template>
  <header class="header">
    <div class="container">
      <router-link to="/" class="logo">ARS Compression</router-link>
      <nav class="nav">
        <template v-if="auth.isAuthenticated">
          <router-link to="/" class="nav-link">Главная</router-link>
          <router-link to="/my-files" class="nav-link">Мои файлы</router-link>
          <span class="user-name">{{ auth.user?.name }}</span>
          <button class="btn btn-outline" @click="handleLogout">Выйти</button>
        </template>
        <template v-else>
          <router-link to="/" class="nav-link">Главная</router-link>
          <router-link to="/login" class="btn btn-primary">Вход</router-link>
        </template>
      </nav>
    </div>
  </header>
</template>

<script setup>
import { useAuthStore } from '../store/auth.js'
import { useRouter } from 'vue-router'

const auth = useAuthStore()
const router = useRouter()

const handleLogout = async () => {
  await auth.logout()
  router.push('/')
}
</script>

<style scoped>
.header {
  border-bottom: 1px solid #e5e5e5;
  background: #ffffff;
}

.container {
  max-width: 1200px;
  margin: 0 auto;
  padding: 1rem;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.logo {
  font-size: 1.25rem;
  font-weight: 700;
  color: #000000;
  text-decoration: none;
  letter-spacing: -0.5px;
}

.nav {
  display: flex;
  align-items: center;
  gap: 1.5rem;
}

.nav-link {
  color: #444444;
  text-decoration: none;
  font-size: 0.95rem;
  transition: color 0.2s;
}

.nav-link:hover,
.nav-link.router-link-active {
  color: #000000;
}

.user-name {
  font-size: 0.9rem;
  color: #666666;
  font-weight: 500;
}

.btn {
  padding: 0.5rem 1.25rem;
  border-radius: 6px;
  font-size: 0.9rem;
  font-weight: 500;
  border: 1px solid transparent;
  transition: all 0.2s;
}

.btn-primary {
  background: #000000;
  color: #ffffff;
  border-color: #000000;
}

.btn-primary:hover {
  background: #333333;
}

.btn-outline {
  background: transparent;
  color: #000000;
  border-color: #000000;
}

.btn-outline:hover {
  background: #000000;
  color: #ffffff;
}
</style>