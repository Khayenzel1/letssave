<template>
  <div class="flex flex-col gap-6">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <div>
        <h1 class="text-[32px] font-bold leading-tight">Payday plan</h1>
        <p class="text-[var(--c-muted)]">Bills first, savings second, spending last.</p>
      </div>
      <MonthSwitcher v-model="budget.viewMonth" />
    </div>

    <!-- Where the salary goes -->
    <section v-if="income > 0" class="card">
      <div class="flex flex-wrap justify-between gap-2 mb-3">
        <h2 class="text-lg font-bold">Where {{ kes(income) }} goes in {{ monthShort(month) }}</h2>
        <span class="text-sm" :class="unallocated < 0 ? 'text-[var(--c-over)]' : 'text-[var(--c-muted)]'">
          {{ unallocated < 0 ? `Over-planned by ${kes(-unallocated)}` : unallocated > 0 ? `${kes(unallocated)} not planned` : 'Every shilling has a job' }}
        </span>
      </div>
      <div class="flex h-5 rounded-full overflow-hidden bg-[var(--c-raised)]">
        <span v-for="s in split" :key="s.label" :style="{ width: `${(s.amount / Math.max(income, total)) * 100}%`, background: s.color }"
              :title="`${s.label}: ${kes(s.amount)}`" />
      </div>
      <ul class="flex flex-wrap gap-x-5 gap-y-1 mt-3 text-sm">
        <li v-for="s in split" :key="s.label" class="flex items-center gap-2">
          <span class="w-2.5 h-2.5 rounded-full" :style="{ background: s.color }" />
          <span class="text-[var(--c-muted)]">{{ s.label }}</span><span class="num">{{ fmt(s.amount) }}</span>
        </li>
      </ul>
    </section>

    <div class="grid lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)] gap-6 items-start">
      <!-- Checklist -->
      <section class="card">
        <div class="flex items-center justify-between gap-2 mb-3">
          <h2 class="text-lg font-bold">Checklist · {{ doneCount }}/{{ items.length }}</h2>
          <button class="btn btn-ghost !min-h-[40px]" @click="editing = { month }"><i class="pi pi-plus" /> Add</button>
        </div>
        <p v-if="!items.length" class="text-sm text-[var(--c-muted)] py-4">
          No plan for {{ monthLabel(month) }}.
          <button v-if="prevItems.length" class="text-[var(--c-accent)] font-semibold cursor-pointer" @click="copyFromPrevious">
            Copy {{ monthShort(addMonths(month, -1)) }}'s plan
          </button>
        </p>
        <ul class="flex flex-col gap-1">
          <li v-for="i in items" :key="i.id" class="flex items-center gap-2 rounded-xl hover:bg-[var(--c-hover)]">
            <button class="flex-1 min-w-0 flex items-center gap-3 px-2 py-2.5 text-left cursor-pointer" role="checkbox" :aria-checked="i.done"
                    @click="toggle(i)">
              <span class="w-7 h-7 shrink-0 rounded-lg border-2 flex items-center justify-center"
                    :class="i.done ? 'bg-[var(--c-grow)] border-[var(--c-grow)] text-[var(--c-on-grow)]' : 'border-[var(--c-border)]'">
                <i v-if="i.done" class="pi pi-check text-xs font-bold" />
              </span>
              <span class="flex-1 min-w-0">
                <span class="block" :class="{ 'line-through text-[var(--c-faint)]': i.done }">{{ i.label }}</span>
                <span v-if="i.pot_id" class="block text-[13px] text-[var(--c-faint)]">{{ i.paid_elsewhere ? 'already paid' : 'into' }} {{ i.paid_elsewhere ? '· ' : '' }}{{ budget.potById[i.pot_id]?.name }}</span>
              </span>
              <span v-if="i.amount" class="num font-semibold whitespace-nowrap">{{ fmt(i.amount) }}</span>
            </button>
            <button class="w-10 h-10 shrink-0 rounded-lg text-[var(--c-faint)] hover:bg-[var(--c-raised)] cursor-pointer" :aria-label="`Edit ${i.label}`"
                    @click="editing = i">
              <i class="pi pi-pencil text-xs" />
            </button>
          </li>
        </ul>
        <button v-if="items.length && laterEmpty.length" class="text-sm text-[var(--c-accent)] mt-4 cursor-pointer" @click="copyForward">
          Copy this plan to the {{ laterEmpty.length }} empty months after it
        </button>
      </section>

      <div class="flex flex-col gap-6">
        <!-- Year -->
        <section class="card">
          <h2 class="text-lg font-bold mb-3">{{ year }} at a glance</h2>
          <div class="grid grid-cols-4 gap-2">
            <button v-for="m in yearMonths" :key="m.month"
                    class="rounded-xl py-3 text-center cursor-pointer border-2"
                    :class="m.month === month ? 'border-[var(--c-accent)]' : 'border-transparent'"
                    :style="{ background: m.bg }" @click="budget.viewMonth = m.month">
              <span class="block font-semibold num" :style="{ color: m.fg }">{{ monthShort(m.month) }}</span>
              <span class="block text-[11px]" :style="{ color: m.fg }">{{ m.text }}</span>
            </button>
          </div>
        </section>

        <!-- Chama -->
        <section v-if="chamaMonthly > 0" class="card">
          <h2 class="text-lg font-bold">Chama</h2>
          <p class="text-sm text-[var(--c-muted)] mt-1">
            You put in {{ kes(chamaMonthly) }} a month. A payout should be about {{ kes(chamaPot) }}.
          </p>
          <p class="num text-2xl font-bold mt-3">{{ fmt(chamaReceived) }}</p>
          <p class="text-[13px] text-[var(--c-faint)]">received in {{ year }} ({{ chamaCount }} payouts)</p>
        </section>
      </div>
    </div>

    <PlanItemDialog v-model:item="editing" />
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useToast } from 'primevue/usetoast'
import { useBudgetStore } from '@/stores/budget'
import { usePlanStore } from '@/stores/plan'
import { useTransactionsStore } from '@/stores/transactions'
import MonthSwitcher from '@/components/common/MonthSwitcher.vue'
import PlanItemDialog from '@/components/plan/PlanItemDialog.vue'
import { describeApiError } from '@/utils/apiError'
import { addMonths, fmt, kes, monthLabel, monthShort, monthsOfYear, thisMonth } from '@/utils/format'

const budget = useBudgetStore()
const plan = usePlanStore()
const txs = useTransactionsStore()
const toast = useToast()
const editing = ref(null)

const month = computed(() => budget.viewMonth)
const year = computed(() => month.value.slice(0, 4))
const items = computed(() => plan.forMonth(month.value))
const prevItems = computed(() => plan.forMonth(addMonths(month.value, -1)))
const doneCount = computed(() => items.value.filter((i) => i.done).length)

const income = computed(() => budget.settings.income)
const split = computed(() => {
  const fixed = items.value.filter((i) => !i.pot_id).reduce((s, i) => s + i.amount, 0)
  const saved = items.value.filter((i) => i.pot_id && !i.paid_elsewhere) // paid from other money: not this month's salary
   .reduce((s, i) => s + i.amount, 0)
  return [
    { label: 'Fixed costs', amount: fixed, color: '#6f8579' },
    { label: 'Savings & payments', amount: saved, color: 'var(--c-grow)' },
    { label: 'Spending budget', amount: budget.variableBudget, color: 'var(--c-accent)' },
  ].filter((s) => s.amount > 0)
})
const total = computed(() => split.value.reduce((s, x) => s + x.amount, 0))
const unallocated = computed(() => income.value - total.value)

const laterEmpty = computed(() => {
  const out = []
  for (let m = addMonths(month.value, 1); m.slice(0, 4) === year.value; m = addMonths(m, 1)) {
    if (!plan.forMonth(m).length) out.push(m)
  }
  return out
})

const yearMonths = computed(() => {
  const now = thisMonth()
  return monthsOfYear(year.value).map((m) => {
    const list = plan.forMonth(m)
    const done = list.filter((i) => i.done).length
    if (!list.length) return { month: m, text: 'no plan', bg: 'var(--c-raised)', fg: 'var(--c-faint)' }
    if (done === list.length) return { month: m, text: 'done', bg: 'color-mix(in srgb, var(--c-grow) 22%, var(--c-panel))', fg: 'var(--c-grow)' }
    if (m < now) return { month: m, text: `${done}/${list.length}`, bg: 'color-mix(in srgb, var(--c-over) 18%, var(--c-panel))', fg: 'var(--c-over)' }
    if (m === now) return { month: m, text: `${done}/${list.length}`, bg: 'color-mix(in srgb, var(--c-warn) 16%, var(--c-panel))', fg: 'var(--c-warn)' }
    return { month: m, text: `${list.length} items`, bg: 'var(--c-raised)', fg: 'var(--c-muted)' }
  })
})

const chamaMonthly = computed(() => budget.settings.chama_contribution * budget.settings.chama_rounds)
const chamaPot = computed(() => budget.settings.chama_contribution * budget.settings.chama_members)
const chamaRows = computed(() => txs.items.filter((t) => t.source === 'chama' && t.date.startsWith(year.value)))
const chamaReceived = computed(() => chamaRows.value.reduce((s, t) => s + Math.abs(t.amount), 0))
const chamaCount = computed(() => chamaRows.value.length)

async function toggle(item) {
  try {
    await plan.toggle(item.id)
  } catch (e) {
    toast.add({ severity: 'error', summary: 'Not saved', detail: describeApiError(e), life: 5000 })
  }
}

async function copyFromPrevious() {
  await plan.copy(addMonths(month.value, -1), [month.value])
}

async function copyForward() {
  const n = await plan.copy(month.value, laterEmpty.value)
  toast.add({ severity: 'success', summary: `Copied to ${n} months`, life: 3000 })
}
</script>
