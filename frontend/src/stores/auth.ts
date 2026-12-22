import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { authApi } from '@/api'

export interface UserInfo {
  id: string
  username: string
  real_name?: string | null
  email: string
  phone: string | null
  avatar: string | null
  enrollment_year?: number | null
  roles: string[]
  permissions: string[]
}

export const useAuthStore = defineStore('auth', () => {
  const accessToken = ref<string | null>(localStorage.getItem('access_token'))
  const refreshTokenValue = ref<string | null>(localStorage.getItem('refresh_token'))
  const userInfo = ref<UserInfo | null>(
    JSON.parse(localStorage.getItem('user_info') || 'null')
  )

  const isLoggedIn = computed(() => !!accessToken.value)
  const hasRole = (role: string) => userInfo.value?.roles.includes(role) ?? false
  const hasPermission = (perm: string) => {
    if (hasRole('super_admin')) return true
    return userInfo.value?.permissions.includes(perm) ?? false
  }

  async function login(username: string, password: string) {
    const { data } = await authApi.login({ username, password })
    accessToken.value = data.access_token
    refreshTokenValue.value = data.refresh_token
    localStorage.setItem('access_token', data.access_token)
    localStorage.setItem('refresh_token', data.refresh_token)
    await fetchMe()
  }

  async function fetchMe() {
    const { data } = await authApi.me()
    userInfo.value = data
    localStorage.setItem('user_info', JSON.stringify(data))
  }

  async function refreshToken() {
    if (!refreshTokenValue.value) throw new Error('No refresh token')
    const { data } = await authApi.refresh(refreshTokenValue.value)
    accessToken.value = data.access_token
    refreshTokenValue.value = data.refresh_token
    localStorage.setItem('access_token', data.access_token)
    localStorage.setItem('refresh_token', data.refresh_token)
  }

  function logout() {
    if (refreshTokenValue.value) {
      authApi.logout(refreshTokenValue.value).catch(() => {})
    }
    accessToken.value = null
    refreshTokenValue.value = null
    userInfo.value = null
    localStorage.removeItem('access_token')
    localStorage.removeItem('refresh_token')
    localStorage.removeItem('user_info')
  }

  return { accessToken, userInfo, isLoggedIn, hasRole, hasPermission, login, logout, refreshToken, fetchMe }
})
