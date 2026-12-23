<template>
  <Dialog :visible="!!goal" modal :header="title" :style="{ width: 'min(440px, 96vw)' }" :dismissableMask="true"
          @update:visible="(v) => !v && emit('update:goal', null)">
    <form class="flex flex-col gap-4" @submit.prevent="save">
      <template v-if="mode === 'buy'">
        <p class="text-sm text-[var(--c-muted)]">It moves to the Achieved tab. You can undo this later.</p>
        <div class="grid grid-cols-2 gap-3">
          <label class="block">
            <span class="label">Price paid (KES)</span>
            <input id="goal-price" v-model="form.price" class="field num" inputmode="numeric" required>
          </label>
          <label class="block">
            <span class="label">Date</span>
            <input id="goal-date" v-model="form.date" type="date" class="field" required>
          </label>
        </div>
        <label class="flex items-start gap-2 text-sm cursor-pointer">
          <input id="goal-from-fund" v-model="form.from_fund" type="checkbox" class="w-4 h-4 mt-0.5 accent-[var(--c-grow)]">
          <span>Take the price out of the goals fund
            <span class="block text-[13px] text-[var(--c-faint)]">Untick if you paid with other money and logged it as spending.</span>
          </span>
        </label>
        <p v-if="form.from_fund && short > 0" class="text-sm text-[var(--c-warn)]">
          The goals fund is {{ kes(short) }} short. Buying now takes it below zero.
        </p>
      </template>
      <template v-else>
        <label class="block">
          <span class="label">What are you saving for?</span>
          <input id="goal-name" v-model="form.name" class="field" maxlength="80" required>
        </label>
        <div class="grid grid-cols-2 gap-3">
          <label class="block">
            <span class="label">Cost (KES)</span>
            <input id="goal-cost" v-model="form.cost" class="field num" inputmode="numeric" required>
          </label>
          <label class="block">
            <span class="label">Buy in</span>
            <input id="goal-month" v-model="form.target_month" type="month" class="field">
          </label>
        </div>
      </template>
      <p v-if="problem" class="text-sm text-[var(--c-over)]">{{ problem }}</p>
      <div class="flex justify-between gap-2">
        <button v-if="mode === 'edit'" type="button" class="btn btn-danger" @click="remove"><i class="pi pi-trash" /> Delete</button>
        <span v-else />
        <button type="submit" class="btn btn-primary" :disabled="saving">
          <i :class="mode === 'buy' ? 'pi pi-shopping-bag' : 'pi pi-check'" /> {{ mode === 'buy' ? 'Mark bought' : 'Save' }}
        </button>
      </div>
    </form>
  </Dialog>
</template>

<script setup>
import { ref, reactive, computed, watch } from 'vue'
import Dialog from 'primevue/dialog'
import { useConfirm } from 'primevue/useconfirm'
import { useBudgetStore } from '@/stores/budget'
import { useGoalsStore } from '@/stores/goals'
import { useTransactionsStore } from '@/stores/transactions'
import { describeApiError } from '@/utils/apiError'
import { kes, todayISO } from '@/utils/format'

// goal: null (closed) | { mode: 'new' } | { mode: 'edit' | 'buy', ...goal }
const props = defineProps({ goal: { type: Object, default: null } })
const emit = defineEmits(['update:goal'])
const budget = useBudgetStore()
const goals = useGoalsStore()
const txs = useTransactionsStore()
const confirm = useConfirm()
const form = reactive({})
const saving = ref(false)
const problem = ref('')

const mode = computed(() => props.goal?.mode)
const title = computed(() => ({ new: 'New goal', edit: 'Edit goal', buy: `Bought: ${props.goal?.name}` }[mode.value]))
const short = computed(() => {
  const fund = budget.goalsFund
  const balance = fund ? txs.potBalances[fund.id] || 0 : 0
  return (parseFloat(form.price) || 0) - balance
})

watch(() => props.goal, (g) => {
  if (!g) return
  Object.assign(form, {
    name: g.name || '', cost: g.cost != null ? String(g.cost) : '', target_month: g.target_month || '',
    price: g.cost != null ? String(g.cost) : '', date: todayISO(),
  })
  form.from_fund = short.value <= 0 // the fund can't have paid for it if it doesn't hold enough
  problem.value = ''
})

async function save() {
  saving.value = true
  problem.value = ''
  try {
    if (mode.value === 'buy') {
      await goals.buy(props.goal.id, { price: String(form.price).replace(/,/g, ''), date: form.date, from_fund: form.from_fund })
    } else {
      const data = { name: form.name, cost: String(form.cost).replace(/,/g, ''), target_month: form.target_month || null }
      if (mode.value === 'edit') await goals.save(props.goal.id, data)
      else await goals.add(data)
    }
    emit('update:goal', null)
  } catch (e) {
    problem.value = describeApiError(e)
  } finally {
    saving.value = false
  }
}

function remove() {
  confirm.require({
    header: `Delete ${props.goal.name}?`,
    message: props.goal.bought_on ? 'The money it took from the goals fund goes back in.' : 'This can\'t be undone.',
    acceptLabel: 'Delete', rejectLabel: 'Cancel',
    acceptProps: { severity: 'danger' },
    accept: async () => {
      await goals.remove(props.goal.id)
      emit('update:goal', null)
    },
  })
}
</script>
