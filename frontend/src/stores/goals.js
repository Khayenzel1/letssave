import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { getGoals, createGoal, updateGoal, deleteGoal, buyGoal, undoGoal } from '@/services/api'
import { useTransactionsStore } from '@/stores/transactions'

export const useGoalsStore = defineStore('goals', () => {
    const items = ref([])

    const ordered = computed(() =>
        [...items.value].sort((a, b) =>
            (a.target_month || '9999').localeCompare(b.target_month || '9999') || a.position - b.position))

    const open   = computed(() => ordered.value.filter((g) => !g.bought_on))
    const bought = computed(() => ordered.value.filter((g) => g.bought_on))

    async function fetchAll() {
        const res = await getGoals()
        items.value = res.data.data
    }

    function replace(goal) {
        const idx = items.value.findIndex((g) => g.id === goal.id)
        if (idx === -1) items.value.push(goal)
        else items.value[idx] = goal
    }

    async function add(data)        { replace((await createGoal(data)).data.data) }
    async function save(id, data)   { replace((await updateGoal(id, data)).data.data) }

    // Buying, undoing and deleting move money in the goals fund, so refresh transactions too
    async function remove(id) {
        await deleteGoal(id)
        items.value = items.value.filter((g) => g.id !== id)
        await useTransactionsStore().fetchAll()
    }
    async function buy(id, data) {
        replace((await buyGoal(id, data)).data.data)
        await useTransactionsStore().fetchAll()
    }
    async function undo(id) {
        replace((await undoGoal(id)).data.data)
        await useTransactionsStore().fetchAll()
    }

    return { items, ordered, open, bought, fetchAll, add, save, remove, buy, undo }
})
