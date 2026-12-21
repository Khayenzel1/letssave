<template>
  <div class="flex flex-col gap-6">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <div>
        <h1 class="text-[32px] font-bold leading-tight">Insights</h1>
        <p class="text-[var(--c-muted)]">{{ headline }}</p>
      </div>
      <MonthSwitcher v-model="budget.viewMonth" />
    </div>

    <div class="grid lg:grid-cols-2 gap-6">
      <section class="card">
        <h2 class="text-lg font-bold">Spending through {{ monthShort(month) }}</h2>
        <p class="text-sm text-[var(--c-muted)] mb-3">Your running total against an even pace through the month</p>
        <div class="h-[260px]"><Line :data="paceData" :options="paceOptions" /></div>
      </section>

      <section class="card">
        <h2 class="text-lg font-bold">Where it went in {{ monthShort(month) }}</h2>
        <p class="text-sm text-[var(--c-muted)] mb-3">Spending categories, fixed costs left out</p>
        <p v-if="!split.length" class="text-sm text-[var(--c-muted)] py-16 text-center">No spending logged this month.</p>
        <div v-else class="grid grid-cols-[minmax(0,1fr)_minmax(0,1fr)] gap-4 items-center">
          <div class="h-[220px]"><Doughnut :data="splitData" :options="doughnutOptions" /></div>
          <ul class="flex flex-col gap-2 text-sm">
            <li v-for="s in split" :key="s.name" class="flex items-center gap-2">
              <span class="w-2.5 h-2.5 rounded-full shrink-0" :style="{ background: s.color }" />
              <span class="flex-1 truncate text-[var(--c-muted)]">{{ s.name }}</span>
              <span class="num">{{ fmt(s.amount) }}</span>
            </li>
          </ul>
        </div>
      </section>

      <section class="card">
        <h2 class="text-lg font-bold">Spending by month, {{ year }}</h2>
        <p class="text-sm text-[var(--c-muted)] mb-3">Bars over the line are months that went over budget</p>
        <div class="h-[260px]"><Bar :data="monthlyData" :options="monthlyOptions" /></div>
      </section>

      <section class="card">
        <h2 class="text-lg font-bold">Savings, {{ year }}</h2>
        <p class="text-sm text-[var(--c-muted)] mb-3">Savings pots at each month end, against the payday plan</p>
        <div class="h-[260px]"><Line :data="savingsData" :options="savingsOptions" /></div>
      </section>

      <section class="card">
        <h2 class="text-lg font-bold mb-3">Top payees in {{ monthShort(month) }}</h2>
        <p v-if="!payees.length" class="text-sm text-[var(--c-muted)]">Nothing yet.</p>
        <ul class="flex flex-col gap-3">
          <li v-for="p in payees" :key="p.name">
            <div class="flex justify-between gap-2 text-sm mb-1">
              <span class="truncate">{{ p.name }} <span class="text-[var(--c-faint)]">· {{ p.count }}×</span></span>
              <span class="num">{{ fmt(p.amount) }}</span>
            </div>
            <ProgressBar :value="p.amount / payees[0].amount" tone="accent" :height="6" />
          </li>
        </ul>
      </section>

      <AiCoach :month="month" />
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { Line, Bar, Doughnut } from 'vue-chartjs'
import { cssVar, moneyOptions } from '@/utils/chartSetup'
import { useBudgetStore } from '@/stores/budget'
import { useTransactionsStore } from '@/stores/transactions'
import { usePlanStore } from '@/stores/plan'
import { useGoalsStore } from '@/stores/goals'
import { useMonthStats } from '@/composables/useMonthStats'
import MonthSwitcher from '@/components/common/MonthSwitcher.vue'
import ProgressBar from '@/components/common/ProgressBar.vue'
import AiCoach from '@/components/insights/AiCoach.vue'
import { daysInMonth, fmt, kes, monthShort, monthsOfYear, thisMonth } from '@/utils/format'

const budget = useBudgetStore()
const txs = useTransactionsStore()
const plan = usePlanStore()
const goals = useGoalsStore()

const month = computed(() => budget.viewMonth)
const year = computed(() => month.value.slice(0, 4))
const stats = useMonthStats(month)

const C = {
  grow: cssVar('--c-grow'), warn: cssVar('--c-warn'), over: cssVar('--c-over'),
  accent: cssVar('--c-accent'), faint: cssVar('--c-faint'), panel: cssVar('--c-panel'),
}

const isVariable = (t) => {
  const c = budget.categoryById[t.category_id]
  return t.kind === 'expense' && (!c || c.group === 'variable')
}

const headline = computed(() => {
  const s = stats.value
  if (!s.budget) return ''
  if (s.variable > s.budget) return `${monthShort(month.value)} went ${kes(s.variable - s.budget)} over the spending budget.`
  return `${kes(s.left)} of the ${monthShort(month.value)} spending budget is still unspent.`
})

// ── Pace ────────────────────────────────────────────────────────────────────
const paceData = computed(() => {
  const days = daysInMonth(month.value)
  const daily = Array(days).fill(0)
  for (const t of txs.inMonth(month.value)) if (isVariable(t)) daily[+t.date.slice(8) - 1] += t.amount
  const lastDay = month.value === thisMonth() ? stats.value.day : month.value < thisMonth() ? days : 0
  let run = 0
  const actual = daily.map((v, i) => { run += v; return i < lastDay ? run : null })
  return {
    labels: daily.map((_, i) => String(i + 1)),
    datasets: [
      { label: 'Spent', data: actual, borderColor: C.grow, backgroundColor: `${C.grow}22`, fill: true, tension: 0.25, pointRadius: 0, borderWidth: 2.5 },
      { label: 'Even pace', data: daily.map((_, i) => Math.round((stats.value.budget * (i + 1)) / days)), borderColor: C.faint, borderDash: [5, 5], pointRadius: 0, borderWidth: 1.5 },
    ],
  }
})
const paceOptions = moneyOptions({ scales: { x: { grid: { display: false }, ticks: { maxTicksLimit: 8 } }, y: { beginAtZero: true, ticks: { callback: (v) => (v >= 1000 ? `${v / 1000}k` : v) } } } })

// ── Category split ──────────────────────────────────────────────────────────
const split = computed(() => {
  const rows = budget.variableCategories
    .map((c) => ({ name: c.name, color: c.color, amount: stats.value.byCategory[c.id] || 0 }))
  if (stats.value.byCategory.none) rows.push({ name: 'Needs a category', color: C.warn, amount: stats.value.byCategory.none })
  return rows.filter((r) => r.amount > 0).sort((a, b) => b.amount - a.amount)
})
const splitData = computed(() => ({
  labels: split.value.map((s) => s.name),
  datasets: [{ data: split.value.map((s) => s.amount), backgroundColor: split.value.map((s) => s.color), borderColor: C.panel, borderWidth: 3 }],
}))
const doughnutOptions = {
  responsive: true, maintainAspectRatio: false, cutout: '62%',
  plugins: { legend: { display: false }, tooltip: { callbacks: { label: (ctx) => `${ctx.label}: ${kes(ctx.parsed)}` } } },
}

// ── Monthly spending ────────────────────────────────────────────────────────
const monthlyData = computed(() => {
  const months = monthsOfYear(year.value)
  const spent = months.map((m) => txs.inMonth(m).filter(isVariable).reduce((s, t) => s + t.amount, 0))
  return {
    labels: months.map(monthShort),
    datasets: [
      { type: 'bar', label: 'Spent', data: spent, borderRadius: 6,
        backgroundColor: spent.map((v) => (v > budget.variableBudget ? C.over : C.accent)) },
      { type: 'line', label: 'Budget', data: months.map(() => budget.variableBudget), borderColor: C.faint, borderDash: [5, 5], pointRadius: 0, borderWidth: 1.5 },
    ],
  }
})
const monthlyOptions = moneyOptions()

// ── Savings growth ──────────────────────────────────────────────────────────
const savingsData = computed(() => {
  const months = monthsOfYear(year.value)
  const savePots = new Set(budget.pots.filter((p) => p.kind === 'save').map((p) => p.id))
  const start = `${year.value}-01-01`
  const opening = txs.items.filter((t) => t.kind === 'move' && savePots.has(t.pot_id) && t.date < start)
    .reduce((s, t) => s + t.amount, 0)
  const now = thisMonth()

  let actualRun = opening
  let planRun = opening
  const actual = [], planned = []
  for (const m of months) {
    actualRun += txs.inMonth(m).filter((t) => t.kind === 'move' && savePots.has(t.pot_id)).reduce((s, t) => s + t.amount, 0)
    planRun += plan.forMonth(m).filter((i) => savePots.has(i.pot_id)).reduce((s, i) => s + i.amount, 0)
    planRun -= goals.items.filter((g) => g.target_month === m).reduce((s, g) => s + g.cost, 0)
    actual.push(m <= now ? Math.round(actualRun) : null)
    planned.push(Math.round(planRun))
  }
  return {
    labels: months.map(monthShort),
    datasets: [
      { label: 'Saved', data: actual, borderColor: C.grow, backgroundColor: `${C.grow}22`, fill: true, tension: 0.25, pointRadius: 3, borderWidth: 2.5 },
      { label: 'Plan (after goal purchases)', data: planned, borderColor: C.faint, borderDash: [5, 5], pointRadius: 0, borderWidth: 1.5 },
    ],
  }
})
const savingsOptions = moneyOptions()

// ── Payees ──────────────────────────────────────────────────────────────────
const payees = computed(() => {
  const map = {}
  for (const t of txs.inMonth(month.value)) {
    if (t.kind !== 'expense') continue
    const name = (t.party || budget.categoryById[t.category_id]?.name || 'Unnamed').trim()
    map[name] ??= { name, amount: 0, count: 0 }
    map[name].amount += t.amount
    map[name].count++
  }
  return Object.values(map).sort((a, b) => b.amount - a.amount).slice(0, 8)
})
</script>
