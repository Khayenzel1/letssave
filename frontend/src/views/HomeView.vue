<template>
  <div class="flex flex-col gap-6">
    <!-- Left to spend -->
    <section class="card !p-6 md:!p-8 bg-[linear-gradient(160deg,#173326,#13201a_60%)]">
      <p class="text-[var(--c-muted)]">Left to spend until payday, {{ dayLabel(stats.nextPayday) }}</p>
      <p class="num font-bold leading-[1.05] mt-1 text-[44px] md:text-[56px]"
         :class="stats.left < 0 ? 'text-[var(--c-over)]' : 'text-[var(--c-text)]'">
        {{ stats.left < 0 ? '−' : '' }}{{ kes(Math.abs(stats.left)) }}
      </p>
      <div class="mt-5">
        <ProgressBar :value="stats.spentShare" :tone="paceTone" :height="12" :marker="stats.share" />
        <div class="flex flex-wrap justify-between gap-2 mt-2 text-sm text-[var(--c-muted)]">
          <span><span class="num text-[var(--c-text)]">{{ fmt(stats.variable) }}</span> of {{ fmt(stats.budget) }} spent</span>
          <span>Day {{ stats.day }} of {{ stats.days }} · {{ paceText }}</span>
        </div>
      </div>
    </section>

    <!-- Top alerts -->
    <section v-if="alerts.length" class="flex flex-col gap-2">
      <RouterLink v-for="(a, i) in alerts.slice(0, 2)" :key="i" :to="a.to"
                  class="flex gap-3 items-start p-4 rounded-2xl border no-underline text-[var(--c-text)]"
                  :style="{ borderColor: `color-mix(in srgb, ${COLORS[a.level]} 45%, transparent)`, background: `color-mix(in srgb, ${COLORS[a.level]} 9%, var(--c-panel))` }">
        <i class="pi pi-exclamation-circle mt-1" :style="{ color: COLORS[a.level] }" />
        <span><span class="font-semibold block">{{ a.title }}</span><span class="text-sm text-[var(--c-muted)]">{{ a.detail }}</span></span>
      </RouterLink>
    </section>

    <!-- Quick actions -->
    <section class="grid grid-cols-2 md:grid-cols-4 gap-3">
      <button class="btn btn-ghost !justify-start !min-h-[56px]" @click="openTransaction()"><i class="pi pi-minus-circle text-[var(--c-warn)]" /> Log spending</button>
      <RouterLink to="/import" class="btn btn-ghost !justify-start !min-h-[56px] no-underline"><i class="pi pi-download text-[var(--c-accent)]" /> Import M-Pesa</RouterLink>
      <button class="btn btn-ghost !justify-start !min-h-[56px]" @click="chamaPayout"><i class="pi pi-users text-[var(--c-grow)]" /> Chama payout</button>
      <RouterLink to="/plan" class="btn btn-ghost !justify-start !min-h-[56px] no-underline"><i class="pi pi-check-square text-[var(--c-grow)]" /> Payday checklist</RouterLink>
    </section>

    <!-- Pots -->
    <section>
      <div class="flex items-center justify-between mb-3">
        <h2 class="text-xl font-bold">Savings & payments</h2>
        <RouterLink to="/goals" class="text-sm text-[var(--c-accent)]">Goals</RouterLink>
      </div>
      <div class="grid grid-cols-2 lg:grid-cols-4 gap-3">
        <PotCard v-for="p in pots" :key="p.id" :pot="p" />
      </div>
    </section>

    <div class="grid lg:grid-cols-2 gap-6">
      <!-- Closest to the limit -->
      <section class="card">
        <div class="flex items-center justify-between mb-3">
          <h2 class="text-lg font-bold">Closest to the limit</h2>
          <RouterLink to="/budget" class="text-sm text-[var(--c-accent)]">All categories</RouterLink>
        </div>
        <ul class="flex flex-col gap-4">
          <li v-for="row in closest" :key="row.c.id">
            <div class="flex justify-between text-sm mb-1.5 gap-2">
              <span class="truncate">{{ row.c.name }}</span>
              <span class="num whitespace-nowrap text-[var(--c-muted)]">{{ fmt(row.spent) }} / {{ fmt(row.c.monthly_limit) }}</span>
            </div>
            <ProgressBar :value="row.spent / row.c.monthly_limit" :tone="limitTone(row.spent, row.c.monthly_limit, budget.settings.alert_pct)" />
          </li>
        </ul>
      </section>

      <!-- Recent -->
      <section class="card !px-3">
        <div class="flex items-center justify-between mb-2 px-3">
          <h2 class="text-lg font-bold">Recent</h2>
          <RouterLink to="/budget" class="text-sm text-[var(--c-accent)]">All transactions</RouterLink>
        </div>
        <p v-if="!recent.length" class="text-sm text-[var(--c-muted)] px-3 py-6">
          Nothing logged yet. Tap <strong>Log spending</strong> or import your M-Pesa messages.
        </p>
        <TransactionRow v-for="t in recent" :key="t.id" :tx="t" @open="openTransaction($event)" />
      </section>
    </div>
  </div>
</template>

<script setup>
import { computed, inject } from 'vue'
import { RouterLink } from 'vue-router'
import { useBudgetStore } from '@/stores/budget'
import { useTransactionsStore } from '@/stores/transactions'
import { usePayPeriodStats, limitTone } from '@/composables/useMonthStats'
import { useAlerts } from '@/composables/useAlerts'
import ProgressBar from '@/components/common/ProgressBar.vue'
import PotCard from '@/components/goals/PotCard.vue'
import TransactionRow from '@/components/transactions/TransactionRow.vue'
import { fmt, kes, dayLabel } from '@/utils/format'

const COLORS = { over: 'var(--c-over)', warn: 'var(--c-warn)', info: 'var(--c-accent)' }

const openTransaction = inject('openTransaction')
const budget = useBudgetStore()
const txs = useTransactionsStore()
const alerts = useAlerts()
const stats = usePayPeriodStats()
// Cleared debts live in the Achieved tab on Goals
const pots = computed(() => budget.potsWithBalance.filter((p) => !(p.kind === 'debt' && p.balance > 0 && p.balance >= p.target)))

const paceTone = computed(() => {
  const s = stats.value
  if (s.spentShare > 1) return 'over'
  if (s.spentShare > s.share + 0.1) return 'warn'
  return 'grow'
})
const paceText = computed(() => {
  const s = stats.value
  const diff = Math.round((s.spentShare - s.share) * 100)
  if (!s.budget) return ''
  if (diff > 10) return `${diff}% ahead of pace`
  if (diff < -10) return `${-diff}% under pace`
  return 'on pace'
})

const closest = computed(() =>
  budget.variableCategories
    .filter((c) => c.monthly_limit > 0)
    .map((c) => ({ c, spent: stats.value.byCategory[c.id] || 0 }))
    .sort((a, b) => b.spent / b.c.monthly_limit - a.spent / a.c.monthly_limit)
    .slice(0, 4))

const recent = computed(() => txs.sorted.slice(0, 6))

function chamaPayout() {
  const s = budget.settings
  const emergency = budget.pots.find((p) => /emergency/i.test(p.name)) || budget.pots[0]
  openTransaction(null, {
    kind: 'move',
    pot_id: emergency?.id,
    amount: s.chama_contribution * s.chama_members || '',
    party: 'Chama payout',
    source: 'chama',
  })
}
</script>
