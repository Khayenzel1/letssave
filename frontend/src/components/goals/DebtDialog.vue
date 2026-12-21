<template>
  <Dialog :visible="!!debt" modal :header="debt?.id ? 'Edit debt' : 'Add a debt'" :style="{ width: 'min(440px, 96vw)' }" :dismissableMask="true"
          @update:visible="(v) => !v && emit('update:debt', null)">
    <form class="flex flex-col gap-4" @submit.prevent="save">
      <label class="block">
        <span class="label">Who or what do you owe?</span>
        <input id="debt-name" v-model="form.name" class="field" maxlength="80" placeholder="e.g. Fuliza, Mum, HELB" required>
      </label>
      <label class="block">
        <span class="label">How much did you owe when you started tracking it? (KES)</span>
        <input id="debt-amount" v-model="form.target" class="field num" inputmode="numeric" placeholder="0">
      </label>
      <p class="text-sm text-[var(--c-muted)]">
        After this, log each payment with <b>Pay</b> and anything you borrow again with <b>Borrowed</b>.
        Fuliza does this on its own when you import M-Pesa.
      </p>
      <p v-if="problem" class="text-sm text-[var(--c-over)]">{{ problem }}</p>
      <div class="flex justify-between gap-2">
        <button v-if="debt?.id" type="button" class="btn btn-danger" @click="remove"><i class="pi pi-trash" /> Delete</button>
        <span v-else />
        <button type="submit" class="btn btn-primary" :disabled="saving"><i class="pi pi-check" /> Save</button>
      </div>
    </form>
  </Dialog>
</template>

<script setup>
import { ref, reactive, watch } from 'vue'
import Dialog from 'primevue/dialog'
import { useConfirm } from 'primevue/useconfirm'
import { useBudgetStore } from '@/stores/budget'
import { useTransactionsStore } from '@/stores/transactions'
import { describeApiError } from '@/utils/apiError'

// debt: null (closed) | {} (new) | pot of kind "debt"
const props = defineProps({ debt: { type: Object, default: null } })
const emit = defineEmits(['update:debt'])
const budget = useBudgetStore()
const txs = useTransactionsStore()
const confirm = useConfirm()
const form = reactive({ name: '', target: '' })
const saving = ref(false)
const problem = ref('')

watch(() => props.debt, (d) => {
  if (!d) return
  form.name = d.name || ''
  form.target = d.id ? String(d.target || 0) : ''
  problem.value = ''
})

async function save() {
  saving.value = true
  problem.value = ''
  const data = { name: form.name.trim(), kind: 'debt', target: parseFloat(String(form.target).replace(/,/g, '')) || 0 }
  try {
    if (props.debt.id) await budget.savePot(props.debt.id, data)
    else await budget.addPot(data)
    emit('update:debt', null)
  } catch (e) {
    problem.value = describeApiError(e)
  } finally {
    saving.value = false
  }
}

function remove() {
  confirm.require({
    header: `Delete ${props.debt.name}?`,
    message: 'Its payments and borrowing records are deleted with it.',
    acceptLabel: 'Delete', rejectLabel: 'Keep it',
    acceptClass: 'p-button-danger',
    accept: async () => {
      try {
        await budget.removePot(props.debt.id)
        await txs.fetchAll()
        emit('update:debt', null)
      } catch (e) { problem.value = describeApiError(e) }
    },
  })
}
</script>
