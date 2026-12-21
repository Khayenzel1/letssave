import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import {
    getSettings, updateSettings, getCategories, createCategory, updateCategory, deleteCategory,
    getPots, createPot, updatePot, deletePot, getRules, deleteRule, getAiStatus,
} from '@/services/api'
import { describeApiError } from '@/utils/apiError'
import { thisMonth } from '@/utils/format'
import { useTransactionsStore } from '@/stores/transactions'
import { useGoalsStore } from '@/stores/goals'
import { usePlanStore } from '@/stores/plan'
import { useChallengesStore } from '@/stores/challenges'

/** Settings, categories, pots and learned rules, plus the month being viewed. */
export const useBudgetStore = defineStore('budget', () => {
    const settings   = ref(null)
    const categories = ref([])
    const pots       = ref([])
    const rules      = ref([])
    const aiEnabled  = ref(false)
    const loading    = ref(false)
    const loaded     = ref(false)
    const error      = ref(null)   // null = fine; string = what went wrong
    const viewMonth  = ref(thisMonth())

    const variableCategories = computed(() =>
        categories.value.filter((c) => c.group === 'variable').sort((a, b) => a.position - b.position))
    const fixedCategories = computed(() =>
        categories.value.filter((c) => c.group === 'fixed').sort((a, b) => a.position - b.position))
    const variableBudget = computed(() => variableCategories.value.reduce((s, c) => s + c.monthly_limit, 0))
    const fixedBudget    = computed(() => fixedCategories.value.reduce((s, c) => s + c.monthly_limit, 0))

    const categoryById = computed(() => Object.fromEntries(categories.value.map((c) => [c.id, c])))
    const potById      = computed(() => Object.fromEntries(pots.value.map((p) => [p.id, p])))
    const goalsFund    = computed(() => pots.value.find((p) => p.is_goals_fund) || null)

    /** Pots with live balances from the transactions store */
    const potsWithBalance = computed(() => {
        const bal = useTransactionsStore().potBalances
        return [...pots.value]
            .sort((a, b) => a.position - b.position)
            .map((p) => ({ ...p, balance: bal[p.id] || 0 }))
    })

    async function loadAll() {
        loading.value = true
        error.value = null
        try {
            const [s, c, p, r] = await Promise.all([getSettings(), getCategories(), getPots(), getRules()])
            settings.value   = s.data.data
            categories.value = c.data.data
            pots.value       = p.data.data
            rules.value      = r.data.data
            await Promise.all([
                useTransactionsStore().fetchAll(),
                useGoalsStore().fetchAll(),
                usePlanStore().fetchAll(),
                useChallengesStore().fetchAll().catch(() => {}), // optional: never blocks the budget
            ])
            getAiStatus().then((res) => { aiEnabled.value = res.data.data.enabled }).catch(() => {})
            loaded.value = true
        } catch (e) {
            error.value = describeApiError(e)
        } finally {
            loading.value = false
        }
    }

    async function saveSettings(data) {
        settings.value = (await updateSettings(data)).data.data
    }

    async function addCategory(data) {
        categories.value.push((await createCategory(data)).data.data)
    }
    async function saveCategory(id, data) {
        const saved = (await updateCategory(id, data)).data.data
        categories.value = categories.value.map((c) => (c.id === id ? saved : c))
    }
    async function removeCategory(id) {
        await deleteCategory(id)
        categories.value = categories.value.filter((c) => c.id !== id)
        rules.value = rules.value.filter((r) => r.target !== `c:${id}`)
        await useTransactionsStore().fetchAll()
    }

    async function addPot(data) {
        const pot = (await createPot(data)).data.data
        pots.value.push(pot)
        return pot
    }
    async function savePot(id, data) {
        const saved = (await updatePot(id, data)).data.data
        pots.value = pots.value.map((p) => (p.id === id ? saved : p))
        // only one goals fund
        if (data.is_goals_fund) pots.value = pots.value.map((p) => (p.id === id ? p : { ...p, is_goals_fund: false }))
    }
    async function removePot(id) {
        await deletePot(id)
        pots.value = pots.value.filter((p) => p.id !== id)
        await Promise.all([useTransactionsStore().fetchAll(), usePlanStore().fetchAll()])
    }

    async function refreshRules() {
        rules.value = (await getRules()).data.data
    }
    async function forgetRule(id) {
        await deleteRule(id)
        rules.value = rules.value.filter((r) => r.id !== id)
    }

    function clear() {
        settings.value = null
        categories.value = []
        pots.value = []
        rules.value = []
        useChallengesStore().items = []
        loaded.value = false
        viewMonth.value = thisMonth()
    }

    return {
        settings, categories, pots, rules, aiEnabled, loading, loaded, error, viewMonth,
        variableCategories, fixedCategories, variableBudget, fixedBudget,
        categoryById, potById, goalsFund, potsWithBalance,
        loadAll, saveSettings, addCategory, saveCategory, removeCategory,
        addPot, savePot, removePot, refreshRules, forgetRule, clear,
    }
})
