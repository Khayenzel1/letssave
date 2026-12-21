<template>
  <Dialog :visible="!!category" modal :header="category?.id ? 'Edit category' : 'New category'" :style="{ width: 'min(440px, 96vw)' }"
          :dismissableMask="true" @update:visible="(v) => !v && emit('update:category', null)">
    <form class="flex flex-col gap-4" @submit.prevent="save">
      <label class="block">
        <span class="label">Name</span>
        <input id="cat-name" v-model="form.name" class="field" maxlength="80" required>
      </label>
      <div class="grid grid-cols-2 gap-3">
        <label class="block">
          <span class="label">Monthly limit (KES)</span>
          <input id="cat-limit" v-model="form.monthly_limit" class="field num" inputmode="numeric">
        </label>
        <label class="block">
          <span class="label">Type</span>
          <select id="cat-group" v-model="form.group" class="field">
            <option value="variable">Spending</option>
            <option value="fixed">Fixed cost</option>
          </select>
        </label>
      </div>
      <div>
        <span class="label">Colour</span>
        <div class="flex flex-wrap gap-2">
          <button v-for="c in COLORS" :key="c" type="button" class="w-9 h-9 rounded-full border-2 cursor-pointer"
                  :style="{ background: c, borderColor: form.color === c ? 'var(--c-text)' : 'transparent' }"
                  :aria-label="`Colour ${c}`" @click="form.color = c" />
        </div>
      </div>
      <p v-if="problem" class="text-sm text-[var(--c-over)]">{{ problem }}</p>
      <div class="flex justify-between gap-2">
        <button v-if="category?.id" type="button" class="btn btn-danger" @click="remove"><i class="pi pi-trash" /> Delete</button>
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
import { describeApiError } from '@/utils/apiError'

const COLORS = ['#7cc4ff', '#45d483', '#f2a65a', '#ff8fb1', '#c3a6ff', '#5ed6d0', '#e6d36b', '#9fd38a', '#9fb3a6', '#6f8579']

const props = defineProps({ category: { type: Object, default: null } })
const emit = defineEmits(['update:category'])
const budget = useBudgetStore()
const confirm = useConfirm()
const form = reactive({})
const saving = ref(false)
const problem = ref('')

watch(() => props.category, (c) => {
  if (!c) return
  Object.assign(form, { name: c.name || '', monthly_limit: String(c.monthly_limit ?? ''), group: c.group || 'variable', color: c.color || COLORS[0] })
  problem.value = ''
})

async function save() {
  saving.value = true
  problem.value = ''
  const data = { ...form, monthly_limit: String(form.monthly_limit || 0).replace(/,/g, '') }
  try {
    if (props.category.id) await budget.saveCategory(props.category.id, data)
    else await budget.addCategory(data)
    emit('update:category', null)
  } catch (e) {
    problem.value = describeApiError(e)
  } finally {
    saving.value = false
  }
}

function remove() {
  confirm.require({
    header: `Delete ${props.category.name}?`,
    message: 'Its transactions stay, but will need a new category.',
    acceptLabel: 'Delete', rejectLabel: 'Cancel',
    acceptProps: { severity: 'danger' },
    accept: async () => {
      try {
        await budget.removeCategory(props.category.id)
        emit('update:category', null)
      } catch (e) {
        problem.value = describeApiError(e)
      }
    },
  })
}
</script>
