<template>
  <div class="flex flex-col gap-8">
    <div class="flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 class="text-[32px] font-bold leading-tight">Goals</h1>
        <p class="text-[var(--c-muted)]">{{ summary }}</p>
      </div>
      <button class="btn btn-primary" @click="editing = { mode: 'new' }"><i class="pi pi-plus" /> New goal</button>
    </div>

    <!-- Pots -->
    <section>
      <h2 class="text-xl font-bold mb-3">Savings & payments</h2>
      <div class="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-3">
        <PotCard v-for="p in savingsPots" :key="p.id" :pot="p">
          <div class="flex gap-2 mt-1">
            <button class="btn btn-ghost flex-1 !min-h-[40px] !px-2 !text-[13px] whitespace-nowrap" @click="move(p, 'in')">
              <i class="pi pi-plus text-xs" /> {{ p.kind === 'debt' ? 'Pay' : 'Add' }}
            </button>
            <button class="btn btn-ghost flex-1 !min-h-[40px] !px-2 !text-[13px] whitespace-nowrap" @click="move(p, 'out')">
              <i class="pi pi-minus text-xs" /> Take out
            </button>
          </div>
        </PotCard>
      </div>
    </section>

    <!-- Debts -->
    <section>
      <div class="flex flex-wrap items-end justify-between gap-3 mb-3">
        <div>
          <h2 class="text-xl font-bold">Debts</h2>
          <p class="text-sm text-[var(--c-muted)] num">{{ debts.length ? `${kes(totalOwed)} owed in total` : 'Nothing tracked yet.' }}</p>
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
      <div class="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-3">
        <DebtCard v-for="d in debts" :key="d.id" :debt="d" @log="(dir) => move(d, dir)" @edit="editingDebt = d" />
      </div>
    </section>

    <!-- Goals timeline -->
    <section>
      <h2 class="text-xl font-bold mb-1">What you're saving for</h2>
      <p class="text-sm text-[var(--c-muted)] mb-4">The goals fund pays for these in date order: the earliest goal gets money first.</p>
      <p v-if="!progress.length" class="card text-[var(--c-muted)]">No goals yet. Tap <strong>New goal</strong> to add the first thing you're saving for.</p>
      <DataTable v-if="progress.length" :value="progress" dataKey="id" paginator :rows="10" :rowsPerPageOptions="[5, 10, 20]"
                 paginatorTemplate="FirstPageLink PrevPageLink PageLinks NextPageLink LastPageLink RowsPerPageDropdown"
                 :pageLinkSize="3" scrollable class="goals-table rounded-2xl overflow-hidden"
                 :rowClass="(g) => (g.status === 'bought' ? 'opacity-60' : '')">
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
            <template v-if="g.status === 'bought'">
              <span class="text-sm text-[var(--c-muted)] num">Bought {{ dayLabel(g.bought_on) }} for {{ fmt(g.price_paid) }}</span>
            </template>
            <template v-else>
              <ProgressBar :value="g.progress" :tone="g.status === 'late' ? 'warn' : 'grow'" />
              <span class="text-[13px] text-[var(--c-muted)] num">{{ fmt(g.share) }} of {{ fmt(g.cost) }}</span>
            </template>
          </template>
        </Column>
        <Column header="" style="min-width: 150px">
          <template #body="{ data: g }">
            <div class="flex gap-2 justify-end">
              <button v-if="g.status === 'bought'" class="btn btn-ghost !min-h-[36px] !text-[13px]" @click="undoBuy(g)"><i class="pi pi-replay" /> Undo</button>
              <button v-else class="btn !min-h-[36px] !text-[13px] whitespace-nowrap" :class="g.status === 'ready' ? 'btn-primary' : 'btn-ghost'" @click="editing = { ...g, mode: 'buy' }">
                <i class="pi pi-shopping-bag" /> Bought
              </button>
              <button class="btn btn-ghost !min-h-[36px] !px-3" :aria-label="`Edit ${g.name}`" @click="editing = { ...g, mode: 'edit' }"><i class="pi pi-pencil" /></button>
            </div>
          </template>
        </Column>
      </DataTable>
    </section>

    <GoalDialog v-model:goal="editing" />
    <DebtDialog v-model:debt="editingDebt" />
  </div>
</template>

<script setup>
import { ref, computed, inject } from 'vue'
import { useBudgetStore } from '@/stores/budget'
import { useGoalsStore } from '@/stores/goals'
import { useGoalProgress } from '@/composables/useGoalProgress'
import PotCard from '@/components/goals/PotCard.vue'
import DataTable from 'primevue/datatable'
import Column from 'primevue/column'
import GoalDialog from '@/components/goals/GoalDialog.vue'
import DebtCard from '@/components/goals/DebtCard.vue'
import DebtDialog from '@/components/goals/DebtDialog.vue'
import { useToast } from 'primevue/usetoast'
import { useTransactionsStore } from '@/stores/transactions'
import { fulizaType } from '@/utils/mpesa'
import { describeApiError } from '@/utils/apiError'
import ProgressBar from '@/components/common/ProgressBar.vue'
import { fmt, kes, dayLabel, monthShort } from '@/utils/format'

const CHIP = {
  bought: { label: 'Bought',          bg: 'var(--c-hover)', fg: 'var(--c-muted)' },
  ready:  { label: 'Ready to buy',    bg: 'color-mix(in srgb, var(--c-grow) 20%, transparent)', fg: 'var(--c-grow)' },
  saving: { label: 'Saving',          bg: 'var(--c-raised)', fg: 'var(--c-muted)' },
  late:   { label: 'Behind schedule', bg: 'color-mix(in srgb, var(--c-warn) 20%, transparent)', fg: 'var(--c-warn)' },
}

const openTransaction = inject('openTransaction')
const budget = useBudgetStore()
const goals = useGoalsStore()
const progress = useGoalProgress()
const editing = ref(null)
const editingDebt = ref(null)
const txs = useTransactionsStore()
const toast = useToast()
const fixing = ref(false)

const savingsPots = computed(() => budget.potsWithBalance.filter((p) => p.kind !== 'debt'))
const debts = computed(() => budget.potsWithBalance.filter((p) => p.kind === 'debt'))
const owedOn = (d) => {
  let paid = 0, borrowed = 0
  for (const t of txs.items) if (t.kind === 'move' && t.pot_id === d.id) t.amount > 0 ? (paid += t.amount) : (borrowed -= t.amount)
  return Math.max(0, (d.target || 0) + borrowed - paid)
}
const totalOwed = computed(() => debts.value.reduce((s, d) => s + owedOn(d), 0))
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
  const open = progress.value.filter((g) => g.status !== 'bought')
  const left = open.reduce((s, g) => s + g.cost - g.share, 0)
  return open.length ? `${open.length} to go · ${kes(left)} still to save` : 'Everything on the list is bought.'
})

function move(pot, direction) {
  openTransaction(null, { kind: 'move', pot_id: pot.id, direction, party: pot.name })
}

async function undoBuy(goal) {
  await goals.undo(goal.id)
}
</script>
