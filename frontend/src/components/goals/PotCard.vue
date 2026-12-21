<template>
  <div class="rounded-2xl bg-[var(--c-raised)] p-4 flex flex-col gap-2">
    <div class="flex items-center justify-between gap-2">
      <span class="text-sm text-[var(--c-muted)] truncate">{{ pot.name }}</span>
      <i v-if="pot.is_goals_fund" class="pi pi-flag text-xs text-[var(--c-grow)]" v-tooltip.top="'Pays for your goals'" aria-label="Pays for your goals" />
    </div>
    <p class="num text-2xl font-bold" :class="{ 'text-[var(--c-over)]': pot.balance < 0 }">
      {{ pot.kind === 'debt' ? fmt(Math.max(0, pot.target - pot.balance)) : fmt(pot.balance) }}
    </p>
    <ProgressBar v-if="pot.target > 0 && pot.kind !== 'debt'" :value="pot.balance / pot.target" :tone="done ? 'grow' : pot.kind === 'debt' ? 'warn' : 'grow'" />
    <p class="text-[13px] text-[var(--c-faint)]">{{ caption }}</p>
    <slot />
  </div>
</template>

<script setup>
import { computed } from 'vue'
import ProgressBar from '@/components/common/ProgressBar.vue'
import { fmt, pct } from '@/utils/format'

const props = defineProps({ pot: { type: Object, required: true } })

const done = computed(() => props.pot.target > 0 && props.pot.balance >= props.pot.target)
const caption = computed(() => {
  const p = props.pot
  // Debt: balance is payments minus new borrowing, so what's owed is target - balance
  if (p.kind === 'debt') return p.target - p.balance <= 0 ? 'Nothing owed' : 'still owed'
  if (p.kind === 'bill') return done.value ? 'Fully paid' : `${fmt(p.balance)} paid of ${fmt(p.target)}`
  if (!p.target) return 'saved'
  return done.value ? 'Target reached' : `${pct(p.balance, p.target)}% of ${fmt(p.target)}`
})
</script>
