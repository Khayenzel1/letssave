<template>
  <section>
    <div class="flex flex-wrap items-end justify-between gap-3 mb-3">
      <div>
        <h2 class="text-xl font-bold">Savings challenge</h2>
        <p class="text-sm text-[var(--c-muted)]">Save a little more every week. Tick a week when the money has gone in.</p>
      </div>
      <button v-if="!challenges.items.length" class="btn btn-ghost" @click="editing = {}"><i class="pi pi-plus" /> Start a challenge</button>
    </div>

    <p v-if="!challenges.items.length" class="card text-[var(--c-muted)]">
      No challenge yet. The classic one saves KES 100 in week 1, 200 in week 2, and so on up to 5,200 in week 52: KES 137,800 in a year.
    </p>

    <div v-for="c in views" :key="c.id" class="flex flex-col gap-3 mb-6">
      <!-- Summary -->
      <div class="card flex flex-col gap-3">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <div class="min-w-0">
            <p class="font-semibold text-lg truncate">{{ c.name }}</p>
            <p class="text-sm text-[var(--c-muted)]">
              Into {{ c.potName }} · started {{ dayLabel(c.start_date) }} {{ c.start_date.slice(0, 4) }}
            </p>
          </div>
          <button class="btn btn-ghost !min-h-[36px] !px-3" :aria-label="`Edit ${c.name}`" @click="editing = c"><i class="pi pi-pencil" /></button>
        </div>
        <div>
          <p class="num text-2xl font-bold">{{ fmt(c.saved) }} <span class="text-base text-[var(--c-faint)] font-medium">/ {{ fmt(c.total) }}</span></p>
          <ProgressBar class="mt-2" :value="c.saved / c.total" :tone="c.behind > 0 ? 'warn' : 'grow'" :marker="c.expected / c.total || null" />
          <p class="text-sm mt-1.5" :class="c.behind > 0 ? 'text-[var(--c-warn)]' : 'text-[var(--c-muted)]'">
            {{ c.doneCount }} of {{ c.weeks }} weeks done ·
            <template v-if="c.current < 1">starts {{ dayLabel(c.start_date) }}</template>
            <template v-else-if="c.behind > 0">{{ kes(c.behind) }} behind ({{ c.missed }} {{ c.missed === 1 ? 'week' : 'weeks' }} missed)</template>
            <template v-else-if="c.current > c.weeks">finished</template>
            <template v-else>on track</template>
          </p>
        </div>
        <div v-if="c.thisWeek" class="flex flex-wrap items-center justify-between gap-3 rounded-xl bg-[var(--c-raised)] px-4 py-3">
          <p>
            <span class="text-sm text-[var(--c-muted)]">This week · week {{ c.thisWeek.n }}</span>
            <span class="block num text-xl font-bold">{{ kes(c.thisWeek.amount) }}</span>
          </p>
          <button v-if="!c.thisWeek.tx" class="btn btn-primary" :disabled="!c.pot_id || busy" @click="markDone(c, c.thisWeek)">
            <i class="pi pi-check" /> Mark this week done
          </button>
          <span v-else class="text-[var(--c-grow)] font-semibold"><i class="pi pi-check-circle" /> Done</span>
        </div>
        <p v-if="!c.pot_id" class="text-sm text-[var(--c-warn)]">Its pot was deleted. Edit the challenge and choose a pot to save into.</p>
      </div>

      <!-- Weeks -->
      <DataTable :value="c.list" dataKey="n" paginator :rows="13" :first="c.firstRow" :rowsPerPageOptions="[13, 26, 52]"
                 paginatorTemplate="FirstPageLink PrevPageLink PageLinks NextPageLink LastPageLink RowsPerPageDropdown"
                 :pageLinkSize="4" scrollable class="goals-table rounded-2xl overflow-hidden"
                 :rowClass="(w) => (w.n === c.current ? 'week-current' : '')">
        <Column header="Week" style="min-width: 70px">
          <template #body="{ data: w }"><span class="num font-semibold">{{ w.n }}</span></template>
        </Column>
        <Column header="Week of" style="min-width: 100px">
          <template #body="{ data: w }"><span class="num whitespace-nowrap">{{ dayLabel(w.date) }} {{ w.date.slice(0, 4) }}</span></template>
        </Column>
        <Column header="Save" style="min-width: 80px">
          <template #body="{ data: w }"><span class="num font-semibold">{{ fmt(w.amount) }}</span></template>
        </Column>
        <Column header="Total by then" style="min-width: 100px">
          <template #body="{ data: w }"><span class="num text-[var(--c-muted)]">{{ fmt(w.running) }}</span></template>
        </Column>
        <Column header="" style="min-width: 170px">
          <template #body="{ data: w }">
            <div class="flex items-center justify-end gap-2">
              <span class="text-xs px-2 py-0.5 rounded-full font-semibold whitespace-nowrap" :style="CHIP[w.status].style">{{ CHIP[w.status].label }}</span>
              <button v-if="w.tx" class="btn btn-ghost !min-h-[34px] !px-2 !text-[13px]" :aria-label="`Undo week ${w.n}`" :disabled="busy" @click="undo(w)">
                <i class="pi pi-replay text-xs" />
              </button>
              <button v-else class="btn btn-ghost !min-h-[34px] !px-2 !text-[13px] whitespace-nowrap" :disabled="!c.pot_id || busy" @click="markDone(c, w)">
                <i class="pi pi-check text-xs" /> Done
              </button>
            </div>
          </template>
        </Column>
      </DataTable>
    </div>

    <ChallengeDialog v-model:challenge="editing" />
  </section>
</template>

<script setup>
import { ref, computed } from 'vue'
import DataTable from 'primevue/datatable'
import Column from 'primevue/column'
import { useToast } from 'primevue/usetoast'
import ProgressBar from '@/components/common/ProgressBar.vue'
import ChallengeDialog from '@/components/goals/ChallengeDialog.vue'
import { useBudgetStore } from '@/stores/budget'
import { useTransactionsStore } from '@/stores/transactions'
import { useChallengesStore, weekRef, weekAmount, challengeTotal } from '@/stores/challenges'
import { describeApiError } from '@/utils/apiError'
import { fmt, kes, dayLabel, addDays, daysBetween, todayISO } from '@/utils/format'

const budget = useBudgetStore()
const txs = useTransactionsStore()
const challenges = useChallengesStore()
const toast = useToast()
const editing = ref(null)
const busy = ref(false)

const tint = (v) => `background: color-mix(in srgb, var(--c-${v}) 20%, transparent); color: var(--c-${v})`
const CHIP = {
  done:     { label: 'Done',      style: tint('grow') },
  now:      { label: 'This week', style: 'background: var(--c-raised); color: var(--c-text)' },
  missed:   { label: 'Missed',    style: tint('warn') },
  upcoming: { label: 'Coming',    style: 'background: transparent; color: var(--c-faint)' },
}

const views = computed(() => {
  const today = todayISO()
  const byRef = Object.fromEntries(txs.items.filter((t) => t.ref?.startsWith('wk-')).map((t) => [t.ref, t]))
  return challenges.items.map((c) => {
    const current = Math.floor(daysBetween(c.start_date, today) / 7) + 1 // week number of today (may be < 1 or > weeks)
    let running = 0, saved = 0, expected = 0, doneCount = 0, missed = 0
    const list = Array.from({ length: c.weeks }, (_, i) => {
      const n = i + 1
      const amount = weekAmount(c, n)
      running += amount
      const tx = byRef[weekRef(c.id, n)] || null
      if (tx) { saved += amount; doneCount++ }
      if (n <= current) expected += amount
      const status = tx ? 'done' : n === current ? 'now' : n < current ? 'missed' : 'upcoming'
      if (status === 'missed') missed++
      return { n, date: addDays(c.start_date, 7 * i), amount, running, tx, status }
    })
    const total = challengeTotal(c)
    const shown = Math.min(Math.max(current, 1), c.weeks)
    return {
      ...c, list, total, saved, doneCount, missed, current,
      expected: Math.min(expected, total),
      behind: Math.max(0, Math.min(expected, total) - saved - (list[current - 1] && !list[current - 1].tx ? list[current - 1].amount : 0)),
      thisWeek: current >= 1 && current <= c.weeks ? list[current - 1] : null,
      firstRow: Math.floor((shown - 1) / 13) * 13,
      potName: budget.potById[c.pot_id]?.name || 'no pot',
    }
  })
})

async function markDone(c, w) {
  busy.value = true
  try {
    await txs.create({
      kind: 'move', pot_id: c.pot_id, amount: w.amount, date: todayISO(),
      party: c.name, note: `Week ${w.n}`, ref: weekRef(c.id, w.n), source: 'manual',
    })
    toast.add({ severity: 'success', summary: `Week ${w.n} done`, detail: `${kes(w.amount)} into ${budget.potById[c.pot_id]?.name}`, life: 3000 })
  } catch (e) {
    toast.add({ severity: 'error', summary: 'Not saved', detail: describeApiError(e), life: 5000 })
  } finally {
    busy.value = false
  }
}

async function undo(w) {
  busy.value = true
  try {
    await txs.remove(w.tx.id)
  } catch (e) {
    toast.add({ severity: 'error', summary: 'Not undone', detail: describeApiError(e), life: 5000 })
  } finally {
    busy.value = false
  }
}
</script>

<style scoped>
:deep(.week-current) > td { background: color-mix(in srgb, var(--c-grow) 8%, transparent); }
</style>
