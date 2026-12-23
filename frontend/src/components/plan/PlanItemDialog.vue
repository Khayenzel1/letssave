<template>
  <Dialog :visible="!!item" modal :header="item?.id ? 'Edit item' : 'Add to checklist'" :style="{ width: 'min(440px, 96vw)' }"
          :dismissableMask="true" @update:visible="(v) => !v && emit('update:item', null)">
    <form class="flex flex-col gap-4" @submit.prevent="save">
      <label class="block">
        <span class="label">What to do</span>
        <input id="plan-label" v-model="form.label" class="field" maxlength="160" required>
      </label>
      <div class="grid grid-cols-2 gap-3">
        <label class="block">
          <span class="label">Amount (KES)</span>
          <input id="plan-amount" v-model="form.amount" class="field num" inputmode="numeric">
        </label>
        <label class="block">
          <span class="label">Moves money into</span>
          <select id="plan-pot" v-model="form.pot_id" class="field">
            <option :value="null">Nothing (just a reminder)</option>
            <option v-for="p in budget.pots" :key="p.id" :value="p.id">{{ p.name }}</option>
          </select>
        </label>
      </div>
      <p class="text-[13px] text-[var(--c-faint)]">Ticking an item that moves money adds the amount to that pot.</p>
      <label v-if="item?.id && form.pot_id && (!item.done || item.paid_elsewhere)" class="flex items-start gap-2 text-sm cursor-pointer">
        <input id="plan-paid-elsewhere" v-model="form.paid_elsewhere" type="checkbox" class="w-4 h-4 mt-0.5 accent-[var(--c-grow)]">
        <span>Already paid
          <span class="block text-[13px] text-[var(--c-faint)]">Ticks it off without moving the money again, for something you've logged yourself.</span>
        </span>
      </label>
      <p v-if="problem" class="text-sm text-[var(--c-over)]">{{ problem }}</p>
      <div class="flex justify-between gap-2">
        <button v-if="item?.id" type="button" class="btn btn-danger" @click="remove"><i class="pi pi-trash" /> Delete</button>
        <span v-else />
        <button type="submit" class="btn btn-primary" :disabled="saving"><i class="pi pi-check" /> Save</button>
      </div>
    </form>
  </Dialog>
</template>

<script setup>
import { ref, reactive, watch } from 'vue'
import Dialog from 'primevue/dialog'
import { useBudgetStore } from '@/stores/budget'
import { usePlanStore } from '@/stores/plan'
import { describeApiError } from '@/utils/apiError'

const props = defineProps({ item: { type: Object, default: null } }) // null | { month } | existing item
const emit = defineEmits(['update:item'])
const budget = useBudgetStore()
const plan = usePlanStore()
const form = reactive({})
const saving = ref(false)
const problem = ref('')

watch(() => props.item, (i) => {
  if (!i) return
  Object.assign(form, { label: i.label || '', amount: i.amount != null ? String(i.amount) : '', pot_id: i.pot_id ?? null, paid_elsewhere: !!i.paid_elsewhere })
  problem.value = ''
})

async function save() {
  saving.value = true
  problem.value = ''
  const data = { label: form.label, amount: String(form.amount || 0).replace(/,/g, ''), pot_id: form.pot_id }
  try {
    if (props.item.id) await plan.save(props.item.id, { ...data, paid_elsewhere: form.paid_elsewhere && !!form.pot_id })
    else await plan.add({ ...data, month: props.item.month })
    emit('update:item', null)
  } catch (e) {
    problem.value = describeApiError(e)
  } finally {
    saving.value = false
  }
}

async function remove() {
  try {
    await plan.remove(props.item.id)
    emit('update:item', null)
  } catch (e) {
    problem.value = describeApiError(e)
  }
}
</script>
