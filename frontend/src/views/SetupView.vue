<template>
  <div class="min-h-full px-4 py-10">
    <div class="max-w-3xl mx-auto">
      <p class="text-sm text-[var(--c-muted)]">Hi {{ authStore.user?.username }}</p>
      <h1 class="text-[36px] leading-[1.05] font-bold mt-1">Set up your budget</h1>
      <p class="text-[var(--c-muted)] mt-2 max-w-xl">Pick a starting point. You can change every number later in Settings.</p>

      <div class="grid md:grid-cols-2 gap-4 mt-8">
        <section class="card flex flex-col gap-3 border-[var(--c-grow)]/40">
          <h2 class="text-xl font-bold">Load the 2027 plan</h2>
          <ul class="text-sm text-[var(--c-muted)] flex flex-col gap-1.5">
            <li v-for="line in PLAN_LINES" :key="line" class="flex gap-2"><i class="pi pi-check text-[var(--c-grow)] mt-1 text-xs" />{{ line }}</li>
          </ul>
          <span class="flex-1" />
          <button class="btn btn-primary" :disabled="busy" @click="create({ preset: 'plan2027' })">
            <i :class="busy === 'plan2027' ? 'pi pi-spin pi-spinner' : 'pi pi-bolt'" /> Load my 2027 plan
          </button>
        </section>

        <section class="card flex flex-col gap-3">
          <h2 class="text-xl font-bold">Start fresh</h2>
          <p class="text-sm text-[var(--c-muted)]">Same categories, with limits scaled to your income. Add fixed costs, goals and a payday plan yourself.</p>
          <label class="block">
            <span class="label">Monthly take-home pay (KES)</span>
            <input id="setup-income" v-model="income" class="field num" inputmode="numeric" placeholder="e.g. 80000">
          </label>
          <span class="flex-1" />
          <button class="btn btn-ghost" :disabled="busy" @click="create({ preset: 'fresh', income })">
            <i :class="busy === 'fresh' ? 'pi pi-spin pi-spinner' : 'pi pi-arrow-right'" /> Start
          </button>
        </section>
      </div>
      <p v-if="message" class="text-sm text-[var(--c-over)] mt-4">{{ message }}</p>
      <button class="text-sm text-[var(--c-faint)] mt-8 cursor-pointer underline" @click="signOut">Sign out</button>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useBudgetStore } from '@/stores/budget'
import { setupBudget } from '@/services/api'
import { describeApiError } from '@/utils/apiError'

const PLAN_LINES = [
  'Take-home KES 103,000 a month',
  'Fixed costs KES 37,200 and a KES 25,000 monthly spending budget',
  'Debt of 11,000 cleared in January; fees of 60,000 paid Jan–Apr',
  'Payday checklist for every month of 2027',
  'Emergency fund target KES 120,000',
  'A goals fund filled every payday: you add the goals it pays for',
]

const authStore = useAuthStore()
const budget = useBudgetStore()
const router = useRouter()
const income = ref('')
const busy = ref(null)
const message = ref('')

async function create(data) {
  busy.value = data.preset
  message.value = ''
  try {
    await setupBudget({ ...data, income: String(data.income || '').replace(/,/g, '') })
    authStore.markConfigured(true)
    budget.clear()
    router.push('/')
  } catch (e) {
    message.value = describeApiError(e)
  } finally {
    busy.value = null
  }
}

function signOut() {
  authStore.logout()
  router.push('/login')
}
</script>
