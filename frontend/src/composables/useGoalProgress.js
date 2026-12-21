import { computed } from 'vue'
import { useBudgetStore } from '@/stores/budget'
import { useGoalsStore } from '@/stores/goals'
import { useTransactionsStore } from '@/stores/transactions'
import { thisMonth } from '@/utils/format'

/**
 * Shares the goals fund out across open goals in date order: the earliest goal
 * gets money first. A goal is "ready" once its share covers its cost.
 */
export function useGoalProgress() {
    const budget = useBudgetStore()
    const goals = useGoalsStore()
    const txs = useTransactionsStore()

    return computed(() => {
        const fund = budget.goalsFund
        let left = Math.max(0, fund ? txs.potBalances[fund.id] || 0 : 0)
        const now = thisMonth()
        return goals.ordered.map((g) => {
            if (g.bought_on) return { ...g, status: 'bought', share: g.cost, progress: 1 }
            const share = Math.min(left, g.cost)
            left -= share
            const ready = g.cost > 0 && share >= g.cost
            const late = !ready && g.target_month && g.target_month < now
            return {
                ...g,
                share,
                progress: g.cost > 0 ? share / g.cost : 0,
                status: ready ? 'ready' : late ? 'late' : 'saving',
            }
        })
    })
}
