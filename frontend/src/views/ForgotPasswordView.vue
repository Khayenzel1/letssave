<template>
  <AuthShell title="Forgot password?" :subtitle="sent ? 'Check your email.' : 'We\'ll email you a link to set a new one.'">
    <div v-if="sent" class="flex flex-col gap-4 text-sm">
      <p>If <strong class="break-all">{{ email }}</strong> has an account, a reset link is on its way. It works once, for 30 minutes.</p>
      <p class="text-[var(--c-muted)]">Nothing after a few minutes? Look in your spam folder, and check the address is the one you signed up with.</p>
      <button type="button" class="btn btn-ghost w-full" @click="sent = false">Try again</button>
    </div>
    <form v-else class="flex flex-col gap-4" @submit.prevent="submit">
      <label class="block">
        <span class="label">Email</span>
        <input id="forgot-email" v-model="email" type="email" class="field" autocomplete="email" required>
      </label>
      <p v-if="message" class="text-sm text-[var(--c-over)]">{{ message }}</p>
      <button type="submit" class="btn btn-primary w-full" :disabled="busy">
        <i :class="busy ? 'pi pi-spin pi-spinner' : 'pi pi-envelope'" /> Email me a link
      </button>
      <p v-if="busy && slow" class="text-xs text-[var(--c-faint)] text-center">
        The server is waking up — this can take up to a minute.
      </p>
    </form>
    <template #footer>
      Remembered it? <RouterLink to="/login" class="text-[var(--c-accent)] font-semibold">Sign in</RouterLink>
    </template>
  </AuthShell>
</template>

<script setup>
import { ref } from 'vue'
import { RouterLink } from 'vue-router'
import AuthShell from '@/components/common/AuthShell.vue'
import { forgotPassword } from '@/services/api'
import { describeApiError } from '@/utils/apiError'

const email = ref(typeof history.state?.email === 'string' ? history.state.email : '')  // typed on the sign-in page
const sent = ref(false)
const busy = ref(false)
const slow = ref(false)
const message = ref('')

async function submit() {
  message.value = ''
  busy.value = true
  const timer = setTimeout(() => { slow.value = true }, 4000)
  try {
    email.value = email.value.trim()
    await forgotPassword(email.value)
    sent.value = true
  } catch (e) {
    message.value = describeApiError(e)
  } finally {
    clearTimeout(timer)
    slow.value = false
    busy.value = false
  }
}
</script>
