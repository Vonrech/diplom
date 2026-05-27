<template>
  <div class="app">
    <HeaderNav />
    <main>
      <router-view />
    </main>
  </div>
</template>

<script setup>
import HeaderNav from './components/HeaderNav.vue'
import { useAuthStore } from './store/auth.js'
import { onMounted } from 'vue'

const auth = useAuthStore()
onMounted(() => {
  auth.fetchUser()
})
</script>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, sans-serif;
  background: #ffffff;
  color: #111111;
  line-height: 1.6;
}

.app {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
}

main {
  flex: 1;
  padding: 2rem 1rem;
  max-width: 1200px;
  margin: 0 auto;
  width: 100%;
}

button {
  cursor: pointer;
  font-family: inherit;
}

input {
  font-family: inherit;
}
</style>