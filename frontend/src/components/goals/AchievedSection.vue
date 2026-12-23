<template>
  <div class="flex flex-col gap-8">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <p class="text-[var(--c-muted)]">Everything you've finished, kept here to look back on.</p>
      <select id="achieved-year" v-model="year" class="field !w-auto" aria-label="Year">
        <option v-for="y in years" :key="y" :value="y">{{ y }}</option>
        <option value="">All years</option>
      </select>
    </div>

    <!-- The year in numbers -->
    <section class="grid grid-cols-1 sm:grid-cols-3 gap-3">
      <div class="card">
        <p class="text-sm text-[var(--c-muted)]">Goals bought</p>
        <p class="num text-2xl font-bold mt-1">{{ goalRows.length }}</p>
        <p class="text-[13px] text-[var(--c-faint)] num mt-1">{{ kes(sum(goalRows, 'price_paid')) }} spent</p>
      </div>
      <div class="card">
        <p class="text-sm text-[var(--c-muted)]">Debts cleared</p>
        <p class="num text-2xl font-bold mt-1">{{ debtRows.length }}</p>
        <p class="text-[13px] text-[var(--c-faint)] num mt-1">{{ kes(sum(debtRows, 'paid')) }} paid off</p>
      </div>
      <div class="card">
        <p class="text-sm text-[var(--c-muted)]">Put into savings</p>
        <p class="num text-2xl font-bold mt-1 text-[var(--c-grow)]">{{ fmt(saved) }}</p>
        <p class="text-[13px] text-[var(--c-faint)] mt-1">{{ year ? `in ${year}` : 'since you started' }}</p>
      </div>
    </section>

    <section>
      <h2 class="text-xl font-bold mb-3">Goals you bought</h2>
      <p v-if="!goalRows.length" class="card text-[var(--c-muted)]">None {{ year ? `in ${year}` : '' }} yet. Tap <strong>Bought</strong> on a goal and it moves here.</p>
      <DataTable v-else :value="goalRows" dataKey="id" paginator :rows="10" :rowsPerPageOptions="[5, 10, 20]"
                 paginatorTemplate="FirstPageLink PrevPageLink PageLinks NextPageLink LastPageLink RowsPerPageDropdown"
                 :pageLinkSize="3" scrollable class="goals-table rounded-2xl overflow-hidden">
        <Column header="Goal" style="min-width: 130px">
          <template #body="{ data: g }"><span class="font-semibold">{{ g.name }}</span></template>
        </Column>
        <Column header="Bought" style="min-width: 105px">
          <template #body="{ data: g }"><span class="num whitespace-nowrap">{{ fullDay(g.bought_on) }}</span></template>
        </Column>
        <Column header="Planned" style="min-width: 80px">
          <template #body="{ data: g }"><span class="num text-[var(--c-muted)]">{{ fmt(g.cost) }}</span></template>
        </Column>
        <Column header="Paid" style="min-width: 80px">
          <template #body="{ data: g }"><span class="num font-semibold">{{ fmt(g.price_paid) }}</span></template>
        </Column>
        <Column header="" style="min-width: 100px">
          <template #body="{ data: g }">
            <div class="flex justify-end">
              <button class="btn btn-ghost !min-h-[36px] !px-3 !text-[13px] whitespace-nowrap" :aria-label="`Move ${g.name} back`" @click="emit('undo-goal', g)"><i class="pi pi-replay text-xs" /> Undo</button>
            </div>
          </template>
        </Column>
      </DataTable>
    </section>

    <section>
      <h2 class="text-xl font-bold mb-3">Debts you cleared</h2>
      <p v-if="!debtRows.length" class="card text-[var(--c-muted)]">None {{ year ? `in ${year}` : '' }} yet. A debt moves here once it's fully paid.</p>
      <DataTable v-else :value="debtRows" dataKey="id" paginator :rows="10" :rowsPerPageOptions="[5, 10, 20]"
                 paginatorTemplate="FirstPageLink PrevPageLink PageLinks NextPageLink LastPageLink RowsPerPageDropdown"
                 :pageLinkSize="3" scrollable class="goals-table rounded-2xl overflow-hidden">
        <Column header="Debt" style="min-width: 130px">
          <template #body="{ data: d }"><span class="font-semibold">{{ d.name }}</span></template>
        </Column>
        <Column header="Cleared" style="min-width: 105px">
          <template #body="{ data: d }"><span class="num whitespace-nowrap">{{ fullDay(d.clearedOn) }}</span></template>
        </Column>
        <Column header="Paid off" style="min-width: 80px">
          <template #body="{ data: d }"><span class="num font-semibold text-[var(--c-grow)]">{{ fmt(d.paid) }}</span></template>
        </Column>
        <Column header="" style="min-width: 180px">
          <template #body="{ data: d }">
            <div class="flex gap-1.5 justify-end">
              <button class="btn btn-ghost !min-h-[36px] !px-2 !text-[13px] whitespace-nowrap" @click="emit('borrow', d)"><i class="pi pi-plus text-xs" /> Borrowed again</button>
              <button class="btn btn-ghost !min-h-[36px] !px-3" :aria-label="`Edit ${d.name}`" @click="emit('edit-debt', d)"><i class="pi pi-pencil" /></button>
            </div>
          </template>
        </Column>
      </DataTable>
    </section>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import DataTable from 'primevue/datatable'
import Column from 'primevue/column'
import { useBudgetStore } from '@/stores/budget'
import { useGoalsStore } from '@/stores/goals'
import { useTransactionsStore } from '@/stores/transactions'
import { useDebts } from '@/composables/useDebts'
import { fmt, kes, dayLabel, todayISO } from '@/utils/format'

const emit = defineEmits(['undo-goal', 'borrow', 'edit-debt'])
const budget = useBudgetStore()
const goals = useGoalsStore()
const txs = useTransactionsStore()
const debts = useDebts()

const thisYear = todayISO().slice(0, 4)
const year = ref(thisYear)
const cleared = computed(() => debts.value.filter((d) => d.clearedOn))
const years = computed(() => [...new Set([
  thisYear, ...goals.bought.map((g) => g.bought_on.slice(0, 4)), ...cleared.value.map((d) => d.clearedOn.slice(0, 4)),
])].sort().reverse())

const inYear = (date) => date.startsWith(year.value) // '' matches every year
const newestFirst = (key) => (a, b) => b[key].localeCompare(a[key])
const goalRows = computed(() => goals.bought.filter((g) => inYear(g.bought_on)).sort(newestFirst('bought_on')))
const debtRows = computed(() => cleared.value.filter((d) => inYear(d.clearedOn)).sort(newestFirst('clearedOn')))
const saved = computed(() => txs.items
  .filter((t) => t.kind === 'move' && t.amount > 0 && inYear(t.date) && budget.potById[t.pot_id]?.kind === 'save')
  .reduce((s, t) => s + t.amount, 0))

const sum = (rows, key) => rows.reduce((s, r) => s + (r[key] || 0), 0)
const fullDay = (d) => `${dayLabel(d)} ${d.slice(0, 4)}`
</script>
