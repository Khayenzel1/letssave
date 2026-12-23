import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { login as apiLogin, register as apiRegister, getCurrentUser, updateProfile } from '@/services/api'
import { describeApiError } from '@/utils/apiError'

export const useAuthStore = defineStore('auth', () => {
    const token   = ref(localStorage.getItem('token') || null)
    const user    = ref(null)
    const loading = ref(false)

    const isLoggedIn = computed(() => !!token.value)

    function setSession(t, u) {
        localStorage.setItem('token', t)
        token.value = t
        user.value  = u
    }

    async function login(email, password) {
        loading.value = true
        try {
            const res = await apiLogin({ email, password })
            setSession(res.data.data.token, res.data.data.user)
            return { success: true }
        } catch (e) {
            return { success: false, message: describeApiError(e), unconfirmed: e.response?.data?.detail === 'unconfirmed' }
        } finally {
            loading.value = false
        }
    }

    async function register(username, email, password) {
        loading.value = true
        try {
            const res = await apiRegister({ username, email, password })
            // No sign-in yet: the emailed link has to be opened first
            if (res.data.data.confirm) return { success: true, confirm: true }
            setSession(res.data.data.token, res.data.data.user)
            return { success: true }
        } catch (e) {
            return { success: false, message: describeApiError(e) }
        } finally {
            loading.value = false
        }
    }

    async function fetchUser() {
        if (!token.value) return
        try {
            const res = await getCurrentUser()
            user.value = res.data.data
        } catch (e) {
            // a 401 is handled by the interceptor; anything else leaves the session alone
            console.warn('Could not fetch user:', e.message)
        }
    }

    async function saveProfile(data) {
        const res = await updateProfile(data)
        user.value = res.data.data
    }

    function markConfigured(value) {
        if (user.value) user.value = { ...user.value, configured: value }
    }

    function logout() {
        token.value = null
        user.value  = null
        localStorage.removeItem('token')
    }

    return { user, token, loading, isLoggedIn, login, register, fetchUser, saveProfile, markConfigured, logout }
})
