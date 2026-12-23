<template>
  <AuthShell title="Welcome back" subtitle="Sign in to see where your money is going.">
    <p v-if="route.query.expired && !message" class="text-sm mb-4 p-3 rounded-xl bg-[var(--c-raised)] text-[var(--c-warn)]">
      You were signed out. Sign in again to carry on.
    </p>
    <p v-if="route.query.reset && !message" class="text-sm mb-4 p-3 rounded-xl bg-[var(--c-raised)] text-[var(--c-accent)]">
      Password changed. Sign in with the new one.
    </p>
    <form class="flex flex-col gap-4" @submit.prevent="submit">
      <label class="block">
        <span class="label">Email</span>
        <input id="login-email" v-model="email" type="email" class="field" autocomplete="email" required>
      </label>
      <label class="block">
        <span class="label">Password</span>
        <PasswordInput id="login-password" v-model="password" autocomplete="current-password" required />
      </label>
      <RouterLink :to="{ name: 'ForgotPassword', state: { email } }" class="self-end text-sm text-[var(--c-accent)] font-semibold">Forgot password?</RouterLink>
      <p v-if="message" class="text-sm text-[var(--c-over)]">{{ message }}</p>
      <ResendConfirmation v-if="unconfirmed" :email="unconfirmed" />
      <button type="submit" class="btn btn-primary w-full" :disabled="authStore.loading">
        <i :class="authStore.loading ? 'pi pi-spin pi-spinner' : 'pi pi-sign-in'" /> Sign in
      </button>
      <p v-if="authStore.loading && slow" class="text-xs text-[var(--c-faint)] text-center">
        The server is waking up — this can take up to a minute.
      </p>
    </form>
    <template #footer>
      New here? <RouterLink to="/register" class="text-[var(--c-accent)] font-semibold">Create an account</RouterLink>
    </template>
  </AuthShell>
</template>

<script setup>
import PasswordInput from '@/components/common/PasswordInput.vue'
import { ref } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import ResendConfirmation from '@/components/common/ResendConfirmation.vue'
import AuthShell from '@/components/common/AuthShell.vue'

const authStore = useAuthStore()
const router = useRouter()
const route = useRoute()
const email = ref('')
const password = ref('')
const message = ref('')
const slow = ref(false)
const unconfirmed = ref('')  // the email that still needs confirming

async function submit() {
  message.value = ''
  unconfirmed.value = ''
  const timer = setTimeout(() => { slow.value = true }, 4000)
  const res = await authStore.login(email.value.trim(), password.value)
  clearTimeout(timer)
  slow.value = false
  if (res.success) router.push('/')
  else {
    message.value = res.message
    if (res.unconfirmed) unconfirmed.value = email.value.trim()
  }
}
</script>
