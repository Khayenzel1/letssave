<template>
  <div class="rounded-2xl bg-[var(--c-raised)] p-4 flex flex-col gap-2">
    <div class="flex items-center justify-between gap-2">
      <span class="font-semibold truncate">{{ debt.name }}</span>
      <button class="w-8 h-8 rounded-lg hover:bg-[var(--c-hover)] cursor-pointer shrink-0" :aria-label="`Edit ${debt.name}`" @click="emit('edit')">
        <i class="pi pi-pencil text-sm" />
      </button>
    </div>
    <p class="num text-2xl font-bold" :class="owed > 0 ? 'text-[var(--c-warn)]' : 'text-[var(--c-grow)]'">{{ fmt(owed) }}</p>
    <p class="text-[13px] text-[var(--c-faint)]">{{ owed > 0 ? 'still owed' : 'nothing owed' }}</p>
    <ProgressBar v-if="total > 0" :value="paid / total" :tone="owed > 0 ? 'warn' : 'grow'" />
    <p class="text-sm text-[var(--c-muted)] num">
      Paid {{ fmt(paid) }}<template v-if="borrowed"> · borrowed {{ fmt(borrowed) }}</template><template v-if="debt.target"> · started at {{ fmt(debt.target) }}</template>
    </p>
    <div class="flex gap-2 mt-1">
      <button class="btn btn-ghost flex-1 !min-h-[40px] !px-2 !text-[13px] whitespace-nowrap" @click="emit('log', 'in')">
        <i class="pi pi-check text-xs" /> Pay
      </button>
      <button class="btn btn-ghost flex-1 !min-h-[40px] !px-2 !text-[13px] whitespace-nowrap" @click="emit('log', 'out')">
        <i class="pi pi-plus text-xs" /> Borrowed
      </button>
    </div>
    <button v-if="history.length" class="text-sm text-[var(--c-muted)] hover:text-[var(--c-text)] cursor-pointer text-left mt-1" @click="open = !open">
      <i class="pi text-xs" :class="open ? 'pi-chevron-up' : 'pi-chevron-down'" /> {{ open ? 'Hide' : 'Show' }} history ({{ history.length }})
    </button>
    <ul v-if="open" class="flex flex-col text-sm max-h-64 overflow-y-auto">
      <li v-for="t in history" :key="t.id" class="flex justify-between gap-2 py-1.5 border-t border-[var(--c-border-soft)]">
        <span class="text-[var(--c-muted)]">{{ dayLabel(t.date) }} · {{ t.amount > 0 ? 'paid' : 'borrowed' }}</span>
        <span class="num" :class="t.amount > 0 ? 'text-[var(--c-grow)]' : 'text-[var(--c-warn)]'">{{ t.amount > 0 ? '−' : '+' }}{{ fmt(Math.abs(t.amount)) }}</span>
      </li>
    </ul>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import ProgressBar from '@/components/common/ProgressBar.vue'
import { useTransactionsStore } from '@/stores/transactions'
import { fmt, dayLabel } from '@/utils/format'

/**
 * A debt is a pot of kind "debt": target is what was owed when you started tracking it,
 * money moved in is a payment, money moved out is new borrowing (Fuliza, mostly).
 */
const props = defineProps({ debt: { type: Object, required: true } })
const emit = defineEmits(['log', 'edit'])
const txs = useTransactionsStore()
const open = ref(false)

const history = computed(() => txs.sorted.filter((t) => t.kind === 'move' && t.pot_id === props.debt.id))
const paid = computed(() => history.value.reduce((s, t) => s + (t.amount > 0 ? t.amount : 0), 0))
const borrowed = computed(() => history.value.reduce((s, t) => s + (t.amount < 0 ? -t.amount : 0), 0))
const total = computed(() => (props.debt.target || 0) + borrowed.value)
const owed = computed(() => Math.max(0, Math.round((total.value - paid.value) * 100) / 100))
</script>
