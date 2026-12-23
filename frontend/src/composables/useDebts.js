import { computed } from 'vue'
import { useBudgetStore } from '@/stores/budget'
import { useTransactionsStore } from '@/stores/transactions'

/**
 * Every debt with its history and totals. A debt is a pot of kind "debt":
 * target = owed when tracking began, moves in = payments, moves out = new borrowing.
 * `clearedOn` is the date it was last fully paid off, or null while something is owed.
 */
export function useDebts() {
    const budget = useBudgetStore()
    const txs = useTransactionsStore()

    return computed(() => budget.potsWithBalance.filter((p) => p.kind === 'debt').map((d) => {
        const history = txs.sorted.filter((t) => t.kind === 'move' && t.pot_id === d.id)
        const paid = history.reduce((s, t) => s + (t.amount > 0 ? t.amount : 0), 0)
        const borrowed = history.reduce((s, t) => s + (t.amount < 0 ? -t.amount : 0), 0)
        const total = (d.target || 0) + borrowed
        const owed = Math.max(0, Math.round((total - paid) * 100) / 100)

        let clearedOn = null
        if (owed === 0 && paid > 0) {
            // Walk forward by day to find when the balance last reached zero
            const byDay = {}
            for (const t of history) byDay[t.date] = (byDay[t.date] || 0) + t.amount
            let left = d.target || 0
            for (const day of Object.keys(byDay).sort()) {
                left = Math.round((left - byDay[day]) * 100) / 100
                if (left > 0) clearedOn = null
                else clearedOn ??= day
            }
        }
        return { ...d, history, paid, borrowed, total, owed, clearedOn }
    }))
}
