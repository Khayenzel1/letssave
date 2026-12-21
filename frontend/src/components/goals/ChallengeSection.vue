<template>
  <section>
    <div class="flex flex-wrap items-end justify-between gap-3 mb-3">
      <div>
        <h2 class="text-xl font-bold">Savings challenge</h2>
        <p class="text-sm text-[var(--c-muted)]">Each week, record what you really saved: more or less than the aim is fine.</p>
      </div>
      <button v-if="!challenges.items.length" class="btn btn-ghost" @click="editing = {}"><i class="pi pi-plus" /> Start a challenge</button>
    </div>

    <p v-if="!challenges.items.length" class="card text-[var(--c-muted)]">
      No challenge yet. Pick a weekly aim (say KES 2,000) or the classic ladder (100, 200, 300…), then log what you put away each week.
    </p>

    <div v-for="c in views" :key="c.id" class="flex flex-col gap-3 mb-6">
      <!-- Summary -->
      <div class="card flex flex-col gap-3">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <div class="min-w-0">
            <p class="font-semibold text-lg truncate">{{ c.name }}</p>
            <p class="text-sm text-[var(--c-muted)]">
              {{ c.flat ? `Aim ${kes(c.step)} a week` : `Aim grows by ${kes(c.step)} a week` }} · into {{ c.potName }} · started {{ dayLabel(c.start_date) }} {{ c.start_date.slice(0, 4) }}
            </p>
          </div>
          <button class="btn btn-ghost !min-h-[36px] !px-3" :aria-label="`Edit ${c.name}`" @click="editing = c"><i class="pi pi-pencil" /></button>
        </div>
        <div>
          <p class="num text-2xl font-bold">{{ fmt(c.saved) }} <span class="text-base text-[var(--c-faint)] font-medium">saved of {{ fmt(c.total) }} aimed</span></p>
          <ProgressBar class="mt-2" :value="c.saved / c.total" :tone="c.gap > 0 ? 'warn' : 'grow'" :marker="c.aimedSoFar / c.total || null" />
          <p class="text-sm mt-1.5" :class="c.gap > 0 ? 'text-[var(--c-warn)]' : 'text-[var(--c-grow)]'">
            {{ c.doneCount }} of {{ c.weeks }} weeks saved ·
            <template v-if="c.current < 1">starts {{ dayLabel(c.start_date) }}</template>
            <template v-else-if="c.gap > 0">{{ kes(c.gap) }} behind your aims so far</template>
            <template v-else-if="c.gap < 0">{{ kes(-c.gap) }} ahead of your aims</template>
            <template v-else>right on your aims</template>
          </p>
        </div>
        <div v-if="c.thisWeek" class="flex flex-wrap items-center justify-between gap-3 rounded-xl bg-[var(--c-raised)] px-4 py-3">
          <p>
            <span class="text-sm text-[var(--c-muted)]">This week · week {{ c.thisWeek.n }} · aim {{ kes(c.thisWeek.aim) }}</span>
            <span class="block num text-xl font-bold">
              <template v-if="c.thisWeek.tx">{{ kes(c.thisWeek.saved) }} saved</template>
              <template v-else>Nothing logged yet</template>
            </span>
          </p>
          <button class="btn" :class="c.thisWeek.tx ? 'btn-ghost' : 'btn-primary'" :disabled="!c.pot_id" @click="open(c, c.thisWeek)">
            <i :class="c.thisWeek.tx ? 'pi pi-pencil' : 'pi pi-plus'" /> {{ c.thisWeek.tx ? 'Change' : 'Log what I saved' }}
          </button>
        </div>
        <p v-if="!c.pot_id" class="text-sm text-[var(--c-warn)]">Its pot was deleted. Edit the challenge and choose a pot to save into.</p>
      </div>

      <!-- Weeks -->
      <DataTable :value="c.list" dataKey="n" paginator :rows="13" :first="c.firstRow" :rowsPerPageOptions="[13, 26, 52]"
                 paginatorTemplate="FirstPageLink PrevPageLink PageLinks NextPageLink LastPageLink RowsPerPageDropdown"
                 :pageLinkSize="4" scrollable class="goals-table rounded-2xl overflow-hidden"
                 :rowClass="(w) => (w.n === c.current ? 'week-current' : '')">
        <Column header="Week" style="min-width: 60px">
          <template #body="{ data: w }"><span class="num font-semibold">{{ w.n }}</span></template>
        </Column>
        <Column header="Week of" style="min-width: 100px">
          <template #body="{ data: w }"><span class="num whitespace-nowrap">{{ dayLabel(w.date) }} {{ w.date.slice(0, 4) }}</span></template>
        </Column>
        <Column header="Aim" style="min-width: 70px">
          <template #body="{ data: w }"><span class="num text-[var(--c-muted)]">{{ fmt(w.aim) }}</span></template>
        </Column>
        <Column header="Saved" style="min-width: 80px">
          <template #body="{ data: w }">
            <span v-if="w.tx" class="num font-semibold" :class="w.saved >= w.aim ? 'text-[var(--c-grow)]' : 'text-[var(--c-warn)]'">{{ fmt(w.saved) }}</span>
            <span v-else class="text-[var(--c-faint)]">—</span>
          </template>
        </Column>
        <Column header="Total saved" style="min-width: 90px">
          <template #body="{ data: w }"><span class="num text-[var(--c-muted)]">{{ w.tx || w.n < c.current ? fmt(w.running) : '' }}</span></template>
        </Column>
        <Column header="" style="min-width: 150px">
          <template #body="{ data: w }">
            <div class="flex items-center justify-end gap-2">
              <span class="text-xs px-2 py-0.5 rounded-full font-semibold whitespace-nowrap" :style="CHIP[w.status].style">{{ CHIP[w.status].label }}</span>
              <button class="btn btn-ghost !min-h-[34px] !px-2 !text-[13px] whitespace-nowrap" :disabled="!c.pot_id"
                      :aria-label="w.tx ? `Change week ${w.n}` : `Log week ${w.n}`" @click="open(c, w)">
                <i :class="w.tx ? 'pi pi-pencil text-xs' : 'pi pi-plus text-xs'" /><template v-if="!w.tx"> Log</template>
              </button>
            </div>
          </template>
        </Column>
      </DataTable>
    </div>

    <!-- Log a week -->
    <Dialog :visible="!!logging" modal :header="logging ? `Week ${logging.w.n} · ${dayLabel(logging.w.date)}` : ''" :style="{ width: 'min(400px, 96vw)' }"
            :dismissableMask="true" @update:visible="(v) => !v && (logging = null)">
      <form v-if="logging" class="flex flex-col gap-4" @submit.prevent="saveWeek">
        <label class="block">
          <span class="label">How much did you save? (KES)</span>
          <input id="ch-week-amount" v-model="logging.amount" class="field num" inputmode="numeric" required autofocus>
        </label>
        <p class="text-sm text-[var(--c-muted)] num">The aim was {{ kes(logging.w.aim) }}. It goes into {{ logging.potName }}.</p>
        <div class="flex justify-between gap-2">
          <button v-if="logging.w.tx" type="button" class="btn btn-danger" :disabled="busy" @click="clearWeek"><i class="pi pi-trash" /> Clear</button>
          <span v-else />
          <button type="submit" class="btn btn-primary" :disabled="busy"><i class="pi pi-check" /> Save</button>
        </div>
      </form>
    </Dialog>

    <ChallengeDialog v-model:challenge="editing" />
  </section>
</template>

<script setup>
import { ref, computed } from 'vue'
import DataTable from 'primevue/datatable'
import Column from 'primevue/column'
import Dialog from 'primevue/dialog'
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
const logging = ref(null) // { c, w, amount, potName }
const busy = ref(false)

const tint = (v) => `background: color-mix(in srgb, var(--c-${v}) 20%, transparent); color: var(--c-${v})`
const CHIP = {
  done:     { label: 'Saved',     style: tint('grow') },
  part:     { label: 'Some',      style: tint('warn') },
  now:      { label: 'This week', style: 'background: var(--c-raised); color: var(--c-text)' },
  missed:   { label: 'Skipped',   style: 'background: var(--c-raised); color: var(--c-muted)' },
  upcoming: { label: 'Coming',    style: 'background: transparent; color: var(--c-faint)' },
}

const views = computed(() => {
  const today = todayISO()
  const byRef = Object.fromEntries(txs.items.filter((t) => t.ref?.startsWith('wk-')).map((t) => [t.ref, t]))
  return challenges.items.map((c) => {
    const current = Math.floor(daysBetween(c.start_date, today) / 7) + 1 // today's week number (may be < 1 or > weeks)
    let running = 0, saved = 0, aimedSoFar = 0, doneCount = 0
    const list = Array.from({ length: c.weeks }, (_, i) => {
      const n = i + 1
      const aim = weekAmount(c, n)
      const tx = byRef[weekRef(c.id, n)] || null
      const got = tx ? tx.amount : 0
      running += got
      saved += got
      if (tx) doneCount++
      // Aims count once their week is over, or as soon as the week is logged
      if (n < current || tx) aimedSoFar += aim
      const status = tx ? (got >= aim ? 'done' : 'part') : n === current ? 'now' : n < current ? 'missed' : 'upcoming'
      return { n, date: addDays(c.start_date, 7 * i), aim, saved: got, running, tx, status }
    })
    const total = challengeTotal(c)
    const shown = Math.min(Math.max(current, 1), c.weeks)
    return {
      ...c, list, total, saved, doneCount, current, aimedSoFar,
      gap: Math.round(aimedSoFar - saved),
      thisWeek: current >= 1 && current <= c.weeks ? list[current - 1] : null,
      firstRow: Math.floor((shown - 1) / 13) * 13,
      potName: budget.potById[c.pot_id]?.name || 'no pot',
    }
  })
})

function open(c, w) {
  logging.value = { c, w, amount: String(w.tx ? w.saved : w.aim), potName: budget.potById[c.pot_id]?.name }
}

async function saveWeek() {
  const { c, w } = logging.value
  const amount = parseFloat(String(logging.value.amount).replace(/,/g, ''))
  if (!(amount > 0)) return
  busy.value = true
  try {
    if (w.tx) await txs.update(w.tx.id, { amount })
    else {
      await txs.create({
        kind: 'move', pot_id: c.pot_id, amount, date: today(w), party: c.name,
        note: `Week ${w.n}`, ref: weekRef(c.id, w.n), source: 'manual',
      })
    }
    toast.add({ severity: 'success', summary: `Week ${w.n}: ${kes(amount)} saved`, life: 3000 })
    logging.value = null
  } catch (e) {
    toast.add({ severity: 'error', summary: 'Not saved', detail: describeApiError(e), life: 5000 })
  } finally {
    busy.value = false
  }
}

async function clearWeek() {
  busy.value = true
  try {
    await txs.remove(logging.value.w.tx.id)
    logging.value = null
  } catch (e) {
    toast.add({ severity: 'error', summary: 'Not cleared', detail: describeApiError(e), life: 5000 })
  } finally {
    busy.value = false
  }
}

/** Date for a logged week: today if it's the current week or earlier, else the week's own Monday. */
function today(w) {
  const t = todayISO()
  return w.date > t ? w.date : t
}
</script>

<style scoped>
:deep(.week-current) > td { background: color-mix(in srgb, var(--c-grow) 8%, transparent); }
</style>
