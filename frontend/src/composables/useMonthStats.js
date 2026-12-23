import { computed, unref } from 'vue'
import { useBudgetStore } from '@/stores/budget'
import { useTransactionsStore } from '@/stores/transactions'
import { daysInMonth, thisMonth, todayISO, addDays, addMonths, daysBetween, payDate, payMonthOf } from '@/utils/format'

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
        let variable = 0, fixed = 0, income = 0, saved = 0, debtPaid = 0, uncategorised = 0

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
                // Paying a debt isn't saving
                if (budget.potById[t.pot_id]?.kind === 'debt') debtPaid += t.amount
                else saved += t.amount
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
            debtPaid,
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

/**
 * Spending numbers for a week, a month or everything.
 * period: { mode: 'week' | 'month' | 'range' | 'all', month: 'YYYY-MM', week: 'YYYY-MM-DD' (a Monday),
 *           from, to: 'YYYY-MM-DD' (range only), scale: months' worth of budget (range only, optional) }
 * Limits are monthly, so they are scaled to the period: a week gets 7/30 of them,
 * "all" gets one month's worth for every month the records cover.
 */
export function usePeriodStats(period) {
    const budget = useBudgetStore()
    const txs = useTransactionsStore()

    return computed(() => {
        const p = unref(period)
        const today = todayISO()
        let from, to, scale, elapsed
        if (p.mode === 'week') {
            from = p.week
            to = addDays(p.week, 6)
            scale = 7 / 30.44
            elapsed = today < from ? 0 : today > to ? 1 : (daysBetween(from, today) + 1) / 7
        } else if (p.mode === 'month') {
            from = `${p.month}-01`
            to = `${p.month}-${String(daysInMonth(p.month)).padStart(2, '0')}`
            scale = 1
            const days = daysInMonth(p.month)
            elapsed = today < from ? 0 : today > to ? 1 : +today.slice(8) / days
        } else if (p.mode === 'range') {
            from = p.from
            to = p.to
            const days = daysBetween(from, to) + 1
            scale = p.scale ?? days / 30.44
            elapsed = today < from ? 0 : today > to ? 1 : (daysBetween(from, today) + 1) / days
        } else {
            const dates = txs.items.map((t) => t.date).sort()
            from = dates[0] || today
            to = today > (dates.at(-1) || today) ? today : dates.at(-1)
            const months = (+to.slice(0, 4) - +from.slice(0, 4)) * 12 + (+to.slice(5, 7) - +from.slice(5, 7)) + 1
            scale = months
            elapsed = null
        }

        const rows = txs.items.filter((t) => t.date >= from && t.date <= to)
        const byCategory = {}
        let variable = 0, fixed = 0, income = 0, saved = 0, debtPaid = 0, uncategorised = 0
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
                // Paying a debt isn't saving
                if (budget.potById[t.pot_id]?.kind === 'debt') debtPaid += t.amount
                else saved += t.amount
            }
        }
        const budgetTotal = Math.round(budget.variableBudget * scale)
        return {
            from, to, scale, rows, byCategory, variable, fixed, income, saved, debtPaid, uncategorised,
            budget: budgetTotal,
            fixedBudget: Math.round(budget.fixedBudget * scale),
            left: budgetTotal - variable,
            elapsed,
            spentShare: budgetTotal > 0 ? variable / budgetTotal : 0,
        }
    })
}

/**
 * Spending numbers for the current pay period (one payday to the day before the next),
 * plus `nextPayday`, `day` of `days`, and `share` (how much of the period has gone).
 */
export function usePayPeriodStats() {
    const budget = useBudgetStore()
    const period = computed(() => {
        const settings = budget.settings || {}
        const month = payMonthOf(todayISO(), settings)
        const nextPayday = payDate(addMonths(month, 1), settings)
        return { mode: 'range', from: payDate(month, settings), to: addDays(nextPayday, -1), scale: 1, nextPayday }
    })
    const stats = usePeriodStats(period)
    return computed(() => {
        const { from, nextPayday } = period.value
        const day = daysBetween(from, todayISO()) + 1
        const days = daysBetween(from, nextPayday)
        return { ...stats.value, nextPayday, day, days, share: day / days }
    })
}
