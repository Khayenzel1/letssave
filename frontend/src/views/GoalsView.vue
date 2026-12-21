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
        <PotCard v-for="p in budget.potsWithBalance" :key="p.id" :pot="p">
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

    <!-- Goals timeline -->
    <section>
      <h2 class="text-xl font-bold mb-1">What you're saving for</h2>
      <p class="text-sm text-[var(--c-muted)] mb-4">The goals fund pays for these in date order: the earliest goal gets money first.</p>
      <p v-if="!progress.length" class="card text-[var(--c-muted)]">No goals yet. Add the first thing you're saving for.</p>
      <ol class="flex flex-col gap-3">
        <li v-for="g in progress" :key="g.id" class="card flex flex-col sm:flex-row sm:items-center gap-4"
            :class="{ 'opacity-70': g.status === 'bought' }">
          <div class="sm:w-20 shrink-0">
            <p class="num font-bold text-lg leading-none">{{ g.target_month ? monthShort(g.target_month) : '—' }}</p>
            <p class="text-xs text-[var(--c-faint)]">{{ g.target_month?.slice(0, 4) }}</p>
          </div>
          <div class="flex-1 min-w-0">
            <div class="flex flex-wrap items-center gap-2 mb-2">
              <span class="font-semibold text-lg">{{ g.name }}</span>
              <span class="text-xs px-2 py-0.5 rounded-full font-semibold" :style="{ background: CHIP[g.status].bg, color: CHIP[g.status].fg }">
                {{ CHIP[g.status].label }}
              </span>
            </div>
            <ProgressBar :value="g.progress" :tone="g.status === 'late' ? 'warn' : 'grow'" />
            <p class="text-sm text-[var(--c-muted)] mt-1.5 num">
              <template v-if="g.status === 'bought'">Bought {{ dayLabel(g.bought_on) }} for {{ kes(g.price_paid) }}</template>
              <template v-else>{{ fmt(g.share) }} of {{ fmt(g.cost) }}</template>
            </p>
          </div>
          <div class="flex gap-2 shrink-0">
            <button v-if="g.status === 'bought'" class="btn btn-ghost" @click="undoBuy(g)"><i class="pi pi-replay" /> Undo</button>
            <button v-else class="btn" :class="g.status === 'ready' ? 'btn-primary' : 'btn-ghost'" @click="editing = { ...g, mode: 'buy' }">
              <i class="pi pi-shopping-bag" /> Bought it
            </button>
            <button class="btn btn-ghost !px-3" :aria-label="`Edit ${g.name}`" @click="editing = { ...g, mode: 'edit' }"><i class="pi pi-pencil" /></button>
          </div>
        </li>
      </ol>
    </section>

    <GoalDialog v-model:goal="editing" />
  </div>
</template>

<script setup>
import { ref, computed, inject } from 'vue'
import { useBudgetStore } from '@/stores/budget'
import { useGoalsStore } from '@/stores/goals'
import { useGoalProgress } from '@/composables/useGoalProgress'
import PotCard from '@/components/goals/PotCard.vue'
import GoalDialog from '@/components/goals/GoalDialog.vue'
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
