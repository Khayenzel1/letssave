import { defineStore } from 'pinia'
import { ref } from 'vue'
import {
    getPlan, createPlanItem, updatePlanItem, deletePlanItem, togglePlanItem, copyPlanMonth,
} from '@/services/api'
import { useTransactionsStore } from '@/stores/transactions'

/** The payday checklist, every month. Ticking an item with a pot moves money into it. */
export const usePlanStore = defineStore('plan', () => {
    const items = ref([])

    const forMonth = (month) =>
        items.value.filter((i) => i.month === month).sort((a, b) => a.position - b.position || a.id - b.id)

    async function fetchAll() {
        const res = await getPlan()
        items.value = res.data.data
    }

    function replace(item) {
        const idx = items.value.findIndex((i) => i.id === item.id)
        if (idx === -1) items.value.push(item)
        else items.value[idx] = item
    }

    async function add(data) { replace((await createPlanItem(data)).data.data) }

    async function save(id, data) {
        replace((await updatePlanItem(id, data)).data.data)
        await useTransactionsStore().fetchAll()
    }

    async function remove(id) {
        await deletePlanItem(id)
        items.value = items.value.filter((i) => i.id !== id)
        await useTransactionsStore().fetchAll()
    }

    async function toggle(id) {
        const item = items.value.find((i) => i.id === id)
        if (item) item.done = !item.done // optimistic
        try {
            replace((await togglePlanItem(id)).data.data)
        } catch (e) {
            if (item) item.done = !item.done
            throw e
        }
        await useTransactionsStore().fetchAll()
    }

    async function copy(from, to) {
        const res = await copyPlanMonth({ from, to })
        await fetchAll()
        return res.data.data.months
    }

    return { items, forMonth, fetchAll, add, save, remove, toggle, copy }
})
