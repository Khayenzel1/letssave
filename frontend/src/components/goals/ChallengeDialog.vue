<template>
  <Dialog :visible="!!challenge" modal :header="challenge?.id ? 'Edit challenge' : 'Start a 52-week challenge'" :style="{ width: 'min(460px, 96vw)' }"
          :dismissableMask="true" @update:visible="(v) => !v && emit('update:challenge', null)">
    <form class="flex flex-col gap-4" @submit.prevent="save">
      <label class="block">
        <span class="label">Name</span>
        <input id="ch-name" v-model="form.name" class="field" maxlength="80" required>
      </label>
      <div class="grid grid-cols-2 gap-3">
        <label class="block">
          <span class="label">First week starts</span>
          <input id="ch-start" v-model="form.start_date" type="date" class="field" required>
        </label>
        <label class="block">
          <span class="label">Step (KES)</span>
          <input id="ch-step" v-model="form.step" class="field num" inputmode="numeric" required>
        </label>
      </div>
      <div class="grid grid-cols-2 gap-3">
        <label class="block">
          <span class="label">Weeks</span>
          <input id="ch-weeks" v-model="form.weeks" class="field num" inputmode="numeric" required>
        </label>
        <label class="block">
          <span class="label">Saved into</span>
          <select id="ch-pot" v-model="form.pot_id" class="field" required>
            <option v-for="p in savingPots" :key="p.id" :value="p.id">{{ p.name }}</option>
          </select>
        </label>
      </div>
      <label class="flex items-start gap-2 text-sm cursor-pointer">
        <input id="ch-reverse" v-model="form.reverse" type="checkbox" class="w-4 h-4 mt-0.5 accent-[var(--c-grow)]">
        <span>Start big: save the largest amount in week 1 and the smallest at the end</span>
      </label>
      <p class="text-sm text-[var(--c-muted)] num">
        Week 1 is {{ kes(first) }}, the last week is {{ kes(last) }}. You'll have saved <b class="text-[var(--c-text)]">{{ kes(total) }}</b>.
      </p>
      <p v-if="problem" class="text-sm text-[var(--c-over)]">{{ problem }}</p>
      <div class="flex justify-between gap-2">
        <button v-if="challenge?.id" type="button" class="btn btn-danger" @click="remove"><i class="pi pi-trash" /> Remove</button>
        <span v-else />
        <button type="submit" class="btn btn-primary" :disabled="saving"><i class="pi pi-check" /> {{ challenge?.id ? 'Save' : 'Start' }}</button>
      </div>
    </form>
  </Dialog>
</template>

<script setup>
import { ref, reactive, computed, watch } from 'vue'
import Dialog from 'primevue/dialog'
import { useConfirm } from 'primevue/useconfirm'
import { useBudgetStore } from '@/stores/budget'
import { useChallengesStore } from '@/stores/challenges'
import { describeApiError } from '@/utils/apiError'
import { kes, todayISO, weekStart, addDays } from '@/utils/format'

// challenge: null (closed) | {} (new) | an existing challenge
const props = defineProps({ challenge: { type: Object, default: null } })
const emit = defineEmits(['update:challenge'])
const budget = useBudgetStore()
const challenges = useChallengesStore()
const confirm = useConfirm()
const form = reactive({})
const saving = ref(false)
const problem = ref('')

const savingPots = computed(() => budget.pots.filter((p) => p.kind === 'save'))
const num = (v) => parseFloat(String(v).replace(/,/g, '')) || 0
const step = computed(() => num(form.step))
const weeks = computed(() => Math.round(num(form.weeks)))
const first = computed(() => step.value * (form.reverse ? weeks.value : 1))
const last = computed(() => step.value * (form.reverse ? 1 : weeks.value))
const total = computed(() => (step.value * weeks.value * (weeks.value + 1)) / 2)

watch(() => props.challenge, (c) => {
  if (!c) return
  problem.value = ''
  if (c.id) {
    Object.assign(form, { name: c.name, start_date: c.start_date, step: String(c.step), weeks: String(c.weeks), reverse: c.reverse, pot_id: c.pot_id })
    return
  }
  const today = todayISO()
  const monday = weekStart(today) === today ? today : addDays(weekStart(today), 7)
  const pot = savingPots.value.find((p) => /52|i&m|challenge/i.test(p.name)) || budget.goalsFund || savingPots.value[0]
  Object.assign(form, { name: '52-week challenge', start_date: monday, step: '100', weeks: '52', reverse: false, pot_id: pot?.id ?? null })
})

async function save() {
  saving.value = true
  problem.value = ''
  const data = { ...form, step: step.value, weeks: weeks.value }
  try {
    if (props.challenge.id) await challenges.save(props.challenge.id, data)
    else await challenges.add(data)
    emit('update:challenge', null)
  } catch (e) {
    problem.value = describeApiError(e)
  } finally {
    saving.value = false
  }
}

function remove() {
  confirm.require({
    header: `Remove ${props.challenge.name}?`,
    message: 'Only the tracker goes. Money you already saved stays in its pot.',
    acceptLabel: 'Remove', rejectLabel: 'Keep it',
    acceptClass: 'p-button-danger',
    accept: async () => {
      try {
        await challenges.remove(props.challenge.id)
        emit('update:challenge', null)
      } catch (e) { problem.value = describeApiError(e) }
    },
  })
}
</script>
