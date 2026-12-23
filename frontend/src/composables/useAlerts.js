import { computed } from 'vue'
import { useBudgetStore } from '@/stores/budget'
import { usePlanStore } from '@/stores/plan'
import { usePayPeriodStats } from '@/composables/useMonthStats'
import { useGoalProgress } from '@/composables/useGoalProgress'
import { kes, dayLabel, monthShort, thisMonth, todayISO, pct } from '@/utils/format'

const ORDER = { over: 0, warn: 1, info: 2 }

/**
 * Everything worth flagging right now, most urgent first.
 * Each alert: { level: 'over' | 'warn' | 'info', title, detail, to }
 */
export function useAlerts() {
    const budget = useBudgetStore()
    const plan = usePlanStore()
    const month = thisMonth()
    const stats = usePayPeriodStats() // spending alerts run payday to payday
    const goals = useGoalProgress()

    return computed(() => {
        if (!budget.loaded || !budget.settings) return []
        const s = budget.settings
        const st = stats.value
        const out = []

        for (const c of budget.variableCategories) {
            const spent = st.byCategory[c.id] || 0
            if (c.monthly_limit > 0 && spent > c.monthly_limit) {
                out.push({ level: 'over', title: `${c.name} is over its limit`,
                    detail: `${kes(spent)} spent of ${kes(c.monthly_limit)}.`, to: '/budget' })
            } else if (c.monthly_limit > 0 && spent >= (c.monthly_limit * s.alert_pct) / 100) {
                out.push({ level: 'warn', title: `${c.name} is at ${pct(spent, c.monthly_limit)}%`,
                    detail: `${kes(c.monthly_limit - spent)} left until payday on ${dayLabel(st.nextPayday)}.`, to: '/budget' })
            } else if (!c.monthly_limit && spent > 0) {
                out.push({ level: 'warn', title: `Unplanned spending: ${c.name}`,
                    detail: `${kes(spent)} since payday with no budget for it.`, to: '/budget' })
            }
        }

        if (s.pace_alerts && st.budget > 0 && st.spentShare > st.share + 0.1 && st.spentShare <= 1) {
            out.push({ level: 'warn', title: 'Spending is running ahead',
                detail: `${pct(st.variable, st.budget)}% of the budget is gone and only ${st.day} of ${st.days} days have passed. Next payday is ${dayLabel(st.nextPayday)}.`,
                to: '/' })
        }
        if (st.budget > 0 && st.variable > st.budget) {
            out.push({ level: 'over', title: 'Over the spending budget for this pay period',
                detail: `${kes(st.variable - st.budget)} more than planned.`, to: '/budget' })
        }

        const items = plan.forMonth(month)
        const notDone = items.filter((i) => !i.done)
        if (notDone.length && +todayISO().slice(8) > s.payday_day) {
            const owed = notDone.reduce((a, i) => a + i.amount, 0)
            out.push({ level: 'warn', title: `Payday checklist: ${notDone.length} not done`,
                detail: owed > 0 ? `Move ${kes(owed)} as planned for ${monthShort(month)}.` : `Finish the ${monthShort(month)} list: ${notDone[0].label}.`, to: '/plan' })
        }

        for (const p of budget.potsWithBalance) {
            if (p.kind === 'debt' && p.target > p.balance) {
                out.push({ level: 'warn', title: `${p.name}: ${kes(p.target - p.balance)} still to pay`,
                    detail: 'Clear it before saving for purchases.', to: '/goals' })
            }
            if (p.kind === 'save' && p.balance < 0) {
                out.push({ level: 'over', title: `${p.name} is below zero`,
                    detail: `More came out than went in (${kes(p.balance)}).`, to: '/goals' })
            }
        }

        if (st.uncategorised) {
            out.push({ level: 'info', title: `${st.uncategorised} transactions need a category`,
                detail: 'They count against your spending budget until you sort them.', to: '/budget' })
        }

        for (const g of goals.value) {
            if (g.status === 'ready') {
                out.push({ level: 'info', title: `${g.name} is fully saved for`,
                    detail: `${kes(g.cost)} is ready in the goals fund.`, to: '/goals' })
            } else if (g.status === 'late') {
                out.push({ level: 'warn', title: `${g.name} is behind`,
                    detail: `Planned for ${monthShort(g.target_month)}; ${kes(g.cost - g.share)} still to save.`, to: '/goals' })
            }
        }

        return out.sort((a, b) => ORDER[a.level] - ORDER[b.level])
    })
}
