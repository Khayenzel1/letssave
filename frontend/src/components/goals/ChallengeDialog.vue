<template>
  <Dialog :visible="!!challenge" modal :header="challenge?.id ? 'Edit challenge' : 'Start a 52-week challenge'" :style="{ width: 'min(460px, 96vw)' }"
          :dismissableMask="true" @update:visible="(v) => !v && emit('update:challenge', null)">
    <form class="flex flex-col gap-4" @submit.prevent="save">
      <label class="block">
        <span class="label">Name</span>
        <input id="ch-name" v-model="form.name" class="field" maxlength="80" required>
      </label>
      <div class="grid grid-cols-2 gap-1 p-1 rounded-xl bg-[var(--c-panel)] border border-[var(--c-border-soft)]" role="radiogroup" aria-label="How the aim works">
        <button v-for="o in KINDS" :key="o.flat" type="button" role="radio" :aria-checked="form.flat === o.flat"
                class="rounded-lg px-3 py-2 text-sm font-semibold cursor-pointer"
                :class="form.flat === o.flat ? 'bg-[var(--c-raised)] text-[var(--c-text)]' : 'text-[var(--c-muted)]'"
                @click="form.flat = o.flat">{{ o.label }}</button>
      </div>
      <div class="grid grid-cols-2 gap-3">
        <label class="block">
          <span class="label">First week starts</span>
          <input id="ch-start" v-model="form.start_date" type="date" class="field" required>
        </label>
        <label class="block">
          <span class="label">{{ form.flat ? 'Aim each week (KES)' : 'Step (KES)' }}</span>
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
      <label v-if="!form.flat" class="flex items-start gap-2 text-sm cursor-pointer">
        <input id="ch-reverse" v-model="form.reverse" type="checkbox" class="w-4 h-4 mt-0.5 accent-[var(--c-grow)]">
        <span>Start big: save the largest amount in week 1 and the smallest at the end</span>
      </label>
      <p class="text-sm text-[var(--c-muted)] num">
        <template v-if="form.flat">Aim for {{ kes(step) }} a week.</template>
        <template v-else>Week 1 aims for {{ kes(first) }}, the last week {{ kes(last) }}.</template>
        Hitting every aim saves <b class="text-[var(--c-text)]">{{ kes(total) }}</b>.
        These are aims: each week you record what you really saved, more or less.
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
const KINDS = [{ flat: true, label: 'Same aim every week' }, { flat: false, label: 'Grows each week' }]
const first = computed(() => step.value * (form.reverse ? weeks.value : 1))
const last = computed(() => step.value * (form.reverse ? 1 : weeks.value))
const total = computed(() => (form.flat ? step.value * weeks.value : (step.value * weeks.value * (weeks.value + 1)) / 2))

watch(() => props.challenge, (c) => {
  if (!c) return
  problem.value = ''
  if (c.id) {
    Object.assign(form, { name: c.name, start_date: c.start_date, step: String(c.step), weeks: String(c.weeks), reverse: c.reverse, flat: !!c.flat, pot_id: c.pot_id })
    return
  }
  const today = todayISO()
  const monday = weekStart(today) === today ? today : addDays(weekStart(today), 7)
  const pot = savingPots.value.find((p) => /52|i&m|challenge/i.test(p.name)) || budget.goalsFund || savingPots.value[0]
  Object.assign(form, { name: '52-week challenge', start_date: monday, step: '2000', weeks: '52', reverse: false, flat: true, pot_id: pot?.id ?? null })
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
