import { createRouter, createWebHashHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const routes = [
    {
        path: '/login',
        name: 'Login',
        component: () => import('@/views/LoginView.vue'),
        meta: { requiresAuth: false }
    },
    {
        path: '/register',
        name: 'Register',
        component: () => import('@/views/RegisterView.vue'),
        meta: { requiresAuth: false }
    },
    {
        path: '/confirm-email',
        name: 'ConfirmEmail',
        component: () => import('@/views/ConfirmEmailView.vue'),
        meta: { requiresAuth: false }
    },
    {
        path: '/forgot-password',
        name: 'ForgotPassword',
        component: () => import('@/views/ForgotPasswordView.vue'),
        meta: { requiresAuth: false }
    },
    {
        path: '/reset-password',
        name: 'ResetPassword',
        component: () => import('@/views/ResetPasswordView.vue'),
        meta: { requiresAuth: false }
    },
    {
        path: '/setup',
        name: 'Setup',
        component: () => import('@/views/SetupView.vue'),
        meta: { requiresAuth: true }
    },
    {
        path: '/',
        component: () => import('@/layouts/AppLayout.vue'),
        meta: { requiresAuth: true, requiresBudget: true },
        children: [
            { path: '',          name: 'Home',     component: () => import('@/views/HomeView.vue') },
            { path: 'budget',    name: 'Budget',   component: () => import('@/views/BudgetView.vue') },
            { path: 'goals',     name: 'Goals',    component: () => import('@/views/GoalsView.vue') },
            { path: 'plan',      name: 'Plan',     component: () => import('@/views/PlanView.vue') },
            { path: 'insights',  name: 'Insights', component: () => import('@/views/InsightsView.vue') },
            { path: 'import',    name: 'Import',   component: () => import('@/views/ImportView.vue') },
            { path: 'settings',  name: 'Settings', component: () => import('@/views/SettingsView.vue') },
        ]
    },
    { path: '/:pathMatch(.*)*', redirect: '/' },
]

const router = createRouter({
    // Hash URLs (/#/budget): GitHub Pages has no rewrite rules, so deep links
    // and refreshes on a history-mode path would 404.
    history: createWebHashHistory(),
    routes,
    scrollBehavior: () => ({ top: 0 }),
})

router.beforeEach(async (to) => {
    const authStore = useAuthStore()
    const isAuthenticated = authStore.isLoggedIn

    if (to.meta.requiresAuth && !isAuthenticated) {
        return { name: 'Login' }
    }
    if (isAuthenticated && (to.name === 'Login' || to.name === 'Register')) {
        return { name: 'Home' }
    }

    // A signed-in user with no budget yet goes to setup first, and back again after
    if (isAuthenticated && (to.meta.requiresBudget || to.name === 'Setup')) {
        if (!authStore.user) await authStore.fetchUser()
        const configured = authStore.user?.configured
        if (configured === false && to.name !== 'Setup') return { name: 'Setup' }
        if (configured === true && to.name === 'Setup') return { name: 'Home' }
    }
    return true
})

export default router
