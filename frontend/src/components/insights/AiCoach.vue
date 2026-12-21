<template>
  <section class="card">
    <div class="flex items-center gap-3 mb-1">
      <span class="w-9 h-9 rounded-xl bg-[var(--c-raised)] flex items-center justify-center"><i class="pi pi-sparkles text-[var(--c-accent)]" /></span>
      <h2 class="text-lg font-bold">Ask the AI coach</h2>
    </div>
    <p v-if="!budget.aiEnabled" class="text-sm text-[var(--c-muted)] mt-2">
      Not switched on for this server. Add an <code>ANTHROPIC_API_KEY</code> to the API's environment on Render to use it.
    </p>
    <template v-else>
      <p class="text-sm text-[var(--c-muted)] mb-4">It sees this month's totals, limits, pots and goals — no payee names or notes.</p>
      <form class="flex flex-col sm:flex-row gap-2" @submit.prevent="ask(question)">
        <input id="ai-question" v-model="question" class="field flex-1" maxlength="500" placeholder="e.g. Can I afford the phone in June?">
        <button type="submit" class="btn btn-primary" :disabled="loading || !question.trim()"><i class="pi pi-send" /> Ask</button>
      </form>
      <button class="btn btn-ghost mt-2 w-full sm:w-auto" :disabled="loading" @click="ask('')">
        <i :class="loading ? 'pi pi-spin pi-spinner' : 'pi pi-search'" /> Review my {{ monthShort(month) }}
      </button>
      <div v-if="answer || problem" class="mt-4 p-4 rounded-xl bg-[var(--c-raised)] whitespace-pre-wrap leading-relaxed"
           :class="{ 'text-[var(--c-over)]': problem }">{{ problem || answer }}</div>
    </template>
  </section>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useBudgetStore } from '@/stores/budget'
import { useGoalProgress } from '@/composables/useGoalProgress'
import { useMonthStats } from '@/composables/useMonthStats'
import { askCoach } from '@/services/api'
import { describeApiError } from '@/utils/apiError'
import { monthLabel, monthShort } from '@/utils/format'

const props = defineProps({ month: { type: String, required: true } })
const budget = useBudgetStore()
const goals = useGoalProgress()
const stats = useMonthStats(computed(() => props.month))

const question = ref('')
const answer = ref('')
const problem = ref('')
const loading = ref(false)

/** Totals only: what the coach needs, nothing that names who was paid. */
function summary() {
  const s = stats.value
  return {
    month: monthLabel(props.month),
    currency: 'KES',
    monthly_take_home: budget.settings.income,
    day_of_month: s.day,
    days_in_month: s.days,
    spending_budget: s.budget,
    spent_so_far: s.variable,
    fixed_costs_logged: s.fixed,
    income_logged: s.income,
    categories: [...budget.variableCategories, ...budget.fixedCategories].map((c) => ({
      name: c.name, type: c.group, monthly_limit: c.monthly_limit, spent: Math.round(s.byCategory[c.id] || 0),
    })),
    uncategorised_spending: Math.round(s.byCategory.none || 0),
    pots: budget.potsWithBalance.map((p) => ({ name: p.name, kind: p.kind, balance: p.balance, target: p.target })),
    goals: goals.value.map((g) => ({ name: g.name, cost: g.cost, planned_month: g.target_month, status: g.status, saved: Math.round(g.share) })),
  }
}

async function ask(q) {
  loading.value = true
  problem.value = ''
  answer.value = ''
  try {
    const res = await askCoach({ summary: summary(), question: q })
    answer.value = res.data.data.answer
  } catch (e) {
    problem.value = describeApiError(e)
  } finally {
    loading.value = false
  }
}
</script>
