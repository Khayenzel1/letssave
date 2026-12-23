import axios from 'axios'
import router from '@/router'
import { useAuthStore } from '@/stores/auth'
import { useBudgetStore } from '@/stores/budget'

const api = axios.create({
    baseURL: import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:5000/api',
    headers: { 'Content-Type': 'application/json' },
    // Render's free tier sleeps; the first request after a nap can take ~50 s
    timeout: 70000,
})

// ─── REQUEST INTERCEPTOR ───────────────────────────────────────────────────
api.interceptors.request.use(
    (config) => {
        const token = localStorage.getItem('token')
        if (token) {
            config.headers.set('Authorization', `Bearer ${token}`)
        }
        return config
    },
    (error) => Promise.reject(error)
)

// ─── RESPONSE INTERCEPTOR ──────────────────────────────────────────────────
api.interceptors.response.use(
    (response) => response,
    (error) => {
        // A rejected sign-in: clear it everywhere (storage AND the in-memory store, or the
        // router still thinks we're signed in and bounces back with no token at all)
        const isLoginCall = /\/auth\/(login|register)$/.test(error.config?.url || '')
        if (error.response?.status === 401 && !isLoginCall) {
            useAuthStore().logout()
            useBudgetStore().clear()
            if (router.currentRoute.value.name !== 'Login') {
                router.replace({ name: 'Login', query: { expired: '1' } })
            }
        }
        return Promise.reject(error)
    }
)

// ─── AUTH ──────────────────────────────────────────────────────────────────
export const login          = (credentials) => api.post('/auth/login', credentials)
export const register       = (userData)    => api.post('/auth/register', userData)
export const getCurrentUser = ()            => api.get('/auth/me')
export const updateProfile  = (data)        => api.put('/auth/me', data)
export const changePassword = (data)        => api.post('/auth/change-password', data)
export const confirmEmail   = (token)       => api.post('/auth/confirm-email', { token })
export const resendConfirmation = (email)   => api.post('/auth/resend-confirmation', { email })
export const forgotPassword = (email)       => api.post('/auth/forgot-password', { email })
export const resetPassword  = (data)        => api.post('/auth/reset-password', data)
export const deleteAccount  = (password)    => api.delete('/auth/me', { data: { password } })

// ─── SETUP & SETTINGS ──────────────────────────────────────────────────────
export const setupBudget    = (data) => api.post('/setup/', data)
export const getSettings    = ()     => api.get('/settings/')
export const updateSettings = (data) => api.put('/settings/', data)

// ─── CATEGORIES ────────────────────────────────────────────────────────────
export const getCategories  = ()         => api.get('/categories/')
export const createCategory = (data)     => api.post('/categories/', data)
export const updateCategory = (id, data) => api.put(`/categories/${id}`, data)
export const deleteCategory = (id)       => api.delete(`/categories/${id}`)

// ─── POTS ──────────────────────────────────────────────────────────────────
// Savings challenges (52-week)
export const getChallenges   = ()         => api.get('/challenges/')
export const createChallenge = (data)     => api.post('/challenges/', data)
export const updateChallenge = (id, data) => api.put(`/challenges/${id}`, data)
export const deleteChallenge = (id)       => api.delete(`/challenges/${id}`)

export const getPots   = ()         => api.get('/pots/')
export const createPot = (data)     => api.post('/pots/', data)
export const updatePot = (id, data) => api.put(`/pots/${id}`, data)
export const deletePot = (id)       => api.delete(`/pots/${id}`)

// ─── TRANSACTIONS ──────────────────────────────────────────────────────────
export const getTransactions   = (params)   => api.get('/transactions/', { params })
export const createTransaction = (data)     => api.post('/transactions/', data)
export const updateTransaction = (id, data) => api.put(`/transactions/${id}`, data)
export const deleteTransaction = (id)       => api.delete(`/transactions/${id}`)
export const importTransactions = (rows)    => api.post('/transactions/bulk', { transactions: rows })
export const getKnownRefs      = (refs)     => api.post('/transactions/known-refs', { refs })

// ─── GOALS ─────────────────────────────────────────────────────────────────
export const getGoals   = ()             => api.get('/goals/')
export const createGoal = (data)         => api.post('/goals/', data)
export const updateGoal = (id, data)     => api.put(`/goals/${id}`, data)
export const deleteGoal = (id)           => api.delete(`/goals/${id}`)
export const buyGoal    = (id, data)     => api.post(`/goals/${id}/buy`, data)
export const undoGoal   = (id)           => api.post(`/goals/${id}/undo`)

// ─── PAYDAY PLAN ───────────────────────────────────────────────────────────
export const getPlan        = (params)   => api.get('/plan/', { params })
export const createPlanItem = (data)     => api.post('/plan/', data)
export const updatePlanItem = (id, data) => api.put(`/plan/${id}`, data)
export const deletePlanItem = (id)       => api.delete(`/plan/${id}`)
export const togglePlanItem = (id)       => api.post(`/plan/${id}/toggle`)
export const copyPlanMonth  = (data)     => api.post('/plan/copy', data)

// ─── RULES ─────────────────────────────────────────────────────────────────
export const getRules   = ()   => api.get('/rules/')
export const deleteRule = (id) => api.delete(`/rules/${id}`)

// ─── AI ────────────────────────────────────────────────────────────────────
export const getAiStatus    = ()     => api.get('/ai/status')
export const askCoach       = (data) => api.post('/ai/coach', data, { timeout: 120000 })
export const aiCategorize   = (data) => api.post('/ai/categorize', data, { timeout: 120000 })

// ─── DATA ──────────────────────────────────────────────────────────────────
export const exportData = ()       => api.get('/data/export')
export const importData = (backup) => api.post('/data/import', backup)
export const resetData  = ()       => api.delete('/data/')

export default api
