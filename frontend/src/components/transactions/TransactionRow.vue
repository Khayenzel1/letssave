<template>
  <button class="w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-left hover:bg-[var(--c-hover)] cursor-pointer"
          @click="emit('open', tx)">
    <span class="w-10 h-10 shrink-0 rounded-full flex items-center justify-center text-[13px] font-bold text-[#08100d]"
          :style="{ background: badge.color }">
      <i v-if="badge.icon" :class="[badge.icon, 'text-sm']" />
      <template v-else>{{ badge.text }}</template>
    </span>
    <span class="flex-1 min-w-0">
      <span class="block font-medium truncate">{{ title }}</span>
      <span class="block text-[13px] text-[var(--c-faint)] truncate">{{ subtitle }}</span>
    </span>
    <span class="num font-semibold whitespace-nowrap" :class="amountClass">{{ amountText }}</span>
  </button>
</template>

<script setup>
import { computed } from 'vue'
import { useBudgetStore } from '@/stores/budget'
import { dayLabel, fmt, initials } from '@/utils/format'

const props = defineProps({ tx: { type: Object, required: true } })
const emit = defineEmits(['open'])
const budget = useBudgetStore()

const category = computed(() => budget.categoryById[props.tx.category_id])
const pot = computed(() => budget.potById[props.tx.pot_id])

const badge = computed(() => {
  const t = props.tx
  if (t.kind === 'income') return { color: 'var(--c-grow)', icon: 'pi pi-arrow-down-left' }
  if (t.kind === 'move') return { color: 'var(--c-accent)', icon: t.amount < 0 ? 'pi pi-arrow-up-right' : 'pi pi-wallet' }
  if (!category.value) return { color: 'var(--c-warn)', icon: 'pi pi-question' }
  return { color: category.value.color, text: initials(category.value.name) }
})

const title = computed(() => props.tx.party || props.tx.note || category.value?.name || 'Transaction')

const subtitle = computed(() => {
  const t = props.tx
  const what = t.kind === 'income' ? 'Income'
    : t.kind === 'move' && pot.value?.kind === 'debt' ? `${t.amount < 0 ? 'Borrowed' : 'Paid'} · ${pot.value.name}`
    : t.kind === 'move' ? `${t.amount < 0 ? 'Out of' : 'Into'} ${pot.value?.name || 'savings'}`
    : category.value?.name || 'Needs a category'
  const from = { sms: 'M-Pesa SMS', statement: 'M-Pesa statement', csv: 'CSV', plan: 'Payday plan', goal: 'Goal', chama: 'Chama' }[t.source]
  return [what, dayLabel(t.date), from].filter(Boolean).join(' · ')
})

const amountText = computed(() => {
  const t = props.tx
  if (t.kind === 'expense') return `−${fmt(t.amount)}`
  if (t.kind === 'income') return `+${fmt(t.amount)}`
  return `${t.amount < 0 ? '−' : '+'}${fmt(Math.abs(t.amount))}`
})
const amountClass = computed(() =>
  props.tx.kind === 'income' ? 'text-[var(--c-grow)]' : props.tx.kind === 'move' ? 'text-[var(--c-accent)]' : '')
</script>
