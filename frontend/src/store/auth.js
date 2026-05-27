import { defineStore } from 'pinia'
import axios from 'axios'

const API_URL = '/api'

export const useAuthStore = defineStore('auth', {
  state: () => ({
    user: null,
    token: localStorage.getItem('token') || null,
  }),
  
  getters: {
    isAuthenticated: (state) => !!state.token,
  },

  actions: {
    setAuth(token, user) {
      this.token = token
      this.user = user
      localStorage.setItem('token', token)
      axios.defaults.headers.common['Authorization'] = `Bearer ${token}`
    },

    clearAuth() {
      this.token = null
      this.user = null
      localStorage.removeItem('token')
      delete axios.defaults.headers.common['Authorization']
    },

    async login(email, password) {
      const res = await axios.post(`${API_URL}/login`, { email, password })
      this.setAuth(res.data.token, res.data.user)
      return res.data
    },

    async register(name, email, password, password_confirmation) {
      const res = await axios.post(`${API_URL}/register`, {
        name, email, password, password_confirmation
      })
      this.setAuth(res.data.token, res.data.user)
      return res.data
    },

    async logout() {
      try {
        await axios.post(`${API_URL}/logout`)
      } catch (e) {
        console.error(e)
      }
      this.clearAuth()
    },

    async fetchUser() {
      if (!this.token) return
      axios.defaults.headers.common['Authorization'] = `Bearer ${this.token}`
      try {
        const res = await axios.get(`${API_URL}/user`)
        this.user = res.data
      } catch (e) {
        this.clearAuth()
      }
    }
  }
})