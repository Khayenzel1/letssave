<template>
  <Dialog :visible="visible" modal :header="isEdit ? 'Edit transaction' : 'Add transaction'"
          :style="{ width: 'min(560px, 96vw)' }" :dismissableMask="true"
          @update:visible="emit('update:visible', $event)">
    <form class="flex flex-col gap-4" @submit.prevent="save">
      <!-- Kind -->
      <div class="grid grid-cols-3 gap-1 p-1 rounded-xl bg-[var(--c-field)] border border-[var(--c-border)]" role="radiogroup" aria-label="Type">
        <button v-for="k in KINDS" :key="k.value" type="button" role="radio" :aria-checked="form.kind === k.value"
                class="h-10 rounded-lg text-sm font-semibold cursor-pointer"
                :class="form.kind === k.value ? 'bg-[var(--c-raised)] text-[var(--c-text)]' : 'text-[var(--c-muted)]'"
                @click="form.kind = k.value">{{ k.label }}</button>
      </div>

      <!-- Amount -->
      <label class="block">
        <span class="label">Amount (KES)</span>
        <input id="tx-amount" ref="amountEl" v-model="form.amount" class="field num text-2xl font-semibold"
               inputmode="decimal" autocomplete="off" placeholder="0" required>
      </label>

      <!-- Category -->
      <div v-if="form.kind === 'expense'">
        <span class="label">Category</span>
        <div class="grid grid-cols-2 sm:grid-cols-3 gap-2 max-h-[230px] overflow-y-auto pr-1">
          <button v-for="c in categoryChoices" :key="c.id" type="button"
                  class="flex items-center gap-2 px-3 min-h-[44px] rounded-xl border text-left text-sm cursor-pointer"
                  :class="form.category_id === c.id ? 'border-[var(--c-accent)] bg-[var(--c-raised)]' : 'border-[var(--c-border)] hover:bg-[var(--c-hover)]'"
                  @click="form.category_id = c.id">
            <span class="w-2.5 h-2.5 rounded-full shrink-0" :style="{ background: c.color }" />
            <span class="truncate">{{ c.name }}</span>
          </button>
          <button type="button"
                  class="flex items-center gap-2 px-3 min-h-[44px] rounded-xl border text-left text-sm cursor-pointer"
                  :class="form.category_id === null ? 'border-[var(--c-accent)] bg-[var(--c-raised)]' : 'border-[var(--c-border)] hover:bg-[var(--c-hover)]'"
                  @click="form.category_id = null">
            <span class="w-2.5 h-2.5 rounded-full shrink-0 bg-[var(--c-warn)]" />
            <span class="truncate">Not sure yet</span>
          </button>
        </div>
      </div>

      <!-- Pot -->
      <div v-if="form.kind === 'move'" class="grid grid-cols-2 gap-3">
        <label class="block">
          <span class="label">Pot</span>
          <select id="tx-pot" v-model="form.pot_id" class="field" required>
            <option v-for="p in budget.potsWithBalance" :key="p.id" :value="p.id">{{ p.name }}</option>
          </select>
        </label>
        <label class="block">
          <span class="label">Direction</span>
          <select id="tx-direction" v-model="form.direction" class="field">
            <option value="in">{{ selectedPot?.kind === 'debt' ? 'Pay toward it' : 'Put money in' }}</option>
            <option value="out">{{ selectedPot?.kind === 'debt' ? 'Borrowed more' : 'Take money out' }}</option>
          </select>
        </label>
      </div>

      <div class="grid grid-cols-2 gap-3">
        <label class="block">
          <span class="label">Date</span>
          <input id="tx-date" v-model="form.date" type="date" class="field" required>
        </label>
        <label class="block">
          <span class="label">{{ form.kind === 'income' ? 'From' : 'Paid to' }}</span>
          <input id="tx-party" v-model="form.party" class="field" maxlength="160" placeholder="Optional">
        </label>
      </div>
      <label class="block">
        <span class="label">Note</span>
        <input id="tx-note" v-model="form.note" class="field" maxlength="255" placeholder="Optional">
      </label>

      <p v-if="problem" class="text-sm text-[var(--c-over)]">{{ problem }}</p>

      <div class="flex flex-wrap gap-2 justify-between pt-1">
        <button v-if="isEdit" type="button" class="btn btn-danger" :disabled="saving" @click="remove">
          <i class="pi pi-trash" /> Delete
        </button>
        <span v-else />
        <div class="flex gap-2">
          <button type="button" class="btn btn-ghost" @click="emit('update:visible', false)">Cancel</button>
          <button type="submit" class="btn btn-primary" :disabled="saving">
            <i :class="saving ? 'pi pi-spin pi-spinner' : 'pi pi-check'" /> Save
          </button>
        </div>
      </div>
    </form>
  </Dialog>
</template>

<script setup>
import { ref, reactive, computed, watch, nextTick } from 'vue'
import Dialog from 'primevue/dialog'
import { useToast } from 'primevue/usetoast'
import { useBudgetStore } from '@/stores/budget'
import { useTransactionsStore } from '@/stores/transactions'
import { useUndo } from '@/composables/useUndo'
import { describeApiError } from '@/utils/apiError'
import { kes, pct, todayISO } from '@/utils/format'

const props = defineProps({
  visible: { type: Boolean, default: false },
  tx:      { type: Object, default: null },  // existing transaction to edit
  preset:  { type: Object, default: null },  // starting values for a new one
})
const emit = defineEmits(['update:visible'])

const KINDS = [
  { value: 'expense', label: 'Spent' },
  { value: 'income',  label: 'Received' },
  { value: 'move',    label: 'Savings / debt' },
]

const budget = useBudgetStore()
const txs = useTransactionsStore()
const toast = useToast()
const { offer } = useUndo()

const amountEl = ref(null)
const saving = ref(false)
const problem = ref('')
const form = reactive({})

const isEdit = computed(() => !!props.tx)
const categoryChoices = computed(() => [...budget.variableCategories, ...budget.fixedCategories])
const selectedPot = computed(() => budget.potById[form.pot_id])

watch(() => props.visible, async (open) => {
  if (!open) return
  const t = props.tx || {}
  const p = props.preset || {}
  Object.assign(form, {
    kind: t.kind || p.kind || 'expense',
    amount: t.amount != null ? String(Math.abs(t.amount)) : p.amount != null ? String(p.amount) : '',
    category_id: t.id ? t.category_id : p.category_id ?? budget.variableCategories[0]?.id ?? null,
    pot_id: t.pot_id || p.pot_id || budget.pots[0]?.id || null,
    direction: t.kind === 'move' && t.amount < 0 ? 'out' : p.direction || 'in',
    date: t.date || p.date || todayISO(),
    party: t.party || p.party || '',
    note: t.note || p.note || '',
    source: p.source || 'manual',
  })
  problem.value = ''
  await nextTick()
  amountEl.value?.focus()
})

async function save() {
  const amount = parseFloat(String(form.amount).replace(/,/g, ''))
  if (!amount || amount <= 0) {
    problem.value = 'Enter an amount above zero.'
    return
  }
  const payload = {
    kind: form.kind,
    amount: form.kind === 'move' && form.direction === 'out' ? -amount : amount,
    date: form.date,
    category_id: form.kind === 'expense' ? form.category_id : null,
    pot_id: form.kind === 'move' ? form.pot_id : null,
    party: form.party.trim(),
    note: form.note.trim(),
  }
  saving.value = true
  problem.value = ''
  try {
    if (isEdit.value) {
      await txs.update(props.tx.id, payload)
    } else {
      await txs.create({ ...payload, source: form.source })
    }
    emit('update:visible', false)
    if (form.kind === 'expense') warnIfClose(payload.category_id, payload.date.slice(0, 7))
  } catch (e) {
    problem.value = describeApiError(e)
  } finally {
    saving.value = false
  }
}

/** A nudge right after logging spending that takes a category near or over its limit. */
function warnIfClose(categoryId, month) {
  const c = budget.categoryById[categoryId]
  if (!c || c.group !== 'variable' || !c.monthly_limit) return
  const spent = txs.inMonth(month).filter((t) => t.kind === 'expense' && t.category_id === c.id)
    .reduce((s, t) => s + t.amount, 0)
  if (spent > c.monthly_limit) {
    toast.add({ severity: 'error', summary: `${c.name} is over its limit`, detail: `${kes(spent)} of ${kes(c.monthly_limit)} this month.`, life: 6000 })
  } else if (spent >= (c.monthly_limit * (budget.settings?.alert_pct ?? 80)) / 100) {
    toast.add({ severity: 'warn', summary: `${c.name} at ${pct(spent, c.monthly_limit)}%`, detail: `${kes(c.monthly_limit - spent)} left this month.`, life: 5000 })
  }
}

async function remove() {
  saving.value = true
  try {
    const deleted = await txs.remove(props.tx.id)
    emit('update:visible', false)
    offer('Transaction deleted', () => txs.restore(deleted))
  } catch (e) {
    problem.value = describeApiError(e)
  } finally {
    saving.value = false
  }
}
</script>
