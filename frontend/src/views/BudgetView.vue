<template>
  <div class="flex flex-col gap-6">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <h1 class="text-[32px] font-bold leading-tight">Budget</h1>
      <MonthSwitcher v-model="budget.viewMonth" />
    </div>

    <!-- Summary -->
    <section class="grid grid-cols-1 sm:grid-cols-3 gap-3">
      <div class="card">
        <p class="text-sm text-[var(--c-muted)]">Spending</p>
        <p class="num text-2xl font-bold mt-1">{{ fmt(stats.variable) }} <span class="text-base text-[var(--c-faint)] font-medium">/ {{ fmt(stats.budget) }}</span></p>
        <ProgressBar class="mt-3" :value="stats.spentShare" :tone="limitTone(stats.variable, stats.budget, alertPct)" :marker="stats.day ? stats.monthShare : null" />
      </div>
      <div class="card">
        <p class="text-sm text-[var(--c-muted)]">Fixed costs logged</p>
        <p class="num text-2xl font-bold mt-1">{{ fmt(stats.fixed) }} <span class="text-base text-[var(--c-faint)] font-medium">/ {{ fmt(budget.fixedBudget) }}</span></p>
        <ProgressBar class="mt-3" :value="budget.fixedBudget ? stats.fixed / budget.fixedBudget : 0" tone="accent" />
      </div>
      <div class="card">
        <p class="text-sm text-[var(--c-muted)]">Received · saved</p>
        <p class="num text-2xl font-bold mt-1"><span class="text-[var(--c-grow)]">{{ fmt(stats.income) }}</span> · {{ fmt(stats.saved) }}</p>
        <p class="text-[13px] text-[var(--c-faint)] mt-3">Income logged and money moved into pots this month</p>
      </div>
    </section>

    <div class="grid lg:grid-cols-[minmax(0,5fr)_minmax(0,6fr)] gap-6 items-start">
      <!-- Categories -->
      <section class="card !px-3">
        <h2 class="text-lg font-bold px-3 mb-2">Spending categories</h2>
        <CategoryLine v-for="c in budget.variableCategories" :key="c.id" :category="c" :spent="stats.byCategory[c.id] || 0"
                      :active="filterCategory === c.id" @select="toggleFilter(c.id)" @edit="editing = c" />
        <CategoryLine v-if="stats.byCategory.none" :category="{ id: 'none', name: 'Needs a category', monthly_limit: 0, color: 'var(--c-warn)' }"
                      :spent="stats.byCategory.none" :active="filterCategory === 'none'" @select="toggleFilter('none')" />
        <h2 class="text-lg font-bold px-3 mt-5 mb-2">Fixed costs</h2>
        <CategoryLine v-for="c in budget.fixedCategories" :key="c.id" :category="c" :spent="stats.byCategory[c.id] || 0" fixed
                      :active="filterCategory === c.id" @select="toggleFilter(c.id)" @edit="editing = c" />
      </section>

      <!-- Transactions -->
      <section class="card !px-3">
        <div class="flex flex-wrap gap-2 px-3 mb-3">
          <h2 class="text-lg font-bold flex-1 min-w-[140px]">Transactions</h2>
          <RouterLink to="/import" class="btn btn-ghost !min-h-[40px] no-underline"><i class="pi pi-download" /> Import</RouterLink>
        </div>
        <div class="grid grid-cols-[minmax(0,1fr)_auto] gap-2 px-3 mb-2">
          <input id="tx-search" v-model="search" class="field" placeholder="Search payee or note" aria-label="Search transactions">
          <label class="flex items-center gap-2 text-sm text-[var(--c-muted)] whitespace-nowrap px-1">
            <input id="tx-all-months" v-model="allMonths" type="checkbox" class="w-4 h-4 accent-[var(--c-grow)]"> All months
          </label>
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
import { useMonthStats, limitTone } from '@/composables/useMonthStats'
import MonthSwitcher from '@/components/common/MonthSwitcher.vue'
import ProgressBar from '@/components/common/ProgressBar.vue'
import TransactionRow from '@/components/transactions/TransactionRow.vue'
import CategoryLine from '@/components/budget/CategoryLine.vue'
import CategoryDialog from '@/components/budget/CategoryDialog.vue'
import { fmt } from '@/utils/format'

const openTransaction = inject('openTransaction')
const budget = useBudgetStore()
const txs = useTransactionsStore()
const stats = useMonthStats(computed(() => budget.viewMonth))
const alertPct = computed(() => budget.settings.alert_pct)

const search = ref('')
const allMonths = ref(false)
const filterCategory = ref(null)
const editing = ref(null)
const first = ref(0)
const rows = ref(20)

watch([search, allMonths, filterCategory, () => budget.viewMonth], () => { first.value = 0 })

const filterName = computed(() =>
  filterCategory.value === 'none' ? 'Needs a category' : budget.categoryById[filterCategory.value]?.name)

function toggleFilter(id) {
  filterCategory.value = filterCategory.value === id ? null : id
}

const shown = computed(() => {
  const q = search.value.trim().toLowerCase()
  return txs.sorted.filter((t) => {
    if (!allMonths.value && !t.date.startsWith(budget.viewMonth)) return false
    if (filterCategory.value === 'none' && !(t.kind === 'expense' && !budget.categoryById[t.category_id])) return false
    if (filterCategory.value && filterCategory.value !== 'none' && t.category_id !== filterCategory.value) return false
    if (q && !`${t.party} ${t.note}`.toLowerCase().includes(q)) return false
    return true
  })
})
</script>
