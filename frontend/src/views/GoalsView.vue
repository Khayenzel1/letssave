<template>
  <div class="flex flex-col gap-8">
    <div class="flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 class="text-[32px] font-bold leading-tight">Goals</h1>
        <p class="text-[var(--c-muted)]">{{ summary }}</p>
      </div>
      <button class="btn btn-primary" @click="editing = { mode: 'new' }"><i class="pi pi-plus" /> New goal</button>
    </div>

    <SelectButton v-model="tab" :options="tabs" optionLabel="label" optionValue="value" :allowEmpty="false" aria-label="Show" class="self-start -mt-2" />

    <AchievedSection v-if="tab === 'achieved'" @undo-goal="undoBuy" @borrow="(d) => move(d, 'out')" @edit-debt="editingDebt = $event" />
    <template v-else>
    <!-- Pots -->
    <section>
      <h2 class="text-xl font-bold mb-3">Savings & payments</h2>
      <DataTable :value="savingsPots" dataKey="id" paginator :rows="10" :rowsPerPageOptions="[5, 10, 20]"
                 paginatorTemplate="FirstPageLink PrevPageLink PageLinks NextPageLink LastPageLink RowsPerPageDropdown"
                 :pageLinkSize="3" scrollable class="goals-table rounded-2xl overflow-hidden">
        <Column header="Pot" style="min-width: 150px">
          <template #body="{ data: p }">
            <span class="font-semibold">{{ p.name }}</span>
            <i v-if="p.is_goals_fund" class="pi pi-flag text-xs text-[var(--c-grow)] ml-1.5" v-tooltip.top="'Pays for your goals'" aria-label="Pays for your goals" />
            <span class="block text-xs text-[var(--c-faint)]">{{ p.kind === 'bill' ? 'Bill' : 'Savings' }}</span>
          </template>
        </Column>
        <Column header="In it" style="min-width: 90px">
          <template #body="{ data: p }"><span class="num font-semibold" :class="{ 'text-[var(--c-over)]': p.balance < 0 }">{{ fmt(p.balance) }}</span></template>
        </Column>
        <Column header="Progress" style="min-width: 160px">
          <template #body="{ data: p }">
            <ProgressBar v-if="p.target > 0" :value="p.balance / p.target" :tone="p.balance >= p.target ? 'grow' : 'grow'" />
            <span class="text-[13px] text-[var(--c-muted)] num">{{ potCaption(p) }}</span>
          </template>
        </Column>
        <Column header="" style="min-width: 170px">
          <template #body="{ data: p }">
            <div class="flex gap-2 justify-end">
              <button class="btn btn-ghost !min-h-[36px] !px-3 !text-[13px] whitespace-nowrap" @click="move(p, 'in')"><i class="pi pi-plus text-xs" /> Add</button>
              <button class="btn btn-ghost !min-h-[36px] !px-3 !text-[13px] whitespace-nowrap" @click="move(p, 'out')"><i class="pi pi-minus text-xs" /> Take out</button>
            </div>
          </template>
        </Column>
      </DataTable>
    </section>

    <ChallengeSection />

    <!-- Debts -->
    <section>
      <div class="flex flex-wrap items-end justify-between gap-3 mb-3">
        <div>
          <h2 class="text-xl font-bold">Debts</h2>
          <p class="text-sm text-[var(--c-muted)] num">{{ debtRows.length ? `${kes(totalOwed)} owed in total` : clearedCount ? 'Nothing owed. Cleared debts are in the Achieved tab.' : 'Nothing tracked yet.' }}</p>
        </div>
        <button class="btn btn-ghost" @click="editingDebt = {}"><i class="pi pi-plus" /> Add a debt</button>
      </div>
      <div v-if="oldFuliza.length" class="card flex flex-col sm:flex-row sm:items-center gap-3 mb-3">
        <p class="flex-1 text-sm">
          {{ oldFuliza.length }} Fuliza rows you imported earlier are saved as income, spending or another pot.
          Move them into {{ fulizaPot ? `your ${fulizaPot.name} debt` : 'a Fuliza debt' }} so loans add to what you owe and repayments bring it down?
        </p>
        <button class="btn btn-primary whitespace-nowrap" :disabled="fixing" @click="fixOldFuliza">
          <i :class="fixing ? 'pi pi-spin pi-spinner' : 'pi pi-check'" /> Move them
        </button>
      </div>
      <DataTable v-if="debtRows.length" v-model:expandedRows="openDebts" :value="debtRows" dataKey="id" paginator :rows="10" :rowsPerPageOptions="[5, 10, 20]"
                 paginatorTemplate="FirstPageLink PrevPageLink PageLinks NextPageLink LastPageLink RowsPerPageDropdown"
                 :pageLinkSize="3" scrollable class="goals-table rounded-2xl overflow-hidden">
        <Column expander style="width: 2.5rem" />
        <Column header="Debt" style="min-width: 105px">
          <template #body="{ data: d }">
            <span class="font-semibold">{{ d.name }}</span>
            <span v-if="d.target" class="block text-xs text-[var(--c-faint)] num">started at {{ fmt(d.target) }}</span>
          </template>
        </Column>
        <Column header="Borrowed" style="min-width: 80px">
          <template #body="{ data: d }"><span class="num">{{ fmt(d.borrowed) }}</span></template>
        </Column>
        <Column header="Paid" style="min-width: 65px">
          <template #body="{ data: d }"><span class="num text-[var(--c-grow)]">{{ fmt(d.paid) }}</span></template>
        </Column>
        <Column header="Still owed" style="min-width: 100px">
          <template #body="{ data: d }">
            <span class="num font-semibold" :class="d.owed > 0 ? 'text-[var(--c-warn)]' : 'text-[var(--c-grow)]'">{{ fmt(d.owed) }}</span>
            <ProgressBar v-if="d.total > 0" class="mt-1" :value="d.paid / d.total" :tone="d.owed > 0 ? 'warn' : 'grow'" :height="6" />
          </template>
        </Column>
        <Column header="" style="min-width: 170px">
          <template #body="{ data: d }">
            <div class="flex gap-1.5 justify-end">
              <button class="btn btn-ghost !min-h-[36px] !px-2 !text-[13px] whitespace-nowrap" @click="move(d, 'in')"><i class="pi pi-check text-xs" /> Pay</button>
              <button class="btn btn-ghost !min-h-[36px] !px-2 !text-[13px] whitespace-nowrap" @click="move(d, 'out')"><i class="pi pi-plus text-xs" /> Borrowed</button>
              <button class="btn btn-ghost !min-h-[36px] !px-3" :aria-label="`Edit ${d.name}`" @click="editingDebt = d"><i class="pi pi-pencil" /></button>
            </div>
          </template>
        </Column>
        <template #expansion="{ data: d }">
          <p v-if="!d.history.length" class="text-sm text-[var(--c-muted)] px-2">No payments or borrowing logged yet.</p>
          <ul v-else class="flex flex-col text-sm max-h-72 overflow-y-auto px-2">
            <li v-for="t in d.history" :key="t.id" class="flex justify-between gap-2 py-1.5 border-t border-[var(--c-border-soft)] first:border-0">
              <span class="text-[var(--c-muted)]">{{ dayLabel(t.date) }} {{ t.date.slice(0, 4) }} · {{ t.amount > 0 ? 'paid' : 'borrowed' }}<template v-if="t.party && t.party !== d.name"> · {{ t.party }}</template></span>
              <span class="num" :class="t.amount > 0 ? 'text-[var(--c-grow)]' : 'text-[var(--c-warn)]'">{{ t.amount > 0 ? '−' : '+' }}{{ fmt(Math.abs(t.amount)) }}</span>
            </li>
          </ul>
        </template>
      </DataTable>
    </section>

    <!-- Goals timeline -->
    <section>
      <h2 class="text-xl font-bold mb-1">What you're saving for</h2>
      <p class="text-sm text-[var(--c-muted)] mb-4">The goals fund pays for these in date order: the earliest goal gets money first.</p>
      <p v-if="!progress.length" class="card text-[var(--c-muted)]">{{ goals.bought.length ? 'Nothing left on the list.' : 'No goals yet.' }} Tap <strong>New goal</strong> to add something to save for.</p>
      <DataTable v-if="progress.length" :value="progress" dataKey="id" paginator :rows="10" :rowsPerPageOptions="[5, 10, 20]"
                 paginatorTemplate="FirstPageLink PrevPageLink PageLinks NextPageLink LastPageLink RowsPerPageDropdown"
                 :pageLinkSize="3" scrollable class="goals-table rounded-2xl overflow-hidden">
        <Column header="Goal" style="min-width: 150px">
          <template #body="{ data: g }">
            <span class="font-semibold block">{{ g.name }}</span>
            <span class="text-xs px-2 py-0.5 rounded-full font-semibold whitespace-nowrap inline-block mt-1" :style="{ background: CHIP[g.status].bg, color: CHIP[g.status].fg }">
              {{ CHIP[g.status].label }}
            </span>
          </template>
        </Column>
        <Column header="Buy in" style="min-width: 90px">
          <template #body="{ data: g }"><span class="num whitespace-nowrap">{{ g.target_month ? `${monthShort(g.target_month)} ${g.target_month.slice(0, 4)}` : '—' }}</span></template>
        </Column>
        <Column header="Cost" style="min-width: 80px">
          <template #body="{ data: g }"><span class="num">{{ fmt(g.cost) }}</span></template>
        </Column>
        <Column header="Saved" style="min-width: 150px">
          <template #body="{ data: g }">
            <ProgressBar :value="g.progress" :tone="g.status === 'late' ? 'warn' : 'grow'" />
            <span class="text-[13px] text-[var(--c-muted)] num">{{ fmt(g.share) }} of {{ fmt(g.cost) }}</span>
          </template>
        </Column>
        <Column header="" style="min-width: 150px">
          <template #body="{ data: g }">
            <div class="flex gap-2 justify-end">
              <button class="btn !min-h-[36px] !text-[13px] whitespace-nowrap" :class="g.status === 'ready' ? 'btn-primary' : 'btn-ghost'" @click="editing = { ...g, mode: 'buy' }">
                <i class="pi pi-shopping-bag" /> Bought
              </button>
              <button class="btn btn-ghost !min-h-[36px] !px-3" :aria-label="`Edit ${g.name}`" @click="editing = { ...g, mode: 'edit' }"><i class="pi pi-pencil" /></button>
            </div>
          </template>
        </Column>
      </DataTable>
    </section>

    </template>

    <GoalDialog v-model:goal="editing" />
    <DebtDialog v-model:debt="editingDebt" />
  </div>
</template>

<script setup>
import { ref, computed, inject } from 'vue'
import { useBudgetStore } from '@/stores/budget'
import { useGoalsStore } from '@/stores/goals'
import { useGoalProgress } from '@/composables/useGoalProgress'
import SelectButton from 'primevue/selectbutton'
import DataTable from 'primevue/datatable'
import Column from 'primevue/column'
import { useDebts } from '@/composables/useDebts'
import AchievedSection from '@/components/goals/AchievedSection.vue'
import GoalDialog from '@/components/goals/GoalDialog.vue'
import DebtDialog from '@/components/goals/DebtDialog.vue'
import ChallengeSection from '@/components/goals/ChallengeSection.vue'
import { useToast } from 'primevue/usetoast'
import { useTransactionsStore } from '@/stores/transactions'
import { fulizaType } from '@/utils/mpesa'
import { describeApiError } from '@/utils/apiError'
import ProgressBar from '@/components/common/ProgressBar.vue'
import { fmt, kes, dayLabel, monthShort, pct } from '@/utils/format'

const CHIP = {
  ready:  { label: 'Ready to buy',    bg: 'color-mix(in srgb, var(--c-grow) 20%, transparent)', fg: 'var(--c-grow)' },
  saving: { label: 'Saving',          bg: 'var(--c-raised)', fg: 'var(--c-muted)' },
  late:   { label: 'Behind schedule', bg: 'color-mix(in srgb, var(--c-warn) 20%, transparent)', fg: 'var(--c-warn)' },
}

const openTransaction = inject('openTransaction')
const budget = useBudgetStore()
const goals = useGoalsStore()
const allProgress = useGoalProgress()
const progress = computed(() => allProgress.value.filter((g) => g.status !== 'bought')) // bought ones are in the Achieved tab
const editing = ref(null)
const editingDebt = ref(null)
const txs = useTransactionsStore()
const toast = useToast()
const fixing = ref(false)

const savingsPots = computed(() => budget.potsWithBalance.filter((p) => p.kind !== 'debt'))
const openDebts = ref({})
const debts = useDebts()
const debtRows = computed(() => debts.value.filter((d) => !d.clearedOn))
const clearedCount = computed(() => debts.value.length - debtRows.value.length)
const tab = ref('active')
const tabs = computed(() => {
  const done = goals.bought.length + clearedCount.value
  return [{ label: 'Active', value: 'active' }, { label: done ? `Achieved (${done})` : 'Achieved', value: 'achieved' }]
})
const totalOwed = computed(() => debtRows.value.reduce((s, d) => s + d.owed, 0))
function potCaption(p) {
  if (p.kind === 'bill') return p.target > 0 && p.balance >= p.target ? 'Fully paid' : `${fmt(p.balance)} paid of ${fmt(p.target)}`
  if (!p.target) return 'saved'
  return p.balance >= p.target ? 'Target reached' : `${pct(p.balance, p.target)}% of ${fmt(p.target)}`
}
const fulizaPot = computed(() => budget.pots.find((p) => p.kind === 'debt' && /fuliza/i.test(p.name)))

/** Fuliza rows saved before debts existed: loans as income, repayments as spending or in another pot. */
const oldFuliza = computed(() => txs.items.filter((t) => {
  const type = fulizaType(t.party)
  if (type === 'loan') return !(t.kind === 'move' && t.pot_id === fulizaPot.value?.id)
  if (type === 'repay') return !(t.kind === 'move' && t.pot_id === fulizaPot.value?.id)
  return false
}))

async function fixOldFuliza() {
  fixing.value = true
  try {
    const pot = fulizaPot.value || await budget.addPot({ name: 'Fuliza', kind: 'debt', target: 0 })
    for (const t of [...oldFuliza.value]) {
      const amount = Math.abs(t.amount)
      await txs.update(t.id, { kind: 'move', pot_id: pot.id, amount: fulizaType(t.party) === 'loan' ? -amount : amount })
    }
    toast.add({ severity: 'success', summary: 'Fuliza is now tracked as a debt', life: 4000 })
  } catch (e) {
    toast.add({ severity: 'error', summary: 'Not all rows moved', detail: describeApiError(e), life: 6000 })
  } finally {
    fixing.value = false
  }
}

const summary = computed(() => {
  const open = progress.value
  const left = open.reduce((s, g) => s + g.cost - g.share, 0)
  return open.length ? `${open.length} to go · ${kes(left)} still to save` : goals.bought.length ? 'Everything on the list is bought.' : 'Nothing on the list yet.'
})

function move(pot, direction) {
  openTransaction(null, { kind: 'move', pot_id: pot.id, direction, party: pot.name })
}

async function undoBuy(goal) {
  try {
    await goals.undo(goal.id)
    toast.add({ severity: 'success', summary: `${goal.name} is back on your list`, life: 3000 })
  } catch (e) {
    toast.add({ severity: 'error', summary: 'Not undone', detail: describeApiError(e), life: 5000 })
  }
}
</script>
