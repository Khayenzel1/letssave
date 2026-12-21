<template>
  <div class="flex flex-col gap-6">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <h1 class="text-[32px] font-bold leading-tight">Budget</h1>
      <div class="flex flex-wrap items-center gap-2">
        <SelectButton v-model="mode" :options="MODES" optionLabel="label" optionValue="value" :allowEmpty="false" aria-label="Period" />
        <MonthSwitcher v-if="mode === 'month'" v-model="budget.viewMonth" />
        <div v-else-if="mode === 'week'" class="inline-flex items-center gap-1 bg-[var(--c-panel)] border border-[var(--c-border-soft)] rounded-xl p-1">
          <button class="w-10 h-10 rounded-lg hover:bg-[var(--c-hover)] cursor-pointer" aria-label="Previous week" @click="week = addDays(week, -7)">
            <i class="pi pi-chevron-left text-sm" />
          </button>
          <button class="px-3 h-10 rounded-lg font-semibold num min-w-[140px] cursor-pointer hover:bg-[var(--c-hover)] whitespace-nowrap"
                  :title="week === weekStart() ? 'This week' : 'Back to this week'" @click="week = weekStart()">
            {{ weekLabel(week) }}
          </button>
          <button class="w-10 h-10 rounded-lg hover:bg-[var(--c-hover)] cursor-pointer" aria-label="Next week" @click="week = addDays(week, 7)">
            <i class="pi pi-chevron-right text-sm" />
          </button>
        </div>
        <span v-else class="text-sm text-[var(--c-muted)] num">{{ dayLabel(stats.from) }} {{ stats.from.slice(0, 4) }} – {{ dayLabel(stats.to) }} {{ stats.to.slice(0, 4) }}</span>
      </div>
    </div>

    <!-- Summary -->
    <section class="grid grid-cols-1 sm:grid-cols-3 gap-3">
      <div class="card">
        <p class="text-sm text-[var(--c-muted)]">Spending</p>
        <p class="num text-2xl font-bold mt-1">{{ fmt(stats.variable) }} <span class="text-base text-[var(--c-faint)] font-medium">/ {{ fmt(stats.budget) }}</span></p>
        <ProgressBar class="mt-3" :value="stats.spentShare" :tone="limitTone(stats.variable, stats.budget, alertPct)" :marker="stats.elapsed || null" />
      </div>
      <div class="card">
        <p class="text-sm text-[var(--c-muted)]">Fixed costs logged</p>
        <p class="num text-2xl font-bold mt-1">{{ fmt(stats.fixed) }} <span class="text-base text-[var(--c-faint)] font-medium">/ {{ fmt(stats.fixedBudget) }}</span></p>
        <ProgressBar class="mt-3" :value="stats.fixedBudget ? stats.fixed / stats.fixedBudget : 0" tone="accent" />
      </div>
      <div class="card">
        <p class="text-sm text-[var(--c-muted)]">Received · saved</p>
        <p class="num text-2xl font-bold mt-1"><span class="text-[var(--c-grow)]">{{ fmt(stats.income) }}</span> · {{ fmt(stats.saved) }}</p>
        <p class="text-[13px] text-[var(--c-faint)] mt-3">Income logged and money moved into pots {{ periodWord }}</p>
      </div>
    </section>

    <div class="grid lg:grid-cols-[minmax(0,5fr)_minmax(0,6fr)] gap-6 items-start">
      <!-- Categories -->
      <section class="card !px-3">
        <h2 class="text-lg font-bold px-3 mb-2">Spending categories</h2>
        <CategoryLine v-for="c in budget.variableCategories" :key="c.id" :category="scaled(c)" :spent="stats.byCategory[c.id] || 0"
                      :active="filterCategory === c.id" @select="toggleFilter(c.id)" @edit="editing = c" />
        <CategoryLine v-if="stats.byCategory.none" :category="{ id: 'none', name: 'Needs a category', monthly_limit: 0, color: 'var(--c-warn)' }"
                      :spent="stats.byCategory.none" :active="filterCategory === 'none'" @select="toggleFilter('none')" />
        <h2 class="text-lg font-bold px-3 mt-5 mb-2">Fixed costs</h2>
        <CategoryLine v-for="c in budget.fixedCategories" :key="c.id" :category="scaled(c)" :spent="stats.byCategory[c.id] || 0" fixed
                      :active="filterCategory === c.id" @select="toggleFilter(c.id)" @edit="editing = c" />
      </section>

      <!-- Transactions -->
      <section class="card !px-3">
        <div class="flex flex-wrap gap-2 px-3 mb-3">
          <h2 class="text-lg font-bold flex-1 min-w-[140px]">Transactions</h2>
          <RouterLink to="/import" class="btn btn-ghost !min-h-[40px] no-underline"><i class="pi pi-download" /> Import</RouterLink>
        </div>
        <div class="px-3 mb-2">
          <input id="tx-search" v-model="search" class="field" placeholder="Search payee or note" aria-label="Search transactions">
          <p class="text-[13px] text-[var(--c-faint)] mt-1.5">{{ shown.length }} {{ shown.length === 1 ? 'transaction' : 'transactions' }} {{ periodWord }}</p>
        </div>
        <div v-if="filterCategory" class="px-3 mb-2">
          <button class="text-xs px-3 py-1.5 rounded-full bg-[var(--c-raised)] cursor-pointer" @click="filterCategory = null">
            {{ filterName }} <i class="pi pi-times text-[10px] ml-1" />
          </button>
        </div>
        <p v-if="!shown.length" class="text-sm text-[var(--c-muted)] px-3 py-8 text-center">No transactions match.</p>
        <TransactionRow v-for="t in shown.slice(first, first + rows)" :key="t.id" :tx="t" @open="openTransaction($event)" />
        <Paginator v-if="shown.length > rows" v-model:first="first" v-model:rows="rows" :totalRecords="shown.length"
                   :rowsPerPageOptions="[10, 20, 50, 100]" class="mt-2"
                   template="FirstPageLink PrevPageLink PageLinks NextPageLink LastPageLink RowsPerPageDropdown"
                   :pageLinkSize="3" />
      </section>
    </div>

    <CategoryDialog v-model:category="editing" />
  </div>
</template>

<script setup>
import { ref, computed, inject, watch } from 'vue'
import { RouterLink } from 'vue-router'
import Paginator from 'primevue/paginator'
import { useBudgetStore } from '@/stores/budget'
import { useTransactionsStore } from '@/stores/transactions'
import { usePeriodStats, limitTone } from '@/composables/useMonthStats'
import MonthSwitcher from '@/components/common/MonthSwitcher.vue'
import ProgressBar from '@/components/common/ProgressBar.vue'
import TransactionRow from '@/components/transactions/TransactionRow.vue'
import CategoryLine from '@/components/budget/CategoryLine.vue'
import CategoryDialog from '@/components/budget/CategoryDialog.vue'
import { fmt, dayLabel, addDays, weekStart, weekLabel, thisMonth } from '@/utils/format'
import SelectButton from 'primevue/selectbutton'

const openTransaction = inject('openTransaction')
const budget = useBudgetStore()
const txs = useTransactionsStore()
const MODES = [{ label: 'Week', value: 'week' }, { label: 'Month', value: 'month' }, { label: 'All', value: 'all' }]
const mode = ref('month')
const week = ref(weekStart())
// Switching to Week opens the current week, or the first week of the month being viewed
watch(mode, (m) => {
  if (m === 'week') week.value = budget.viewMonth === thisMonth() ? weekStart() : weekStart(`${budget.viewMonth}-01`)
})
const stats = usePeriodStats(computed(() => ({ mode: mode.value, month: budget.viewMonth, week: week.value })))
const periodWord = computed(() => ({ week: 'this week', month: 'this month', all: 'in total' }[mode.value]))
const scaled = (c) => (stats.value.scale === 1 ? c : { ...c, monthly_limit: Math.round(c.monthly_limit * stats.value.scale) })
const alertPct = computed(() => budget.settings.alert_pct)

const search = ref('')
const filterCategory = ref(null)
const editing = ref(null)
const first = ref(0)
const rows = ref(20)

watch([search, filterCategory, () => stats.value.from, () => stats.value.to], () => { first.value = 0 })

const filterName = computed(() =>
  filterCategory.value === 'none' ? 'Needs a category' : budget.categoryById[filterCategory.value]?.name)

function toggleFilter(id) {
  filterCategory.value = filterCategory.value === id ? null : id
}

const shown = computed(() => {
  const q = search.value.trim().toLowerCase()
  return txs.sorted.filter((t) => {
    if (t.date < stats.value.from || t.date > stats.value.to) return false
    if (filterCategory.value === 'none' && !(t.kind === 'expense' && !budget.categoryById[t.category_id])) return false
    if (filterCategory.value && filterCategory.value !== 'none' && t.category_id !== filterCategory.value) return false
    if (q && !`${t.party} ${t.note}`.toLowerCase().includes(q)) return false
    return true
  })
})
</script>
