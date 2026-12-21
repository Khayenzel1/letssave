import { computed, unref } from 'vue'
import { useBudgetStore } from '@/stores/budget'
import { useTransactionsStore } from '@/stores/transactions'
import { daysInMonth, thisMonth, todayISO } from '@/utils/format'

/**
 * Spending numbers for one month. `month` may be a ref or a plain 'YYYY-MM'.
 * Variable spending = expenses in variable categories plus uncategorised ones.
 */
export function useMonthStats(month) {
    const budget = useBudgetStore()
    const txs = useTransactionsStore()

    return computed(() => {
        const m = unref(month)
        const rows = txs.inMonth(m)
        const byCategory = {}
        let variable = 0, fixed = 0, income = 0, saved = 0, uncategorised = 0

        for (const t of rows) {
            if (t.kind === 'expense') {
                const cat = budget.categoryById[t.category_id]
                byCategory[t.category_id ?? 'none'] = (byCategory[t.category_id ?? 'none'] || 0) + t.amount
                if (!cat) { variable += t.amount; uncategorised++ }
                else if (cat.group === 'fixed') fixed += t.amount
                else variable += t.amount
            } else if (t.kind === 'income') {
                income += t.amount
            } else if (t.kind === 'move' && t.amount > 0) {
                saved += t.amount
            }
        }

        const days = daysInMonth(m)
        const now = thisMonth()
        const day = m === now ? +todayISO().slice(8) : m < now ? days : 0
        const budgetTotal = budget.variableBudget
        return {
            month: m,
            rows,
            byCategory,
            variable,
            fixed,
            income,
            saved,
            uncategorised,
            budget: budgetTotal,
            left: budgetTotal - variable,
            day,
            days,
            monthShare: day / days,                                   // how much of the month has gone
            spentShare: budgetTotal > 0 ? variable / budgetTotal : 0, // how much of the budget has gone
        }
    })
}

/** Status colour for a spent/limit pair, using the user's warning threshold. */
export function limitTone(spent, limit, warnPct = 80) {
    if (limit <= 0) return spent > 0 ? 'over' : 'grow'
    if (spent > limit) return 'over'
    if (spent >= (limit * warnPct) / 100) return 'warn'
    return 'grow'
}

export const toneVar = (tone) => `var(--c-${tone})`
