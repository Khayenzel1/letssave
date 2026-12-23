<template>
  <AuthShell :title="title" subtitle="Your LetsSave account">
    <p v-if="state === 'busy'" class="text-sm text-[var(--c-muted)]">
      <i class="pi pi-spin pi-spinner" /> This can take up to a minute if the server is waking up.
    </p>
    <div v-else class="flex flex-col gap-4 text-sm">
      <p v-if="state === 'done'">Your email is confirmed. Sign in to set up your budget.</p>
      <p v-else class="text-[var(--c-over)]">{{ message }}</p>
      <button v-if="state === 'retry'" type="button" class="btn btn-primary w-full" @click="confirm">Try again</button>
      <RouterLink v-else to="/login" class="btn btn-primary w-full"><i class="pi pi-sign-in" /> Sign in</RouterLink>
    </div>
  </AuthShell>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { RouterLink, useRoute } from 'vue-router'
import AuthShell from '@/components/common/AuthShell.vue'
import { confirmEmail } from '@/services/api'
import { describeApiError, isRetryable } from '@/utils/apiError'

const route = useRoute()
const state = ref('busy')  // busy | done | failed | retry
const message = ref('')
const title = computed(() => ({ busy: 'Confirming your email', done: 'Email confirmed' }[state.value] || "That didn't work"))

async function confirm() {
  state.value = 'busy'
  try {
    await confirmEmail(typeof route.query.token === 'string' ? route.query.token : '')
    state.value = 'done'
  } catch (e) {
    message.value = describeApiError(e)
    state.value = isRetryable(e) ? 'retry' : 'failed'
  }
}

// Also runs when a newer link is opened in the same tab
watch(() => route.query.token, () => { if (route.name === 'ConfirmEmail') confirm() }, { immediate: true })
</script>
