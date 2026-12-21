import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import {
    getTransactions, createTransaction as apiCreate, updateTransaction as apiUpdate,
    deleteTransaction as apiDelete, importTransactions,
} from '@/services/api'

/**
 * Every transaction the user has, loaded once. A personal budget is a few
 * thousand rows a year at most, so stats, charts and pot balances are all
 * worked out here rather than in extra API calls.
 */
export const useTransactionsStore = defineStore('transactions', () => {
    const items   = ref([])
    const loading = ref(false)

    const sorted = computed(() =>
        [...items.value].sort((a, b) => (b.date === a.date ? b.id - a.id : b.date.localeCompare(a.date))))

    /** pot id -> balance (money moved in minus money moved out) */
    const potBalances = computed(() => {
        const out = {}
        for (const t of items.value) {
            if (t.kind === 'move' && t.pot_id) out[t.pot_id] = (out[t.pot_id] || 0) + t.amount
        }
        return out
    })

    const inMonth = (month) => items.value.filter((t) => t.date.startsWith(month))

    async function fetchAll() {
        loading.value = true
        try {
            const res = await getTransactions()
            items.value = res.data.data
        } finally {
            loading.value = false
        }
    }

    async function create(data) {
        const res = await apiCreate(data)
        items.value.push(res.data.data)
        return res.data.data
    }

    async function update(id, data) {
        const res = await apiUpdate(id, data)
        const idx = items.value.findIndex((t) => t.id === id)
        if (idx !== -1) items.value[idx] = res.data.data
        return res.data.data
    }

    async function remove(id) {
        const res = await apiDelete(id)
        items.value = items.value.filter((t) => t.id !== id)
        return res.data.data // the deleted row, for undo
    }

    /** Put a deleted row back (undo). Its id changes; plan/goal refs are not restored. */
    async function restore(row) {
        const { id, ref: rowRef, ...rest } = row
        return create(rowRef && !/^(plan|goal):/.test(rowRef) ? { ...rest, ref: rowRef } : rest)
    }

    /** Saves in batches: the API takes at most 1000 rows per call, and a year's statement has thousands. */
    async function bulkImport(rows, onProgress) {
        const total = { created: 0, skipped: 0, problems: [] }
        for (let i = 0; i < rows.length; i += 500) {
            const res = await importTransactions(rows.slice(i, i + 500))
            const d = res.data.data
            items.value.push(...d.transactions)
            total.created += d.created
            total.skipped += d.skipped
            total.problems.push(...d.problems)
            onProgress?.(Math.min(i + 500, rows.length), rows.length)
        }
        return total
    }

    return { items, loading, sorted, potBalances, inMonth, fetchAll, create, update, remove, restore, bulkImport }
})
